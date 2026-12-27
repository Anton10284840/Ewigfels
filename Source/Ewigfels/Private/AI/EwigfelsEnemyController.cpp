// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsEnemyController.h"
#include "AI/EwigfelsEnemy.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsCombatDirector.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellObject.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationSystem.h"

namespace
{
	constexpr float AlertDuration = 0.45f;
	constexpr float OrbitRadius = 420.f;
	/** Getarnte Ziele bemerkt ein Gegner erst so nah. */
	constexpr float HiddenNoticeRadius = 240.f;
	/** So weit reicht das Licht, das Nachbild-Wesen scheuen. */
	constexpr float ShyRadius = 700.f;
}

AEwigfelsEnemyController::AEwigfelsEnemyController()
{
	PrimaryActorTick.bCanEverTick = true;
	bSetControlRotationFromPawnOrientation = false;
}

void AEwigfelsEnemyController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	Home = InPawn ? InPawn->GetActorLocation() : FVector::ZeroVector;
	StrafeSign = FMath::RandBool() ? 1.f : -1.f;
	NextTargetScan = 0.f;
	SetState(EEwigfelsEnemyState::Idle);
}

void AEwigfelsEnemyController::SetState(EEwigfelsEnemyState NewState)
{
	if (State == NewState)
	{
		return;
	}
	State = NewState;
	StateTime = 0.f;
	if (NewState != EEwigfelsEnemyState::Attack)
	{
		if (UEwigfelsCombatDirector* Director = GetWorld()->GetSubsystem<UEwigfelsCombatDirector>())
		{
			if (NewState == EEwigfelsEnemyState::Idle || NewState == EEwigfelsEnemyState::Dead)
			{
				Director->ReleaseMeleeToken(GetPawn());
			}
		}
	}
}

bool AEwigfelsEnemyController::HasLineOfSight(const AActor* Goal) const
{
	const APawn* Self = GetPawn();
	if (!Self || !Goal)
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsEnemyLOS), false, Self);
	Params.AddIgnoredActor(Goal);
	FHitResult Hit;
	if (AEwigfelsSpellObject::IsInMist(GetWorld(), Self->GetActorLocation(), Goal->GetActorLocation()))
	{
		return false;
	}
	// So dick wie ein Geschoss: knapp über einen Brunnenrand hinweg zählt nicht als freie Bahn
	return !GetWorld()->SweepSingleByChannel(Hit, Self->GetActorLocation() + FVector(0, 0, 35), Goal->GetActorLocation() + FVector(0, 0, 20), FQuat::Identity,
		ECC_Visibility, FCollisionShape::MakeSphere(16.f), Params);
}

void AEwigfelsEnemyController::UpdateTarget()
{
	const AEwigfelsEnemy* Self = Cast<AEwigfelsEnemy>(GetPawn());
	const FEwigfelsCreatureDef* Def = Self ? Self->GetCreatureDef() : nullptr;
	if (!Def || Def->AggroRadius <= 0.f)
	{
		Target = nullptr;
		return;
	}
	if (Self->GetCombat()->FindStatusWhere([](const FEwigfelsStatusDef& Status) { return Status.bCalms; }))
	{
		Target = nullptr; // beruhigt: geht höchstens dem Lockruf nach
		return;
	}
	const float Radius = Self->IsHunting() ? 20000.f : Def->AggroRadius;
	const FVector Loc = Self->GetActorLocation();
	AActor* Current = Target.Get();
	const UEwigfelsCombatComponent* CurrentCombat = UEwigfelsCombatComponent::Find(Current);
	float CurrentDist = FLT_MAX;
	if (Current && CurrentCombat && !CurrentCombat->IsDead() && UEwigfelsCombatComponent::AreHostile(Self, Current)
		&& !AEwigfelsSpellObject::IsInMist(GetWorld(), Loc, Current->GetActorLocation()))
	{
		CurrentDist = FVector::Dist(Loc, Current->GetActorLocation());
		if (CurrentDist > (CurrentCombat->IsHidden() ? HiddenNoticeRadius * 1.5f : Radius * 1.4f))
		{
			Current = nullptr;
			CurrentDist = FLT_MAX;
		}
	}
	else
	{
		Current = nullptr;
	}

	// Alle feindlichen Figuren (Koop: mehrere Spieler, dazu Helfer aus Siegeln) – nächste sichtbare
	AActor* Best = Current;
	float BestDist = CurrentDist;
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		APawn* Candidate = *It;
		if (!Candidate || Candidate == Self)
		{
			continue;
		}
		const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Candidate);
		if (!Combat || Combat->IsDead() || !UEwigfelsCombatComponent::AreHostile(Self, Candidate))
		{
			continue;
		}
		if (const AActor* Master = Self->GetMaster())
		{
			// Helfer lassen Übungspuppen stehen und laufen niemandem bis ans Ende der Karte nach
			const AEwigfelsEnemy* Foe = Cast<AEwigfelsEnemy>(Candidate);
			const FEwigfelsCreatureDef* FoeDef = Foe ? Foe->GetCreatureDef() : nullptr;
			if ((FoeDef && FoeDef->Behavior == EEwigfelsCreatureBehavior::Dummy) || FVector::Dist(Master->GetActorLocation(), Candidate->GetActorLocation()) > 3000.f)
			{
				continue;
			}
		}
		const float Dist = FVector::Dist(Loc, Candidate->GetActorLocation());
		if ((Combat->IsHidden() && Dist > HiddenNoticeRadius) || AEwigfelsSpellObject::IsInMist(GetWorld(), Loc, Candidate->GetActorLocation()))
		{
			continue;
		}
		// Nur wechseln, wenn deutlich näher (verhindert Hin-und-Her im Koop)
		const float Threshold = Candidate == Current ? Dist : Dist + 250.f;
		if (Dist <= Radius && Threshold < BestDist && (Self->IsHunting() || HasLineOfSight(Candidate)))
		{
			Best = Candidate;
			BestDist = Dist;
		}
	}
	// Ein Lichtbild geht vor: darauf stürzen sich alle, die es sehen
	if (AActor* Double = AEwigfelsSpellObject::FindDouble(Self, FMath::Min(Radius, 3500.f)))
	{
		if (HasLineOfSight(Double))
		{
			Best = Double;
		}
	}
	if (Best != Target.Get())
	{
		Target = Best;
		if (Best && State == EEwigfelsEnemyState::Idle)
		{
			SetState(EEwigfelsEnemyState::Alert);
		}
	}
}

void AEwigfelsEnemyController::SetEngagedRotation(bool bEngaged)
{
	ACharacter* Self = Cast<ACharacter>(GetPawn());
	if (!Self)
	{
		return;
	}
	UCharacterMovementComponent* Move = Self->GetCharacterMovement();
	Move->bOrientRotationToMovement = !bEngaged;
	Move->bUseControllerDesiredRotation = bEngaged;
	if (bEngaged && Target.IsValid())
	{
		SetFocus(Target.Get());
	}
	else
	{
		ClearFocus(EAIFocusPriority::Gameplay);
	}
}

void AEwigfelsEnemyController::UpdateFacing(const AEwigfelsEnemy* Self)
{
	const FEwigfelsCreatureDef* Def = Self->GetCreatureDef();
	const float Speed = Self->GetVelocity().Size2D();
	const bool bWantsRun = !Self->GetCaster()->IsCasting() && Self->GetCharacterMovement()->MaxWalkSpeed > Def->WalkSpeed * 1.2f;
	bool bAlong = bWantsRun && Speed > Def->WalkSpeed * (bRunFacing ? 0.7f : 0.95f);
	if (!bAlong && Target.IsValid() && !Self->GetCaster()->IsCasting() && Speed > 60.f)
	{
		// Geht es ungefähr aufs Ziel zu, zeigt der Körper in Laufrichtung: gerade Schritte statt schräger Mischung
		const float Off = FMath::Abs(FRotator::NormalizeAxis((Target->GetActorLocation() - Self->GetActorLocation()).Rotation().Yaw - Self->GetVelocity().Rotation().Yaw));
		bAlong = Off < (bRunFacing ? 50.f : 38.f);
	}
	bRunFacing = bAlong;
	SetEngagedRotation(!bRunFacing);
}

void AEwigfelsEnemyController::CheckStuck()
{
	// Will laufen, kommt aber keinen halben Meter weit: erst quer raus, dann ohne Wegnetz weiter, danach wieder normal
	const FVector Loc = GetPawn()->GetActorLocation();
	const float Clock = GetWorld()->GetTimeSeconds();
	if (Clock - LastSteer > 0.5f || FVector::DistSquared2D(Loc, Spot) > FMath::Square(50.f))
	{
		Spot = Loc;
		SpotTime = Clock;
	}
	LastSteer = Clock;
	if (Clock - SpotTime > 1.2f)
	{
		SpotTime = Clock;
		EscapeUntil = Clock + 0.9f;
		DirectUntil = Clock + 2.2f;
		DetourUntil = Clock + 2.2f;
		DetourSign = -DetourSign;
	}
}

void AEwigfelsEnemyController::SteerDirection(const FVector& Direction, float Scale)
{
	APawn* Self = GetPawn();
	if (!Self)
	{
		return;
	}
	if (GetPathFollowingComponent() && GetPathFollowingComponent()->GetStatus() != EPathFollowingStatus::Idle)
	{
		StopMovement();
	}
	FVector Dir = Direction.GetSafeNormal2D();
	const float Clock = GetWorld()->GetTimeSeconds();
	CheckStuck();
	if (Clock < EscapeUntil)
	{
		Self->AddMovementInput((FVector::CrossProduct(FVector::UpVector, Dir) * DetourSign - Dir * 0.7f).GetSafeNormal(), Scale);
		return;
	}
	// Einfaches Ausweichen vor Hindernissen: blockiert vorne → seitlich vorbei
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsEnemySteer), false, Self);
	const FVector From = Self->GetActorLocation();
	if (GetWorld()->SweepSingleByChannel(Hit, From + FVector(0.0, 0.0, 8.0), From + FVector(0.0, 0.0, 8.0) + Dir * 130.f, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(32.f, 52.f), Params))
	{
		// An der Wand entlang, Seite eine Weile beibehalten (sonst zappelt er davor hin und her)
		const FVector Normal = Hit.ImpactNormal.GetSafeNormal2D();
		const FVector Along = Normal.IsNearlyZero() ? FVector::CrossProduct(FVector::UpVector, Dir) : FVector::CrossProduct(FVector::UpVector, Normal);
		const float Now = GetWorld()->GetTimeSeconds();
		if (Now > DetourUntil)
		{
			DetourSign = FVector::DotProduct(Along, Dir) >= 0.f ? 1.f : -1.f;
			DetourUntil = Now + 3.f;
		}
		Dir = (Along * DetourSign + Normal * 0.25f).GetSafeNormal();
	}
	Self->AddMovementInput(Dir, Scale);
}

void AEwigfelsEnemyController::SteerTowards(const FVector& Destination, float Scale)
{
	APawn* Self = GetPawn();
	if (!Self)
	{
		return;
	}
	// Mit Navmesh: echte Wegfindung (um Säulen herum); ohne: direkt steuern
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	const float Clock = GetWorld()->GetTimeSeconds();
	CheckStuck();
	if (Nav && Nav->GetDefaultNavDataInstance(FNavigationSystem::DontCreate))
	{
		// Pfad nur neu anfordern, wenn das Ziel spürbar gewandert ist (sonst ruckelt die Wegverfolgung)
		const UPathFollowingComponent* Path = GetPathFollowingComponent();
		const bool bFollowing = Path && Path->GetStatus() == EPathFollowingStatus::Moving;
		if (!bFollowing || Clock < DirectUntil || FVector::DistSquared2D(Destination, LastMoveGoal) > FMath::Square(120.f))
		{
			// Ziel im Beet oder auf einer Kante: nächster begehbarer Punkt. Kein Weg (steht selbst abseits): direkt hinlaufen
			LastMoveGoal = Destination;
			FNavLocation Reachable;
			const bool bOnNet = Clock >= DirectUntil && Nav->ProjectPointToNavigation(Destination, Reachable, FVector(500.0, 500.0, 300.0));
			if (!bOnNet || MoveToLocation(Reachable.Location, 60.f, true, true, false, true) == EPathFollowingRequestResult::Failed)
			{
				DirectUntil = FMath::Max(DirectUntil, Clock + (bOnNet ? 0.7f : 0.f));
				SteerDirection(Destination - Self->GetActorLocation(), Scale);
			}
		}
		return;
	}
	SteerDirection(Destination - Self->GetActorLocation(), Scale);
}

bool AEwigfelsEnemyController::TryCast(FName SpellId, AActor* Goal)
{
	AEwigfelsEnemy* Self = Cast<AEwigfelsEnemy>(GetPawn());
	if (!Self || !Goal || Self->GetCaster()->CanCast(SpellId) != EEwigfelsCastFailReason::None)
	{
		return false;
	}
	if (FMath::Abs(FRotator::NormalizeAxis((Goal->GetActorLocation() - Self->GetActorLocation()).Rotation().Yaw - Self->GetActorRotation().Yaw)) > 75.f)
	{
		return false; // erst umdrehen, dann zaubern
	}
	StopMovement();
	Self->SetThreatTarget(Goal); // Warnsymbol beim Angegriffenen
	return Self->GetCaster()->CastSpell(SpellId, Goal->GetActorLocation(), Goal) == EEwigfelsCastFailReason::None;
}

bool AEwigfelsEnemyController::TrySpecial(AEwigfelsEnemy* Self, AActor* Goal, float Dist)
{
	const TArray<FName>& Spells = Self->GetActiveSpells();
	for (int32 i = 2; i < Spells.Num(); ++i)
	{
		const FEwigfelsSpellDef* Spell = Self->GetCaster()->FindSpellDef(Spells[i]);
		if (!Spell)
		{
			continue;
		}
		const EEwigfelsSpellDelivery Type = Spell->Delivery.Type;
		const float Reach = Type == EEwigfelsSpellDelivery::Self ? BIG_NUMBER : Type == EEwigfelsSpellDelivery::Area ? Spell->Delivery.Radius : Spell->Delivery.Range;
		if (Dist <= Reach * 0.9f && HasLineOfSight(Goal) && TryCast(Spells[i], Goal))
		{
			return true;
		}
	}
	return false;
}

FVector AEwigfelsEnemyController::GetPastLocation() const
{
	return Past.Num() ? Past[0] : GetPawn() ? GetPawn()->GetActorLocation() : FVector::ZeroVector;
}

void AEwigfelsEnemyController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AEwigfelsEnemy* Self = Cast<AEwigfelsEnemy>(GetPawn());
	if (!Self)
	{
		return;
	}
	StateTime += DeltaSeconds;
	const UEwigfelsCombatComponent* Combat = Self->GetCombat();
	if (Self->IsDefeated())
	{
		if (State != EEwigfelsEnemyState::Dead)
		{
			SetState(EEwigfelsEnemyState::Dead);
			StopMovement();
			ClearFocus(EAIFocusPriority::Gameplay);
		}
		return;
	}
	const FEwigfelsCreatureDef* Def = Self->GetCreatureDef();
	if (!Def || Def->Behavior == EEwigfelsCreatureBehavior::Dummy)
	{
		return;
	}

	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextPast && !Self->GetCharacterMovement()->IsFalling())
	{
		NextPast = Now + 0.5f;
		if (Past.Num() >= 10)
		{
			Past.RemoveAt(0);
		}
		Past.Add(Self->GetActorLocation());
	}
	if (Now >= NextTargetScan)
	{
		NextTargetScan = Now + 0.3f;
		UpdateTarget();
	}
	AActor* Goal = Target.Get();

	if (!Goal)
	{
		SetEngagedRotation(false);
		Self->SetRunning(false);
		FVector Noise;
		if (const AActor* Master = Self->GetMaster())
		{
			// Helfer bleiben in der Nähe der Zaubernden
			Self->SetRunning(true);
			if (FVector::Dist2D(Self->GetActorLocation(), Master->GetActorLocation()) > 320.f)
			{
				SteerTowards(Master->GetActorLocation());
			}
		}
		else if (AEwigfelsSpellObject::FindLure(Self, Noise))
		{
			if (FVector::Dist2D(Self->GetActorLocation(), Noise) > 120.f)
			{
				SteerTowards(Noise);
			}
		}
		else if (FVector::Dist2D(Self->GetActorLocation(), Home) > 150.f)
		{
			SteerTowards(Home, 0.6f);
		}
		SetState(EEwigfelsEnemyState::Idle);
		return;
	}

	// Gefroren, betäubt, taumelnd, oder gerade am Ausholen: nichts entscheiden
	if (!Combat->CanAct() || Self->GetCaster()->IsCasting() || Self->IsFlung() || Self->GetCharacterMovement()->IsFalling())
	{
		if (!Combat->CanAct())
		{
			StopMovement();
		}
		else
		{
			SetEngagedRotation(true);
		}
		return;
	}

	if (Combat->FindStatusWhere([](const FEwigfelsStatusDef& Status) { return Status.bFlees; }))
	{
		SetEngagedRotation(false);
		Self->SetRunning(true);
		SteerDirection(Self->GetActorLocation() - Goal->GetActorLocation());
		return;
	}

	if (State == EEwigfelsEnemyState::Alert)
	{
		SetEngagedRotation(true);
		if (StateTime < AlertDuration)
		{
			return;
		}
		SetState(EEwigfelsEnemyState::Engage);
	}
	if (State == EEwigfelsEnemyState::Attack || State == EEwigfelsEnemyState::Recover)
	{
		SetState(EEwigfelsEnemyState::Recover);
		if (StateTime < 0.35f)
		{
			return; // kurze Atempause nach jedem Angriff = Fenster für den Spieler
		}
		SetState(EEwigfelsEnemyState::Engage);
	}

	const UEwigfelsCombatComponent* GoalCombat = UEwigfelsCombatComponent::Find(Goal);
	Self->SetLightShy(GoalCombat && !Def->Faction.IsNone() && FVector::Dist(Self->GetActorLocation(), Goal->GetActorLocation()) < ShyRadius
		&& GoalCombat->FindStatusWhere([Def](const FEwigfelsStatusDef& Status) { return Status.ShyFaction == Def->Faction; }));

	UpdateFacing(Self);
	if (Def->Behavior == EEwigfelsCreatureBehavior::Melee)
	{
		TickMelee(DeltaSeconds, Self, Goal);
	}
	else
	{
		TickRanged(DeltaSeconds, Self, Goal);
	}
}

void AEwigfelsEnemyController::TickMelee(float DeltaSeconds, AEwigfelsEnemy* Self, AActor* Goal)
{
	const FEwigfelsCreatureDef* Def = Self->GetCreatureDef();
	const TArray<FName>& Spells = Self->GetActiveSpells();
	UEwigfelsCombatDirector* Director = GetWorld()->GetSubsystem<UEwigfelsCombatDirector>();
	const FVector ToGoal = Goal->GetActorLocation() - Self->GetActorLocation();
	const float Dist = ToGoal.Size2D();
	const UEwigfelsCombatComponent* Combat = Self->GetCombat();
	if (TrySpecial(Self, Goal, Dist))
	{
		SetState(EEwigfelsEnemyState::Attack);
		return;
	}
	const bool bHasToken = Director && Director->RequestMeleeToken(Self, Goal);

	if (bHasToken)
	{
		// Zweiter Angriff (Ansturm) aus mittlerer Entfernung, sonst Standardhieb aus der Nähe
		if (Spells.Num() > 1 && Dist > Def->AttackRange + 40.f && Dist < 430.f && TryCast(Spells[1], Goal))
		{
			SetState(EEwigfelsEnemyState::Attack);
			return;
		}
		if (Spells.Num() > 0 && Dist <= Def->AttackRange + 20.f && TryCast(Spells[0], Goal))
		{
			SetState(EEwigfelsEnemyState::Attack);
			return;
		}
		Self->SetRunning(!Combat->IsGuardUp() && Dist > 650.f); // mit Turmschild langsam und stetig
		SteerTowards(Goal->GetActorLocation());
		return;
	}

	// Kein Platz frei: auf Abstand umkreisen, bedrohlich, aber ohne zu stören
	Self->SetRunning(Dist > 900.f);
	const FVector Radial = -ToGoal.GetSafeNormal2D();
	const FVector Tangent = FVector::CrossProduct(FVector::UpVector, Radial) * StrafeSign;
	const float RadiusError = (Dist - OrbitRadius) / OrbitRadius;
	SteerDirection(Tangent - Radial * FMath::Clamp(RadiusError * 2.f, -1.f, 1.f), 0.55f);
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now > NextStrafeFlip)
	{
		NextStrafeFlip = Now + FMath::FRandRange(2.f, 4.f);
		StrafeSign = -StrafeSign;
	}
}

void AEwigfelsEnemyController::TickRanged(float DeltaSeconds, AEwigfelsEnemy* Self, AActor* Goal)
{
	const FEwigfelsCreatureDef* Def = Self->GetCreatureDef();
	const TArray<FName>& Spells = Self->GetActiveSpells();
	const FVector ToGoal = Goal->GetActorLocation() - Self->GetActorLocation();
	const float Dist = ToGoal.Size2D();
	const FVector Away = -ToGoal.GetSafeNormal2D();
	const bool bSees = HasLineOfSight(Goal);

	if (TrySpecial(Self, Goal, Dist))
	{
		SetState(EEwigfelsEnemyState::Attack);
		return;
	}

	// Zu nah: Fluchkreis (stößt weg), sonst zurückweichen
	if (Dist < Def->FleeRange)
	{
		if (Spells.Num() > 1 && TryCast(Spells[1], Goal))
		{
			SetState(EEwigfelsEnemyState::Attack);
			return;
		}
		Self->SetRunning(true);
		SteerDirection(Away + FVector::CrossProduct(FVector::UpVector, Away) * StrafeSign * 0.5f);
		return;
	}

	if (bSees && Dist <= Def->AttackRange && Spells.Num() > 0 && TryCast(Spells[0], Goal))
	{
		SetState(EEwigfelsEnemyState::Attack);
		return;
	}

	Self->SetRunning(Dist > Def->PreferredRange + 700.f);
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now > NextStrafeFlip)
	{
		NextStrafeFlip = Now + FMath::FRandRange(1.8f, 3.2f);
		StrafeSign = -StrafeSign;
	}
	const FVector Tangent = FVector::CrossProduct(FVector::UpVector, Away) * StrafeSign;
	if (!bSees || Dist > Def->PreferredRange + 300.f)
	{
		SteerTowards(Goal->GetActorLocation());
	}
	else if (Dist < Def->PreferredRange - 300.f)
	{
		SteerDirection(Away + Tangent * 0.25f, 0.8f);
	}
	else
	{
		SteerDirection(Tangent, 0.5f); // seitlich wandern = schwerer zu treffen
	}
}

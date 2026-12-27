// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsEnemy.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Settings/EwigfelsDifficulty.h"
#include "AI/EwigfelsBossComponent.h"
#include "AI/EwigfelsCreatureBodyComponent.h"
#include "AI/EwigfelsEnemyController.h"
#include "Character/EwigfelsCharacterMovementComponent.h"
#include "Character/EwigfelsPlaceholderBody.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsCombatDirector.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

AEwigfelsEnemy::AEwigfelsEnemy(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UEwigfelsCharacterMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(38.f, 90.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); // sonst klemmt die Spielerkamera im Gedränge
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;

	bUseControllerRotationYaw = false;
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.f, 330.f, 0.f);
	Move->MaxAcceleration = 900.f; // weich anlaufen statt sofort volles Tempo
	Move->BrakingFrictionFactor = 0.f; // und auslaufen statt wie an der Wand zu stehen
	Move->BrakingDecelerationWalking = 1100.f;
	Move->bUseRVOAvoidance = true;
	Move->AvoidanceConsiderationRadius = 300.f;
	Move->MaxWalkSpeed = 260.f;

	Combat = CreateDefaultSubobject<UEwigfelsCombatComponent>(TEXT("Combat"));
	Combat->SetTeam(EEwigfelsTeam::Enemy);

	Caster = CreateDefaultSubobject<UEwigfelsSpellCasterComponent>(TEXT("Caster"));
	Caster->ShieldSpell = NAME_None;
	Caster->BasicSpell = NAME_None;
	Caster->bParrySlowMotion = false;

	PlaceholderBody = CreateDefaultSubobject<UEwigfelsPlaceholderBody>(TEXT("PlaceholderBody"));
	PlaceholderBody->SetupAttachment(RootComponent);

	Body = CreateDefaultSubobject<UEwigfelsCreatureBodyComponent>(TEXT("Body"));
	Boss = CreateDefaultSubobject<UEwigfelsBossComponent>(TEXT("Boss"));

	AIControllerClass = AEwigfelsEnemyController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
}

void AEwigfelsEnemy::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsEnemy, CreatureId, COND_InitialOnly);
	DOREPLIFETIME(AEwigfelsEnemy, ThreatTarget);
}

AEwigfelsEnemy* AEwigfelsEnemy::SpawnHelper(AActor* Summoner, FName Creature, const FTransform& At, float Seconds,
	TSubclassOf<AEwigfelsEnemy> Class, TFunctionRef<void(AEwigfelsEnemy*)> Prepare)
{
	const UEwigfelsCombatComponent* MasterCombat = UEwigfelsCombatComponent::Find(Summoner);
	if (!MasterCombat || !Summoner->HasAuthority())
	{
		return nullptr;
	}
	AEwigfelsEnemy* Helper = Summoner->GetWorld()->SpawnActorDeferred<AEwigfelsEnemy>(Class ? Class.Get() : StaticClass(), At, Summoner, nullptr,
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (Helper)
	{
		Helper->SetCreatureId(Creature);
		Helper->Master = Summoner;
		Helper->Combat->SetTeam(MasterCombat->GetTeam());
		Prepare(Helper);
		UGameplayStatics::FinishSpawningActor(Helper, At);
		Helper->SetLifeSpan(Seconds);
	}
	return Helper;
}

const FEwigfelsCreatureDef* AEwigfelsEnemy::GetCreatureDef() const
{
	const UWorld* World = GetWorld();
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	const UEwigfelsCreatureSubsystem* Creatures = GI ? GI->GetSubsystem<UEwigfelsCreatureSubsystem>() : nullptr;
	return Creatures ? Creatures->FindCreature(CreatureId) : nullptr;
}

FText AEwigfelsEnemy::GetDisplayName() const
{
	const FEwigfelsCreatureDef* Def = GetCreatureDef();
	return Def ? Def->Name : FText::FromName(CreatureId);
}

const TArray<FName>& AEwigfelsEnemy::GetActiveSpells() const
{
	static const TArray<FName> None;
	const FEwigfelsBossPhase* Phase = Boss->GetPhase();
	if (Phase && Phase->Spells.Num() > 0)
	{
		return Phase->Spells;
	}
	const FEwigfelsCreatureDef* Def = GetCreatureDef();
	return Def ? Def->Spells : None;
}

bool AEwigfelsEnemy::IsSurrendered() const
{
	return Boss->HasSurrendered();
}

FVector AEwigfelsEnemy::GetChest() const
{
	const FEwigfelsCreatureDef* Def = GetCreatureDef();
	return GetActorLocation() + FVector(0.0, 0.0, 115.0 * (Def ? Def->Look.Height : 1.f) - GetSimpleCollisionHalfHeight());
}

bool AEwigfelsEnemy::IsFighting(const APawn* Pawn, float HitMemory) const
{
	// Die KI gibt es nur auf dem Server, Mitspieler erkennen den Kampf an Angriff und Treffern
	const AEwigfelsEnemyController* AI = Cast<AEwigfelsEnemyController>(GetController());
	const APawn* Goal = AI ? Cast<APawn>(AI->GetTarget()) : nullptr;
	return !IsDefeated() && ((Goal && Goal->IsPlayerControlled()) || (Pawn && ThreatTarget == Pawn) || GetWorld()->GetTimeSeconds() - LastHitTime < HitMemory);
}

bool AEwigfelsEnemy::IsDefeated() const
{
	return Combat->IsDead() || IsSurrendered();
}

void AEwigfelsEnemy::PlaySurrenderPose()
{
	TelegraphUntil = 0.f;
	if (PlaceholderBody->IsActiveBody())
	{
		PlaceholderBody->AddRelativeLocation(FVector(0.f, 0.f, -45.f * GetActorScale3D().Z));
	}
}

void AEwigfelsEnemy::ApplyCreatureDef()
{
	const FEwigfelsCreatureDef* Def = GetCreatureDef();
	if (!Def || bDefApplied)
	{
		return;
	}
	bDefApplied = true;

	// Optik: echtes Mesh oder Platzhalter
	if (Body->Build(*Def) && !GetMesh()->GetSkeletalMeshAsset())
	{
		Tags.Add(TEXT("EigenerKoerper")); // festes Mesh: Platzhalter baut sich nicht auf
	}
	PlaceholderBody->SetLook(Def->Look.Body, Def->Look.Accent, Def->Look.Eyes, Def->Look.Height, Def->Look.bHood);
	const float Scale = Def->Look.Height;
	float Radius = 38.f * FMath::Sqrt(Scale);
	if (UStaticMesh* Shape = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Def->Look.BodyMesh)))
	{
		PlaceholderBody->SetBodyMesh(Shape, Def->Look.Motion);
		// Massige Körper: man läuft nicht hinein. shortcut: höchstens 150 cm, sonst passt die Wegfindung nicht mehr
		const FVector Extent = Shape->GetBounds().BoxExtent * Scale;
		Radius = FMath::Clamp(0.65f * FMath::Min(Extent.X, Extent.Y), Radius, FMath::Min(150.f, 90.f * Scale));
	}
	GetCapsuleComponent()->SetCapsuleSize(Radius, 90.f * Scale);

	GetCharacterMovement()->MaxWalkSpeed = Def->WalkSpeed;
	if (Def->Behavior == EEwigfelsCreatureBehavior::Dummy)
	{
		GetCharacterMovement()->DisableMovement();
	}

	Combat->DefaultMaxHealth = Def->Health;
	if (Combat->GetTeam() == EEwigfelsTeam::Enemy && Def->Behavior != EEwigfelsCreatureBehavior::Dummy)
	{
		Combat->DefaultMaxHealth = FEwigfelsDifficulty::Get().HealthFor(Def->Health, Def->Phases.Num() > 0);
	}
	Combat->ElementMultipliers = Def->ElementMultipliers;
	Combat->StaggerThreshold = Def->StaggerThreshold;
	if (HasAuthority())
	{
		Caster->SetLoadout(Def->Spells);
		Combat->SetWard(StartWard != EEwigfelsSpellCategory::None ? StartWard : Def->Ward);
	}
}

void AEwigfelsEnemy::OnRep_CreatureId()
{
	ApplyCreatureDef();
}

void AEwigfelsEnemy::BeginPlay()
{
	// Vor Super::BeginPlay, damit Komponenten (Platzhalter-Höhe, Max-Leben) die Werte beim Start schon haben
	ApplyCreatureDef();
	Super::BeginPlay();

	Caster->OnCastStarted.AddDynamic(this, &AEwigfelsEnemy::HandleCastStarted);
	Caster->OnSpellReleased.AddDynamic(this, &AEwigfelsEnemy::HandleSpellReleased);
	Combat->OnHitFeedback.AddDynamic(this, &AEwigfelsEnemy::HandleHitFeedback);
	Combat->OnDied.AddDynamic(this, &AEwigfelsEnemy::HandleDied);
	Combat->OnStaggered.AddDynamic(this, &AEwigfelsEnemy::HandleStaggered);
	Combat->OnDefenseChanged.AddDynamic(this, &AEwigfelsEnemy::HandleDefenseChanged);
	Combat->OnDefenseHit.AddDynamic(this, &AEwigfelsEnemy::HandleDefenseHit);
	HandleDefenseChanged();
}

// ---------------------------------------------------------------------------
// Schilde

void AEwigfelsEnemy::HandleDefenseChanged()
{
	Body->SetWard(Combat->GetWard());
	Body->SetGuardVisible(Combat->IsGuardUp());
}

void AEwigfelsEnemy::HandleDefenseHit(bool bBroken, bool bGuard, FVector Direction)
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const FVector Front = GetActorLocation() - Direction * 60.f;
	if (bGuard)
	{
		if (bBroken)
		{
			Body->ThrowGuardAway(Direction * 700.f + FVector(FMath::FRandRange(-250.f, 250.f), FMath::FRandRange(-250.f, 250.f), 620.f));
		}
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), Front, FRotator::ZeroRotator, FLinearColor(1.f, 0.75f, 0.4f),
			FVector(0.15f), FVector(bBroken ? 1.3f : 0.6f), 0.22f, bBroken ? 14000.f : 5000.f, 500.f);
	}
	else if (bBroken)
	{
		// HandleDefenseChanged kann schon gelaufen sein, darum Farbe weiß-violett neutral halten
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), GetActorLocation(), FRotator::ZeroRotator, FLinearColor(1.f, 0.9f, 0.8f),
			FVector(1.35f, 1.35f, 2.3f), FVector(3.2f), 0.3f, 22000.f, 900.f);
	}
	else
	{
		Body->FlashWard();
	}
	if (AEwigfelsSparkBurst* Sparks = GetWorld()->SpawnActor<AEwigfelsSparkBurst>())
	{
		Sparks->Setup(Front, -Direction, bGuard ? FLinearColor(1.f, 0.7f, 0.3f) : EwigfelsSpells::CategoryColor(Combat->GetWard()), bBroken ? 46 : 12, bBroken ? 900.f : 450.f);
	}
	if (HasAuthority() && bBroken && bGuard)
	{
		const FEwigfelsCreatureDef* Def = GetCreatureDef();
		GuardBackTime = GetWorld()->GetTimeSeconds() + (Def ? Def->GuardRestore : 7.f);
	}
}

void AEwigfelsEnemy::UpdateGuard()
{
	const FEwigfelsCreatureDef* Def = GetCreatureDef();
	if (Def && Def->bGuard)
	{
		// Beim Schlagen und Taumeln ist die Deckung offen
		Combat->SetGuard(!IsDefeated() && Combat->CanAct() && !Caster->IsCasting() && !bFlung && !GetCharacterMovement()->IsFalling()
			&& GetWorld()->GetTimeSeconds() >= GuardBackTime);
	}
}

// ---------------------------------------------------------------------------
// Wegschleudern

bool AEwigfelsEnemy::IsFlingVelocity(const FVector& Velocity)
{
	return Velocity.Size2D() > 850.f || Velocity.Z > 600.f || Velocity.Z < -1100.f;
}

void AEwigfelsEnemy::UpdateFling()
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (Combat->IsDead())
	{
		return;
	}
	LastVelocity = GetVelocity();
	const bool bHeld = Combat->HasStatus(TEXT("lifted"));
	if (!bFlung)
	{
		if (!bHeld && Move->IsFalling() && IsFlingVelocity(LastVelocity))
		{
			bFlung = true;
			bBounced = false;
			Body->StartRagdoll(LastVelocity, false);
		}
	}
	else if (Move->IsMovingOnGround())
	{
		bFlung = false;
		Body->LandRagdoll();
		if (HasAuthority())
		{
			Combat->Stagger(UEwigfelsCreatureBodyComponent::DownTime + UEwigfelsCreatureBodyComponent::RiseTime);
		}
	}
}

void AEwigfelsEnemy::FlingCorpse(const FVector& Velocity)
{
	Body->StartRagdoll(Velocity, true);
}

void AEwigfelsEnemy::NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation,
	FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit)
{
	Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);
	// Gegen die Wand oder in einen anderen Gegner geschleudert: ein Extra-Treffer pro Flug, beide bekommen ab
	if (!HasAuthority() || !bFlung || bBounced || Combat->IsDead() || FMath::Abs(HitNormal.Z) > 0.5f || LastVelocity.Size2D() < 600.f)
	{
		return;
	}
	bBounced = true;
	FEwigfelsDamageInfo Info;
	Info.Amount = 14.f;
	Info.Source = TEXT("aufprall");
	Info.HitLocation = HitLocation;
	Info.bCanBeBlocked = false;
	if (AEwigfelsEnemy* OtherEnemy = Cast<AEwigfelsEnemy>(Other))
	{
		OtherEnemy->GetCombat()->ApplyDamage(Info);
		OtherEnemy->GetCombat()->ApplyImpulse(LastVelocity.GetSafeNormal2D() * 900.f + FVector(0.f, 0.f, 260.f));
	}
	Combat->ApplyDamage(Info);
}

void AEwigfelsEnemy::SetRunning(bool bRun)
{
	if (const FEwigfelsCreatureDef* Def = GetCreatureDef())
	{
		// Status wirken auch auf Gegner (Unterkühlt, Zeitlupe aus dem Stillpunkt …)
		const float StatusMult = Combat ? Combat->GetMoveSpeedMultiplier() : 1.f;
		const FEwigfelsBossPhase* Phase = Boss->GetPhase();
		GetCharacterMovement()->MaxWalkSpeed = (bRun ? Def->RunSpeed : Def->WalkSpeed) * StatusMult * (Phase ? Phase->SpeedMultiplier : 1.f) * (bLightShy ? 0.5f : 1.f);
	}
}

bool AEwigfelsEnemy::IsTelegraphing() const
{
	return GetWorld() && GetWorld()->GetTimeSeconds() < TelegraphUntil;
}

float AEwigfelsEnemy::GetTelegraphRemaining() const
{
	return GetWorld() ? FMath::Max(0.f, TelegraphUntil - GetWorld()->GetTimeSeconds()) : 0.f;
}

void AEwigfelsEnemy::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Now = GetWorld()->GetTimeSeconds();
	UpdateFling();
	if (HasAuthority())
	{
		UpdateGuard();
	}
	if (PlaceholderBody->IsActiveBody())
	{
		// Vorwarnung baut sich über die Ausholzeit auf: je heller, desto näher der Schlag
		const float Remaining = TelegraphUntil - Now;
		PlaceholderBody->SetTelegraph(Remaining > 0.f ? FMath::Clamp(1.f - Remaining / 0.9f, 0.25f, 1.f) : 0.f);
	}
	// Übungspuppe heilt sich nach 2 s Ruhe
	if (HasAuthority() && !Combat->IsDead())
	{
		const FEwigfelsCreatureDef* Def = GetCreatureDef();
		if (Def && Def->Behavior == EEwigfelsCreatureBehavior::Dummy && Now - LastHitTime > 2.f)
		{
			Combat->Heal(60.f * DeltaSeconds);
		}
	}
}

void AEwigfelsEnemy::HandleCastStarted(FName SpellId, uint8 ChainIndex, float CastTime)
{
	TelegraphUntil = GetWorld()->GetTimeSeconds() + CastTime;
	TelegraphDuration = CastTime;
	bThreatUnblockable = false;
	if (const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(SpellId))
	{
		bThreatUnblockable = Spell->bUnblockable;
		PlaceholderBody->SetCastPose(1.f, Spell->Visual.Color, Spell->bTwoHanded);
		Body->PlayCast(CastTime, ChainIndex, Spell->bTwoHanded, bThreatUnblockable ? FLinearColor(1.f, 0.08f, 0.05f) : Spell->Visual.Color);
	}
}

void AEwigfelsEnemy::HandleSpellReleased(FName SpellId, FVector Origin, FVector Direction)
{
	TelegraphUntil = 0.f;
	if (HasAuthority())
	{
		ThreatTarget = nullptr;
	}
	PlaceholderBody->SetCastPose(0.f, FLinearColor::White, false);
	Body->EndCast(true);
	if (const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(SpellId))
	{
		EwigfelsSpellVisuals::PlayRelease(GetWorld(), *Spell, Origin, Direction, this);
	}
}

void AEwigfelsEnemy::HandleHitFeedback(float Amount, FVector Location, EEwigfelsHitResult Result, AActor* InstigatorActor)
{
	if (Amount > 0.f)
	{
		LastHitTime = GetWorld()->GetTimeSeconds();
		PlaceholderBody->PlayHit();
		Body->PlayHit(InstigatorActor ? InstigatorActor->GetActorLocation() - GetActorLocation() : GetActorForwardVector());
	}
}

void AEwigfelsEnemy::HandleStaggered(float Seconds)
{
	TelegraphUntil = 0.f;
	PlaceholderBody->SetCastPose(0.f, FLinearColor::White, false);
	Body->EndCast(false);
	if (HasAuthority())
	{
		ThreatTarget = nullptr;
		Caster->InterruptCast();
	}
}

void AEwigfelsEnemy::HandleDied(AActor* Killer)
{
	TelegraphUntil = 0.f;
	ThreatTarget = nullptr;
	PlaceholderBody->PlayDeath();
	// Zusammensacken mit Schwung: eigener Flug plus Stoß vom letzten Treffer
	const FVector Away = Killer ? (GetActorLocation() - Killer->GetActorLocation()).GetSafeNormal2D() : -GetActorForwardVector();
	Body->StartRagdoll(LastVelocity * 0.8f + Away * 420.f + FVector(0.f, 0.f, 190.f), true);
	Body->SetWard(EEwigfelsSpellCategory::None);
	if (Combat->IsGuardUp())
	{
		Body->ThrowGuardAway(Away * 250.f + FVector(0.f, 0.f, 200.f));
	}
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();

	if (HasAuthority())
	{
		Caster->InterruptCast();
		if (UEwigfelsCombatDirector* Director = GetWorld()->GetSubsystem<UEwigfelsCombatDirector>())
		{
			Director->ReleaseMeleeToken(this);
		}
		// Quest-Ziel {kind: defeat, target: <CreatureId>}
		if (UEwigfelsQuestSubsystem* Quests = GetGameInstance() && !Master.IsValid() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
		{
			Quests->ReportEvent(TEXT("defeat"), CreatureId.ToString());
		}
		const FEwigfelsCreatureDef* Def = GetCreatureDef();
		UEwigfelsInventorySubsystem* Bag = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr;
		if (Bag && Def && !Master.IsValid() && Combat->GetTeam() == EEwigfelsTeam::Enemy && Def->Behavior != EEwigfelsCreatureBehavior::Dummy)
		{
			Bag->AddGold(UEwigfelsInventorySubsystem::CoinsFor(Def->Health, Def->Phases.Num() > 0));
		}
		Combat->SetGuard(false);
		SetLifeSpan(Body->HasBody() ? 7.f : 4.f);
	}
}

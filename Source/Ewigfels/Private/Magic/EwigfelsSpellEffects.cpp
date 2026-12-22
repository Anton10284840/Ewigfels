// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "AI/EwigfelsEnemyController.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsForcedMotionComponent.h"
#include "CollisionQueryParams.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"

float EwigfelsSpellEffects::ComputeDamage(const FEwigfelsSpellEffect& Effect, const UEwigfelsCombatComponent* Target, bool& bOutConsume)
{
	bOutConsume = false;
	float Amount = Effect.Amount;
	if (!Effect.Bonus.IfStatus.IsNone() && Target && Target->HasStatus(Effect.Bonus.IfStatus))
	{
		Amount *= Effect.Bonus.Multiplier;
		bOutConsume = Effect.Bonus.bConsume;
	}
	return FMath::Max(0.f, Amount);
}

bool EwigfelsSpellEffects::IsInCone(const FVector& Origin, const FVector& Forward, float Range, float AngleDeg, const FVector& Point)
{
	FVector Delta = Point - Origin;
	Delta.Z *= 0.5f;
	const float Dist = Delta.Size();
	if (Dist > Range)
	{
		return false;
	}
	if (Dist < KINDA_SMALL_NUMBER)
	{
		return true;
	}
	const FVector Flat = FVector(Forward.X, Forward.Y, 0.f).GetSafeNormal();
	const FVector Dir = FVector(Delta.X, Delta.Y, 0.f).GetSafeNormal();
	if (Dir.IsNearlyZero())
	{
		return true; // direkt über/unter dem Wirker
	}
	const float CosHalf = FMath::Cos(FMath::DegreesToRadians(AngleDeg * 0.5f));
	return FVector::DotProduct(Flat, Dir) >= CosHalf;
}

namespace
{
	bool HasLineOfSight(UWorld* World, const FVector& From, const AActor* Target, const AActor* Caster)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsSpellLOS), false, Caster);
		Params.AddIgnoredActor(Target);
		FHitResult Hit;
		return !World->LineTraceSingleByChannel(Hit, From, Target->GetActorLocation(), ECC_Visibility, Params);
	}

	TArray<AActor*> OverlapHostiles(AActor* Caster, const FVector& Origin, float Radius, const AActor* Ignore)
	{
		TArray<AActor*> Out;
		UWorld* World = Caster ? Caster->GetWorld() : nullptr;
		if (!World)
		{
			return Out;
		}
		TArray<FOverlapResult> Overlaps;
		FCollisionObjectQueryParams Objects;
		Objects.AddObjectTypesToQuery(ECC_Pawn);
		Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsSpellOverlap), false, Caster);
		World->OverlapMultiByObjectType(Overlaps, Origin, FQuat::Identity, Objects, FCollisionShape::MakeSphere(Radius), Params);
		for (const FOverlapResult& O : Overlaps)
		{
			AActor* A = O.GetActor();
			if (!A || A == Ignore || Out.Contains(A))
			{
				continue;
			}
			const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(A);
			if (Combat && !Combat->IsDead() && UEwigfelsCombatComponent::AreHostile(Caster, A))
			{
				Out.Add(A);
			}
		}
		return Out;
	}
}

TArray<AActor*> EwigfelsSpellEffects::GatherCone(AActor* Caster, const FVector& Origin, const FVector& Forward, float Range, float AngleDeg)
{
	TArray<AActor*> Out;
	for (AActor* A : OverlapHostiles(Caster, Origin, Range, nullptr))
	{
		if (IsInCone(Origin, Forward, Range, AngleDeg, A->GetActorLocation()) && HasLineOfSight(Caster->GetWorld(), Origin, A, Caster))
		{
			Out.Add(A);
		}
	}
	return Out;
}

TArray<AActor*> EwigfelsSpellEffects::GatherSphere(AActor* Caster, const FVector& Origin, float Radius, const AActor* Ignore)
{
	TArray<AActor*> Out;
	for (AActor* A : OverlapHostiles(Caster, Origin, Radius, Ignore))
	{
		if (HasLineOfSight(Caster->GetWorld(), Origin, A, Caster))
		{
			Out.Add(A);
		}
	}
	return Out;
}

TArray<AActor*> EwigfelsSpellEffects::TraceBeam(AActor* Caster, const FVector& Origin, const FVector& Direction, float Range, float Radius,
	int32 MaxTargets, FVector& OutEnd, FVector& OutNormal)
{
	TArray<AActor*> Out;
	const FVector Dir = Direction.GetSafeNormal();
	OutEnd = Origin + Dir * Range;
	OutNormal = -Dir;
	UWorld* World = Caster ? Caster->GetWorld() : nullptr;
	if (!World || Dir.IsNearlyZero())
	{
		return Out;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsBeam), false, Caster);

	// 1) Wand: dünne Linie, damit der Strahl nicht an Kanten hängen bleibt
	FHitResult Wall;
	float Length = Range;
	if (World->LineTraceSingleByChannel(Wall, Origin, OutEnd, ECC_Visibility, Params) && !Cast<APawn>(Wall.GetActor()))
	{
		Length = Wall.Distance;
		OutEnd = Wall.ImpactPoint;
		OutNormal = Wall.ImpactNormal;
	}

	// 2) Ziele: dicker Sweep bis zur Wand, sortiert nach Abstand
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	TArray<FHitResult> Hits;
	World->SweepMultiByObjectType(Hits, Origin, Origin + Dir * Length, FQuat::Identity, Objects, FCollisionShape::MakeSphere(FMath::Max(1.f, Radius)), Params);
	Hits.Sort([](const FHitResult& A, const FHitResult& B) { return A.Distance < B.Distance; });
	for (const FHitResult& H : Hits)
	{
		AActor* A = H.GetActor();
		if (!A || A == Caster || Out.Contains(A) || !UEwigfelsCombatComponent::AreHostile(Caster, A))
		{
			continue;
		}
		const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(A);
		if (!Combat || Combat->IsDead())
		{
			continue;
		}
		Out.Add(A);
		if (Out.Num() >= FMath::Max(1, MaxTargets))
		{
			// Strahl endet im letzten Ziel (Brusthöhe statt Kapselrand sieht besser aus)
			OutEnd = FMath::ClosestPointOnSegment(A->GetActorLocation(), Origin, Origin + Dir * Length);
			OutNormal = -Dir;
			break;
		}
	}
	return Out;
}

bool EwigfelsSpellEffects::Blink(ACharacter* Character, float Distance)
{
	UCharacterMovementComponent* Move = Character ? Character->GetCharacterMovement() : nullptr;
	if (!Move || Distance <= 0.f)
	{
		return false;
	}
	const FVector Input = Move->GetCurrentAcceleration().GetSafeNormal2D();
	const FVector Dir = Input.IsNearlyZero() ? Character->GetActorForwardVector() : Input;
	const FVector From = Character->GetActorLocation();

	// Wände halten auf, Figuren und alles mit dem Tag "Gitter" nicht
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsBlink), false, Character);
	float Reach = Distance;
	for (int32 Tries = 0; Tries < 12; ++Tries)
	{
		FHitResult Hit;
		if (!Character->GetWorld()->SweepSingleByChannel(Hit, From, From + Dir * Distance, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(18.f), Params))
		{
			break;
		}
		AActor* Blocker = Hit.GetActor();
		if (Blocker && (Blocker->IsA<APawn>() || Blocker->ActorHasTag(TEXT("Gitter"))))
		{
			Params.AddIgnoredActor(Blocker);
			continue;
		}
		Reach = FMath::Max(0.f, Hit.Distance - 45.f);
		break;
	}
	for (; Reach >= 100.f; Reach -= 60.f)
	{
		if (Character->TeleportTo(From + Dir * Reach + FVector(0.0, 0.0, 6.0), Character->GetActorRotation()))
		{
			return true;
		}
	}
	return false;
}

AActor* EwigfelsSpellEffects::FindAlly(AActor* Caster, const FVector& Direction, float Range)
{
	const UEwigfelsCombatComponent* Own = UEwigfelsCombatComponent::Find(Caster);
	AActor* Best = Caster;
	float BestFacing = 0.75f;
	for (TActorIterator<APawn> It(Caster->GetWorld()); Own && It; ++It)
	{
		const UEwigfelsCombatComponent* Combat = *It != Caster ? UEwigfelsCombatComponent::Find(*It) : nullptr;
		const FVector To = It->GetActorLocation() - Caster->GetActorLocation();
		// Eigene Seite oder Unbeteiligte (Begleiter bei Eskorten)
		if (!Combat || Combat->IsDead() || To.Size() > Range || (Combat->GetTeam() != Own->GetTeam() && Combat->GetTeam() != EEwigfelsTeam::Neutral))
		{
			continue;
		}
		const float Facing = FVector::DotProduct(To.GetSafeNormal2D(), Direction.GetSafeNormal2D());
		if (Facing > BestFacing)
		{
			BestFacing = Facing;
			Best = *It;
		}
	}
	return Best;
}

float EwigfelsSpellEffects::AirComboMultiplier(const AActor* Target, const AActor* Caster, FName SpellId)
{
	if (!Target || Target == Caster)
	{
		return 1.f;
	}
	// Zauber-Kombo: von einer ANDEREN Weise hochgehalten → großer Bonus (erst anheben, dann Schaden hinterher)
	if (const UEwigfelsForcedMotionComponent* Motion = Target->FindComponentByClass<UEwigfelsForcedMotionComponent>())
	{
		if (Motion->IsHeld())
		{
			return Motion->IsHeldBy(Caster, SpellId) ? 1.f : AirComboHeldBonus;
		}
	}
	// In der Luft (hochgeschleudert, gestoßen): kleinerer Bonus
	if (const ACharacter* Character = Cast<ACharacter>(Target))
	{
		if (Character->GetCharacterMovement() && Character->GetCharacterMovement()->IsFalling())
		{
			return AirComboFallingBonus;
		}
	}
	return 1.f;
}

void EwigfelsSpellEffects::ApplyEffects(const FEwigfelsSpellDef& Spell, const TArray<FEwigfelsSpellEffect>& Effects,
	const FEwigfelsSpellHit& Hit, AActor* Attacker)
{
	AActor* Target = Hit.Target;
	if (!Target || !Target->HasAuthority())
	{
		return;
	}
	UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Target);

	if (Combat && Hit.Caster && Hit.Caster != Target && UEwigfelsCombatComponent::AreHostile(Hit.Caster, Target)
		&& Combat->TestDefense(Spell.Category, Hit.Caster, Hit.Location) == EEwigfelsDefense::Absorbed)
	{
		return; // falsche Farbe: alles prallt ab
	}
	const ACharacter* Body = Cast<ACharacter>(Target);
	const bool bAirborne = Body && Body->GetCharacterMovement() && Body->GetCharacterMovement()->IsFalling();

	FVector Push = Hit.Direction;
	Push.Z = 0.f;
	Push = Push.GetSafeNormal();
	if (Push.IsNearlyZero() && Hit.Caster)
	{
		Push = (Target->GetActorLocation() - Hit.Caster->GetActorLocation()).GetSafeNormal2D();
	}

	for (const FEwigfelsSpellEffect& Effect : Effects)
	{
		if (Effect.bChainEndOnly && !Hit.bChainEnd)
		{
			continue;
		}
		if (Effect.bToCaster)
		{
			// Wirkt auf die Zaubernde (z. B. Atem zurück beim Treffer)
			if (Hit.Caster && Hit.Caster != Target)
			{
				FEwigfelsSpellEffect Own = Effect;
				Own.bToCaster = false;
				FEwigfelsSpellHit Self = Hit;
				Self.Target = Hit.Caster;
				Self.Location = Hit.Caster->GetActorLocation();
				ApplyEffects(Spell, TArray<FEwigfelsSpellEffect>{ Own }, Self, Attacker);
			}
			continue;
		}
		switch (Effect.Type)
		{
		case EEwigfelsSpellEffectType::Damage:
			if (Combat && !Combat->IsDead())
			{
				bool bConsume = false;
				FEwigfelsDamageInfo Info;
				Info.Amount = ComputeDamage(Effect, Combat, bConsume) * Hit.DamageScale * EwigfelsSpellEffects::AirComboMultiplier(Target, Hit.Caster, Spell.Id);
				UEwigfelsSpellCasterComponent* Attacking = Hit.Caster && Hit.Caster != Target ? Hit.Caster->FindComponentByClass<UEwigfelsSpellCasterComponent>() : nullptr;
				Info.Amount *= Attacking ? Attacking->ConsumeAmbush() : 1.f;
				Info.Element = Effect.Element;
				Info.Instigator = Hit.Caster;
				Info.Source = Spell.Id;
				Info.HitLocation = Hit.Location;
				Info.bCanBeBlocked = !Spell.bUnblockable;
				if (bConsume)
				{
					Combat->RemoveStatus(Effect.Bonus.IfStatus);
				}
				const EEwigfelsHitResult Result = Combat->ApplyDamage(Info);
				if (Result == EEwigfelsHitResult::Parried)
				{
					return; // Parade schluckt den Rest der Weise (kein Status, kein Stoß)
				}
			}
			break;

		case EEwigfelsSpellEffectType::Status:
			if (Combat && !Combat->IsDead())
			{
				Combat->ApplyStatus(Effect.Status, Effect.Duration, Hit.Caster);
			}
			break;

		case EEwigfelsSpellEffectType::Knockback:
			if (Combat && !Combat->IsDead())
			{
				if (UEwigfelsForcedMotionComponent* Motion = UEwigfelsForcedMotionComponent::FindOrAdd(Target))
				{
					Motion->Release(); // Stoß befreit aus dem Halten
					if (Spell.OnLand.Num() > 0)
					{
						Motion->ExpectLanding(Spell.Id, Hit.Caster);
					}
				}
				Combat->ApplyImpulse(Push * Effect.Amount + FVector::UpVector * Effect.Up);
			}
			break;

		case EEwigfelsSpellEffectType::Lift:
			if (Combat && !Combat->IsDead())
			{
				if (UEwigfelsForcedMotionComponent* Motion = UEwigfelsForcedMotionComponent::FindOrAdd(Target))
				{
					Motion->Lift(Effect.Amount, Effect.Duration > 0.f ? Effect.Duration : 4.f, Spell.Id, Hit.Caster);
				}
			}
			break;

		case EEwigfelsSpellEffectType::Slam:
			if (Combat && !Combat->IsDead())
			{
				if (UEwigfelsForcedMotionComponent* Motion = UEwigfelsForcedMotionComponent::FindOrAdd(Target))
				{
					Motion->Slam(Effect.Amount, Spell.Id, Hit.Caster);
				}
			}
			break;

		case EEwigfelsSpellEffectType::Pull:
			if (Combat)
			{
				Combat->ApplyImpulse(-Push * Effect.Amount + FVector::UpVector * FMath::Max(Effect.Up, 150.f));
			}
			break;

		case EEwigfelsSpellEffectType::RestoreAtem:
			if (UEwigfelsSpellCasterComponent* Caster = Target->FindComponentByClass<UEwigfelsSpellCasterComponent>())
			{
				Caster->RestoreAtem(Effect.Amount);
			}
			break;

		case EEwigfelsSpellEffectType::Heal:
			if (Combat)
			{
				Combat->Heal(Effect.Amount);
			}
			break;

		case EEwigfelsSpellEffectType::Interrupt:
			if (Combat && !Combat->IsDead())
			{
				UEwigfelsSpellCasterComponent* TargetCaster = Target->FindComponentByClass<UEwigfelsSpellCasterComponent>();
				const bool bWasWindingUp = TargetCaster && TargetCaster->IsWindingUp();
				if (bWasWindingUp)
				{
					TargetCaster->InterruptCast();
				}
				if (Effect.Amount > 0.f)
				{
					Combat->Stagger(Effect.Amount);
				}
				// Strafe nur, wenn wirklich eine Weise abgebrochen wurde
				if (bWasWindingUp && !Effect.Status.IsNone())
				{
					Combat->ApplyStatus(Effect.Status, Effect.Duration, Hit.Caster);
				}
			}
			break;

		case EEwigfelsSpellEffectType::Blink:
			EwigfelsSpellEffects::Blink(Cast<ACharacter>(Target), Effect.Amount);
			break;

		case EEwigfelsSpellEffectType::Link:
			if (Combat && !Combat->IsDead())
			{
				// Partner: der nächste andere Gegner im Umkreis von 10 m
				UEwigfelsCombatComponent* Partner = nullptr;
				float Best = FLT_MAX;
				for (AActor* Other : GatherSphere(Hit.Caster, Target->GetActorLocation(), 1000.f, Target))
				{
					const float Dist = FVector::DistSquared(Other->GetActorLocation(), Target->GetActorLocation());
					if (Dist < Best)
					{
						Best = Dist;
						Partner = UEwigfelsCombatComponent::Find(Other);
					}
				}
				if (Partner)
				{
					Combat->LinkWith(Partner, Effect.Amount, Effect.Duration);
					if (!Effect.Status.IsNone())
					{
						Combat->ApplyStatus(Effect.Status, Effect.Duration, Hit.Caster);
						Partner->ApplyStatus(Effect.Status, Effect.Duration, Hit.Caster);
					}
				}
			}
			break;

		case EEwigfelsSpellEffectType::Transform:
		case EEwigfelsSpellEffectType::Calm:
			if (const AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(Target); Enemy && !Enemy->IsDefeated())
			{
				const FEwigfelsCreatureDef* Def = Enemy->GetCreatureDef();
				const bool bWorks = Def && Def->Phases.IsEmpty() && (Effect.Type == EEwigfelsSpellEffectType::Calm ? Def->bAnimal : Def->Health <= Effect.Amount);
				if (bWorks)
				{
					Enemy->GetCaster()->InterruptCast();
					Combat->ApplyStatus(Effect.Status, Effect.Duration, Hit.Caster);
				}
			}
			break;

		case EEwigfelsSpellEffectType::Rewind:
			if (AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(Target); Enemy && !Enemy->IsDefeated())
			{
				// Vor seinen Zauber zurück; große Bosse bleiben stehen
				Enemy->GetCaster()->InterruptCast();
				const FEwigfelsCreatureDef* Def = Enemy->GetCreatureDef();
				const AEwigfelsEnemyController* AI = Cast<AEwigfelsEnemyController>(Enemy->GetController());
				if (AI && Def && Def->Phases.IsEmpty())
				{
					Enemy->TeleportTo(AI->GetPastLocation(), Enemy->GetActorRotation());
				}
				if (Effect.Amount > 0.f)
				{
					Combat->Stagger(Effect.Amount);
				}
			}
			break;

		case EEwigfelsSpellEffectType::StaggerAttacker:
			if (UEwigfelsCombatComponent* AttackerCombat = UEwigfelsCombatComponent::Find(Attacker))
			{
				AttackerCombat->Stagger(FMath::Max(0.2f, Effect.Amount));
			}
			break;

		default:
			break; // wirkt nur auf Dinge (UEwigfelsSpellTargetComponent)
		}
	}

	// Jonglieren: Grundangriffe und Schadensweisen halten ein Ziel in der Luft, Kraft schleudert es weg
	if (bAirborne && Combat && !Combat->IsDead() && Hit.Caster != Target
		&& (Spell.Category == EEwigfelsSpellCategory::None || Spell.Category == EEwigfelsSpellCategory::Damage))
	{
		if (UEwigfelsForcedMotionComponent* Motion = UEwigfelsForcedMotionComponent::FindOrAdd(Target))
		{
			Motion->Juggle(Push);
		}
	}
}

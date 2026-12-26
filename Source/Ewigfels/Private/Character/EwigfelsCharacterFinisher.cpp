// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Finisher des Spielers: verbraucht alle vollen Segmente der Kombo-Leiste, trifft den besten Gegner vorn
// unblockbar, schleudert ihn weg. Optik: Zeitlupe (nur Einzelspiel), starker Kamera-Ruck, großer Lichtbruch.

#include "Character/EwigfelsCharacter.h"
#include "AI/EwigfelsEnemy.h"
#include "Combat/EwigfelsComboComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "EwigfelsCharacter"

namespace
{
	const FLinearColor EwigfelsFinisherColor(0.7f, 0.55f, 0.35f); // gedämpft, damit man den Kampf noch sieht
}

void AEwigfelsCharacter::InputFinisher()
{
	if (bInputBlocked || !Combat->CanAct() || !Combo)
	{
		return;
	}
	if (Combo->GetFullSegments() < 1)
	{
		ShowMessage(LOCTEXT("FinisherEmpty", "Finisher-Leiste noch nicht voll"), FLinearColor(0.85f, 0.75f, 1.f), 0.8f);
		return;
	}
	if (!FindFinisherTarget())
	{
		// Leiste bleibt voll, der Server würde hier auch nichts tun
		ShowMessage(LOCTEXT("FinisherNoTarget", "Kein Gegner in Reichweite"), FLinearColor(0.85f, 0.75f, 1.f), 0.8f);
		return;
	}
	Server_Finisher();
}

AActor* AEwigfelsCharacter::FindFinisherTarget() const
{
	TArray<FOverlapResult> Overlaps;
	FCollisionObjectQueryParams Objects(ECC_Pawn);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsFinisher), false, this);
	GetWorld()->OverlapMultiByObjectType(Overlaps, GetActorLocation(), FQuat::Identity, Objects, FCollisionShape::MakeSphere(FinisherRange), Params);

	const FVector Aim = GetBaseAimRotation().Vector().GetSafeNormal2D();
	AActor* Best = nullptr;
	float BestScore = -1.f;
	for (const FOverlapResult& O : Overlaps)
	{
		AActor* A = O.GetActor();
		const UEwigfelsCombatComponent* Other = A ? A->FindComponentByClass<UEwigfelsCombatComponent>() : nullptr;
		if (!Other || A == this || Other->IsDead() || !UEwigfelsCombatComponent::AreHostile(this, A))
		{
			continue;
		}
		const FVector To = A->GetActorLocation() - GetActorLocation();
		const float Facing = FVector::DotProduct(Aim, To.GetSafeNormal2D());
		if (Facing < 0.2f)
		{
			continue; // nur was grob vor einem steht
		}
		const float Score = Facing * 2.f - To.Size() / FinisherRange;
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = A;
		}
	}
	return Best;
}

void AEwigfelsCharacter::Server_Finisher_Implementation()
{
	if (!Combo || !Combat->CanAct() || Combat->IsDead())
	{
		return;
	}
	const int32 Segments = Combo->GetFullSegments();
	AActor* Target = Segments > 0 ? FindFinisherTarget() : nullptr;
	if (!Target || !Combo->TrySpendSegments(Segments))
	{
		return;
	}
	Caster->CancelForDefense(); // laufende Weise abbrechen, Finisher hat Vorrang
	Combat->SetInvulnerableFor(0.6f);

	const FVector At = Target->GetActorLocation();
	FEwigfelsDamageInfo Info;
	Info.Amount = FinisherDamagePerSegment * Segments;
	Info.Instigator = this;
	Info.Source = TEXT("finisher");
	Info.HitLocation = At;
	Info.bCanBeBlocked = false;
	if (UEwigfelsCombatComponent* Victim = Target->FindComponentByClass<UEwigfelsCombatComponent>())
	{
		Victim->TestDefense(EEwigfelsSpellCategory::Any, this, At); // Finisher bricht jeden Schild
		Victim->ApplyDamage(Info);
	}
	// Wegschleudern: nach hinten und hoch, stärker mit mehr Segmenten
	if (ACharacter* Hit = Cast<ACharacter>(Target))
	{
		const FVector Away = (At - GetActorLocation()).GetSafeNormal2D();
		const float K = 0.7f + 0.3f * Segments;
		Hit->LaunchCharacter(Away * FinisherLaunch * K + FVector(0.f, 0.f, 650.f * K), true, true);
	}
	Multicast_FinisherFx(Target, At, static_cast<uint8>(Segments));
}

void AEwigfelsCharacter::Multicast_FinisherFx_Implementation(AActor* Target, FVector_NetQuantize Location, uint8 Segments)
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const float K = FMath::Clamp(static_cast<float>(Segments), 1.f, 3.f);
	AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(Target);
	if (Enemy && Enemy->GetCombat()->IsDead())
	{
		Enemy->FlingCorpse((Enemy->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() * 900.f * (0.7f + 0.3f * K) + FVector(0.f, 0.f, 480.f));
	}
	// Lichtbruch: heller Kern, weite Druckwelle, Säule nach oben
	EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), Location, FRotator::ZeroRotator, EwigfelsFinisherColor,
		FVector(0.3f), FVector(1.8f * K), 0.35f, 6000.f * K, 1200.f);
	EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("cylinder"), Location, FRotator::ZeroRotator, FLinearColor(0.75f, 0.55f, 1.f),
		FVector(0.2f, 0.2f, 0.5f), FVector(0.6f * K, 0.6f * K, 8.f), 0.6f, 0.f, 0.f);
	EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), Location - FVector(0.f, 0.f, 80.f), FRotator::ZeroRotator, EwigfelsFinisherColor,
		FVector(0.5f, 0.5f, 0.03f), FVector(9.f * K, 9.f * K, 0.03f), 0.5f, 0.f, 0.f);

	if (IsLocallyControlled())
	{
		AddCameraPunch(-1.5f * K, FMath::FRandRange(-0.5f, 0.5f));
		ShowMessage(LOCTEXT("Finisher", "Lichtbruch!"), EwigfelsFinisherColor, 1.4f);
		// Kurze Zeitlupe, nur im Einzelspiel (im Koop würde sie alle bremsen)
		if (GetNetMode() == NM_Standalone)
		{
			UGameplayStatics::SetGlobalTimeDilation(this, 0.25f);
			FTimerHandle Restore;
			TWeakObjectPtr<AEwigfelsCharacter> Self(this);
			// Timer läuft in Spielzeit: 0.1 s Spielzeit ≈ 0.4 s echt bei 0.25
			GetWorldTimerManager().SetTimer(Restore, FTimerDelegate::CreateLambda([Self]()
			{
				if (Self.IsValid())
				{
					UGameplayStatics::SetGlobalTimeDilation(Self.Get(), 1.f);
				}
			}), 0.1f, false);
		}
	}
}

#undef LOCTEXT_NAMESPACE

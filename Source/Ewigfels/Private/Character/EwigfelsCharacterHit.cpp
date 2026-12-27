// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Getroffen werden: Ein wuchtiger Zauber schleudert die Figur weg (von vorn: rücklings fallen, über den Rücken wieder auf die
// Füße; von hinten: nach vorn geworfen und abrollen), ein leichter lässt sie taumeln. Der Server entscheidet und schiebt die
// Kapsel, die Bewegung läuft auf jedem Rechner. Wer liegt, ist kurz unverwundbar. Clips: Scripts/Python/build_treffer.py.

#include "Character/EwigfelsCharacter.h"
#include "Character/EwigfelsDodgeRollComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "World/EwigfelsSound.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TimerManager.h"

namespace
{
	constexpr float HeavyDamage = 25.f, HeavyImpulse = 650.f; // ab hier fliegt die Figur
	constexpr float LightDamage = 8.f, LightImpulse = 300.f;  // ab hier taumelt sie
	constexpr float HeavySpeed = 640.f, HeavyUp = 300.f, LightSpeed = 330.f, LightUp = 70.f;
	constexpr float HeavySeconds = 1.3f, LightSeconds = 0.5f; // so lange keine Eingabe
	constexpr float HeavyPause = 3.5f, LightPause = 2.f;      // so lange danach nicht schon wieder
	constexpr float AirPose = 0.5f;                           // Stelle im Wurf-Clip kurz vor dem Aufprall

	const TCHAR* HitMontageName(bool bHeavy, bool bFront)
	{
		return bHeavy ? (bFront ? TEXT("AM_Treffer_Wurf") : TEXT("AM_Treffer_Sturz")) : (bFront ? TEXT("AM_Treffer_Taumeln") : TEXT("AM_Treffer_Stolpern"));
	}
}

bool AEwigfelsCharacter::IsHitReacting() const
{
	return GetWorld()->GetTimeSeconds() < HitReactUntil;
}

void AEwigfelsCharacter::HandleImpulse(const FVector& Velocity)
{
	const float Speed = Velocity.Size2D();
	if (Speed >= LightImpulse)
	{
		ReactToHit(Velocity, Speed >= HeavyImpulse);
	}
}

void AEwigfelsCharacter::ReactToDamage(float Amount, const AActor* Attacker)
{
	if (Amount >= LightDamage && Attacker && Attacker != this)
	{
		ReactToHit(GetActorLocation() - Attacker->GetActorLocation(), Amount >= HeavyDamage);
	}
}

void AEwigfelsCharacter::ReactToHit(const FVector& Push, bool bHeavy)
{
	const float Now = GetWorld()->GetTimeSeconds();
	const FVector Away = Push.GetSafeNormal2D();
	// Schaden und Stoß desselben Zaubers kommen nacheinander: der Stoß darf ein Taumeln zum Wurf machen
	const bool bUpgrade = bHeavy && !bHitHeavy && Now - HitReactTime < 0.05f;
	if (!HasAuthority() || Combat->IsDead() || Away.IsNearlyZero() || IsDodging() || Caster->IsShieldUp() || (Now < HitReactAgain && !bUpgrade))
	{
		return;
	}
	HitReactAgain = Now + (bHeavy ? HeavyPause : LightPause);
	Combat->Stagger(bHeavy ? HeavySeconds : LightSeconds);
	if (bHeavy)
	{
		Combat->SetInvulnerableFor(HeavySeconds + 0.4f);
	}
	Multicast_HitReact(Away, bHeavy);
	// Im nächsten Bild, sonst überschreibt der Stoß des Zaubers diesen Schwung
	GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this, Away, bHeavy]()
	{
		if (!Combat->IsDead() && bHitHeavy == bHeavy)
		{
			LaunchCharacter(Away * (bHeavy ? HeavySpeed : LightSpeed) + FVector(0.f, 0.f, bHeavy ? HeavyUp : LightUp), true, true);
		}
	}));
}

void AEwigfelsCharacter::Multicast_HitReact_Implementation(FVector_NetQuantizeNormal Away, bool bHeavy)
{
	const bool bFront = (FVector(Away) | GetActorForwardVector()) <= 0.f;
	HitReactTime = GetWorld()->GetTimeSeconds();
	HitReactUntil = HitReactTime + (bHeavy ? HeavySeconds : LightSeconds);
	bHitHeavy = bHeavy;
	HitMontage = nullptr;
	LocalCastPoseUntil = 0.f;
	StandingMontage = nullptr;
	DodgeRoll->StopRoll();
	if (HasAuthority() || IsLocallyControlled())
	{
		SetActorRotation((bFront ? -FVector(Away) : FVector(Away)).Rotation());
	}
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const TCHAR* Name = HitMontageName(bHeavy, bFront);
	HitMontage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(FString::Printf(TEXT("/Game/Animations/Combat/Treffer/%s.%s"), Name, Name))));
	if (HitMontage)
	{
		PlayAnimMontage(HitMontage);
	}
	if (IsLocallyControlled())
	{
		AddCameraShake(bHeavy ? 1.8f : 0.8f, bHeavy ? 0.4f : 0.25f);
		AddCameraPunch(bHeavy ? -3.f : -1.2f, bFront ? 0.8f : -0.8f);
	}
}

void AEwigfelsCharacter::UpdateHitReact()
{
	UAnimInstance* Anim = HitMontage && GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (!Anim || !Anim->Montage_IsActive(HitMontage))
	{
		HitMontage = nullptr;
		return;
	}
	// Wer von einer Kante fliegt, bleibt in der Flugpose, bis er aufkommt
	const bool bWaitForGround = bHitHeavy && GetCharacterMovement()->IsFalling() && Anim->Montage_GetPosition(HitMontage) >= AirPose
		&& GetWorld()->GetTimeSeconds() - HitReactTime < 4.f;
	Anim->Montage_SetPlayRate(HitMontage, bWaitForGround ? 0.02f : 1.f);
}

void AEwigfelsCharacter::LandHitReact()
{
	if (bHitHeavy && IsHitReacting())
	{
		UEwigfelsSoundSubsystem::PlayAt(GetWorld(), TEXT("Aufkommen"), GetActorLocation());
		if (IsLocallyControlled())
		{
			AddCameraShake(1.1f, 0.25f);
		}
	}
}

// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Getroffen werden: Ein wuchtiger Zauber schleudert die Figur weg (von vorn: rücklings, liegen, über die Schulter auf die Füße;
// von hinten: bäuchlings, liegen, hochstemmen), ein leichter lässt sie taumeln. Der Server entscheidet und schiebt die
// Kapsel, die Bewegung läuft auf jedem Rechner. Wer liegt, ist kurz unverwundbar. Clips: Scripts/Python/build_treffer.py.

#include "Character/EwigfelsCharacter.h"
#include "Character/EwigfelsDodgeRollComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "World/EwigfelsSound.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TimerManager.h"

namespace
{
	constexpr float HeavyDamage = 25.f, HeavyImpulse = 650.f; // ab hier fliegt die Figur
	constexpr float LightDamage = 8.f, LightImpulse = 300.f;  // ab hier taumelt sie
	constexpr float HeavySpeed = 720.f, HeavyUp = 330.f, LightSpeed = 330.f, LightUp = 70.f;
	constexpr float HeavySeconds = 2.45f, LightSeconds = 0.6f; // so lange keine Eingabe
	constexpr float HeavyPause = 5.5f, LightPause = 2.2f;     // so lange danach nicht schon wieder
	constexpr float AirPose = 0.6f, ImpactPose = 0.68f;       // Stellen im Clip kurz vor und beim Aufprall
	constexpr float SlideSpeed = 360.f, SlideSeconds = 0.55f; // Rutschen nach dem Aufprall
	constexpr float RollFrom = 1.78f, RollTo = 2.28f, RollSpeed = 170.f; // Rolle rückwärts auf die Füße (nur von vorn)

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
	bHitFront = bFront;
	HitAway = FVector(Away);
	HitLandTime = 0.f;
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
	// Weißer Blitz dort, wo der Zauber einschlägt; von hinten läge er vor der Kamera und verdeckte die Figur
	if (bFront)
	{
		const FVector Point = GetActorLocation() - HitAway * 28.f + FVector(0.f, 0.f, 25.f);
		EwigfelsSpellVisuals::SpawnNiagaraAt(GetWorld(), FSoftObjectPath(TEXT("/Game/VFX/Neu/NS_funkenstoss_Impact.NS_funkenstoss_Impact")), Point, (-HitAway).Rotation(),
			FLinearColor(0.8f, 0.9f, 1.f), bHeavy ? 0.55f : 0.35f, FLinearColor(0.9f, 0.95f, 1.f), FLinearColor::White);
	}
	if (IsLocallyControlled())
	{
		AddCameraShake(bHeavy ? 1.8f : 0.8f, bHeavy ? 0.4f : 0.25f);
		AddCameraPunch(bHeavy ? -3.f : -1.2f, bFront ? 0.8f : -0.8f);
	}
}

void AEwigfelsCharacter::PlayBump(bool bHard)
{
	if (IsHitReacting() || IsDodging() || Caster->IsCasting() || Caster->IsShieldUp() || GetWorld()->GetTimeSeconds() < LocalCastPoseUntil)
	{
		return;
	}
	if (UAnimMontage* Shoulder = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(TEXT("/Game/Animations/Combat/Treffer/AM_Treffer_Schulter.AM_Treffer_Schulter")))))
	{
		PlayAnimMontage(Shoulder, bHard ? 1.f : 1.2f);
	}
	if (IsLocallyControlled())
	{
		AddCameraShake(bHard ? 0.45f : 0.2f, 0.18f);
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
	if (!bHitHeavy || HitLandTime <= 0.f || GetCharacterMovement()->IsFalling() || !(HasAuthority() || IsLocallyControlled()))
	{
		return;
	}
	const float Slide = 1.f - (GetWorld()->GetTimeSeconds() - HitLandTime) / SlideSeconds;
	const float Pose = Anim->Montage_GetPosition(HitMontage);
	if (Slide > 0.f)
	{
		GetCharacterMovement()->Velocity = HitAway * SlideSpeed * Slide;
	}
	else if (bHitFront && Pose > RollFrom && Pose < RollTo)
	{
		GetCharacterMovement()->Velocity = HitAway * RollSpeed;
	}
}

void AEwigfelsCharacter::LandHitReact()
{
	if (bHitHeavy && IsHitReacting() && HitLandTime <= 0.f)
	{
		HitLandTime = GetWorld()->GetTimeSeconds();
		UAnimInstance* Anim = HitMontage && GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
		if (Anim && Anim->Montage_IsActive(HitMontage) && Anim->Montage_GetPosition(HitMontage) < ImpactPose)
		{
			Anim->Montage_SetPosition(HitMontage, ImpactPose); // Aufprall in Bild und Ton gleichzeitig
		}
		const FVector Floor = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight())
			+ HitAway * (bHitFront ? 0.f : 130.f); // Staub hinter der Figur, nicht zwischen ihr und der Kamera
		EwigfelsSpellVisuals::SpawnNiagaraAt(GetWorld(), FSoftObjectPath(TEXT("/Game/VFX/Neu/NS_erdweise_Impact.NS_erdweise_Impact")), Floor, FRotator::ZeroRotator,
			FLinearColor(0.42f, 0.38f, 0.33f), 0.32f, FLinearColor(0.3f, 0.27f, 0.24f), FLinearColor(0.3f, 0.27f, 0.24f));
		UEwigfelsSoundSubsystem::PlayAt(GetWorld(), TEXT("Aufkommen"), GetActorLocation());
		if (IsLocallyControlled())
		{
			AddCameraShake(1.1f, 0.25f);
		}
	}
}

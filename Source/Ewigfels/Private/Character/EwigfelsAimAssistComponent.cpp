// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Character/EwigfelsAimAssistComponent.h"
#include "AI/EwigfelsEnemy.h"
#include "Character/EwigfelsCharacterMovementComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Character/EwigfelsLockOnComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Settings/EwigfelsSettings.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

namespace
{
	/** Wie weit neben der Bildmitte ein Gegner noch als Ziel gilt (Zauber und Fadenkreuz gehen dorthin). */
	constexpr float TargetCone = 22.f;
	/** Innerhalb davon zieht und bremst die Kamera. */
	constexpr float GamepadCone = 13.f;
	constexpr float MouseCone = 11.f;
	/** Grad/s bei voller Stärke am Rand des Kegels. */
	constexpr float PullSpeed = 34.f;
	constexpr float FollowShare = 0.65f;
	constexpr float MaxFriction = 0.6f;
	constexpr float SearchInterval = 0.05f;
	/** Kampfkamera */
	constexpr float FocusGain = 3.2f;       // 1/s
	constexpr float FocusMaxSpeed = 210.f;  // Grad/s
	constexpr float FocusSmooth = 10.f;     // An- und Auslauf
	constexpr float FocusDeadZone = 3.f;    // Grad: kleine Schritte des Gegners lassen das Bild ruhig
	constexpr float FocusRest = 0.45f;      // s ohne eigenes Umsehen, dann führt die Kamera wieder
	constexpr float FocusLift = 4.f;        // Grad: Gegner steht etwas über der Bildmitte, die Figur darunter
	constexpr float SwitchLead = 6.f;       // Grad: so viel näher an der Mitte muss ein anderer Gegner beim Umsehen sein
	constexpr float SightMemory = 1.5f;     // s
}

UEwigfelsAimAssistComponent::UEwigfelsAimAssistComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
	SetIsReplicatedByDefault(false);
}

bool UEwigfelsAimAssistComponent::IsGamepad() const
{
	const AEwigfelsCharacter* Hero = Cast<AEwigfelsCharacter>(GetOwner());
	return Hero && Hero->IsUsingGamepad();
}

float UEwigfelsAimAssistComponent::GetConeDeg() const
{
	return GetStrength() > 0.f ? TargetCone : 7.f;
}

float UEwigfelsAimAssistComponent::GetPullConeDeg() const
{
	return IsGamepad() ? GamepadCone : MouseCone;
}

float UEwigfelsAimAssistComponent::GetStrength() const
{
	const UEwigfelsSettings* Settings = UEwigfelsSettings::Get();
	return FMath::Clamp(IsGamepad() ? Settings->AimAssistGamepad : Settings->AimAssistMouse, 0.f, 1.f);
}

float UEwigfelsAimAssistComponent::Friction(float Angle, float ConeDeg, float Strength)
{
	const float Near = 1.f - FMath::Clamp(Angle / FMath::Max(ConeDeg, 0.1f), 0.f, 1.f);
	return 1.f - MaxFriction * FMath::Clamp(Strength, 0.f, 1.f) * FMath::SmoothStep(0.f, 1.f, Near);
}

FVector2D UEwigfelsAimAssistComponent::Pull(const FVector2D& Offset, const FVector2D& TargetMotion, float ConeDeg, float Strength, float DeltaTime)
{
	const double Angle = Offset.Size();
	if (Strength <= 0.f || Angle > ConeDeg)
	{
		return FVector2D::ZeroVector;
	}
	// In der Mitte kein Ziehen (kein Zittern), am Rand sanft einsetzend, dazwischen am stärksten
	const float Edge = FMath::SmoothStep(0.f, 0.35f, 1.f - static_cast<float>(Angle) / ConeDeg);
	const float Middle = FMath::Clamp(static_cast<float>(Angle) / 1.5f, 0.f, 1.f);
	const double Step = FMath::Min<double>(PullSpeed * Strength * Edge * Middle * DeltaTime, Angle);
	return TargetMotion * (FollowShare * Strength * Edge) + Offset.GetSafeNormal() * Step;
}

float UEwigfelsAimAssistComponent::FilterLook(float Value)
{
	const UEwigfelsSettings* Settings = UEwigfelsSettings::Get();
	const float Speed = FMath::Clamp(IsGamepad() ? Settings->LookSpeedGamepad : Settings->LookSpeedMouse, 0.5f, 2.f);
	if (FMath::Abs(Value) > KINDA_SMALL_NUMBER && GetWorld())
	{
		LastLookTime = GetWorld()->GetTimeSeconds();
	}
	return Value * Speed * (Target.IsValid() ? Friction(AngleDeg, GetPullConeDeg(), GetStrength()) : 1.f);
}

FVector2D UEwigfelsAimAssistComponent::FocusSpeed(const FVector2D& Offset, float DeadZoneDeg)
{
	const double Angle = Offset.Size();
	return Angle <= DeadZoneDeg ? FVector2D::ZeroVector : (Offset * (FocusGain * (1.0 - DeadZoneDeg / Angle))).GetClampedToMaxSize(FocusMaxSpeed);
}

void UEwigfelsAimAssistComponent::FindTarget(const FVector& ViewLoc, const FRotator& ViewRot, float Now)
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const UEwigfelsLockOnComponent* LockOn = Cast<AEwigfelsCharacter>(GetOwner())->GetLockOn();
	auto Off = [&](const AActor* A) { return FMath::RadiansToDegrees(FMath::Acos(FVector::DotProduct(ViewRot.Vector(), (A->GetActorLocation() - ViewLoc).GetSafeNormal()))); };
	AActor* Found = LockOn->GetTarget();
	bool bFight = Found != nullptr;
	if (!Found && UEwigfelsSettings::Get()->CombatCamera > 0.f)
	{
		// Nächster zur Bildmitte, Entfernung zählt mit: so bleibt der Blick nach einem Sieg vorn, statt sich umzudrehen
		double Best = MAX_dbl;
		bool bKeep = false;
		for (AActor* A : LockOn->GatherCandidates())
		{
			const AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(A);
			if (!Enemy || !Enemy->IsFighting(Pawn))
			{
				continue;
			}
			bKeep |= A == Target.Get();
			const double Cost = Off(A) + FVector::Dist(A->GetActorLocation(), Pawn->GetActorLocation()) * 0.02;
			if (Cost < Best)
			{
				Best = Cost;
				Found = A;
			}
		}
		AActor* Old = bFighting ? Target.Get() : nullptr;
		const AEwigfelsEnemy* OldEnemy = Cast<AEwigfelsEnemy>(Old);
		if (bKeep)
		{
			LastSeenTime = Now;
		}
		if (OldEnemy && Found != Old && OldEnemy->IsFighting(Pawn) && Now - LastSeenTime < SightMemory)
		{
			// Wechseln nur, wenn der Spieler selbst zu einem anderen schaut
			const bool bLooking = Now - LastLookTime < 0.25f;
			Found = Found && bLooking && Off(Found) + SwitchLead < Off(Old) ? Found : Old;
		}
		bFight = Found != nullptr;
	}
	if (!Found && GetStrength() > 0.f)
	{
		Found = LockOn->FindSoftTarget(GetConeDeg());
	}
	if (Found != Target.Get())
	{
		Target = Found;
		LastDirection = FVector2D::ZeroVector;
		LastSeenTime = Now;
	}
	bFighting = bFight;
}

void UEwigfelsAimAssistComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AEwigfelsCharacter* Hero = Cast<AEwigfelsCharacter>(GetOwner());
	APlayerController* PC = Hero ? Cast<APlayerController>(Hero->GetController()) : nullptr;
	if (!PC || !PC->IsLocalController() || Hero->IsGameplayInputBlocked() || DeltaTime <= 0.f)
	{
		Target.Reset();
		bFighting = false;
		FocusVelocity = FVector2D::ZeroVector;
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	FVector ViewLoc;
	FRotator ViewRot;
	PC->GetPlayerViewPoint(ViewLoc, ViewRot);
	const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Target.Get());
	if (Now >= NextSearch || !Combat || Combat->IsDead())
	{
		NextSearch = Now + SearchInterval;
		FindTarget(ViewLoc, ViewRot, Now);
		Combat = UEwigfelsCombatComponent::Find(Target.Get());
	}
	AActor* Current = Target.Get();
	if (!Current || !Combat || Combat->IsDead())
	{
		Target.Reset();
		bFighting = false;
		FocusVelocity = FVector2D::ZeroVector;
		return;
	}
	const AEwigfelsEnemy* Foe = Cast<AEwigfelsEnemy>(Current);
	const FRotator To = ((Foe ? Foe->GetChest() : Current->GetActorLocation()) - ViewLoc).Rotation();
	const FVector2D Direction(To.Yaw, To.Pitch);
	FVector2D Offset(FRotator::NormalizeAxis(To.Yaw - ViewRot.Yaw), FRotator::NormalizeAxis(To.Pitch - ViewRot.Pitch));
	AngleDeg = Offset.Size();

	FVector2D Motion = FVector2D::ZeroVector;
	if (!LastDirection.IsZero())
	{
		Motion = FVector2D(FRotator::NormalizeAxis(Direction.X - LastDirection.X), FRotator::NormalizeAxis(Direction.Y - LastDirection.Y));
		Motion = Motion.ClampAxes(-90.0 * DeltaTime, 90.0 * DeltaTime); // Sprünge (Teleport) nicht mitmachen
	}
	LastDirection = Direction;

	const bool bLocked = Hero->GetLockOn()->GetTarget() != nullptr;
	const UEwigfelsCharacterMovementComponent* Move = Hero->GetEwigfelsMovement();
	const bool bFleeing = Move && Move->IsSprinting() && FVector::DotProduct(Hero->GetVelocity().GetSafeNormal2D(), (Current->GetActorLocation() - Hero->GetActorLocation()).GetSafeNormal2D()) < -0.2;
	const bool bGuided = bFighting && (bLocked || (Now - LastLookTime > FocusRest && !bFleeing));
	FVector2D Wish = FVector2D::ZeroVector;
	if (bGuided)
	{
		// Dicht vor uns nicht auf den Boden schauen: das Bild bleibt flach, der Gegner steht dann unter der Mitte
		Offset.Y = FMath::Clamp(To.Pitch - FocusLift, -17.0, 14.0) - ViewRot.Pitch;
		const float Strength = bLocked ? 1.5f : UEwigfelsSettings::Get()->CombatCamera;
		// Dazu ein Teil der Bewegung des Gegners im Bild, sonst hängt der Blick beim Umkreisen hinterher
		Wish = FocusSpeed(Offset, FocusDeadZone) * Strength + Motion / DeltaTime * (FollowShare * FMath::Clamp(1.0 - AngleDeg / 45.0, 0.0, 1.0));
	}
	FocusVelocity = FMath::Vector2DInterpTo(FocusVelocity, Wish, DeltaTime, FocusSmooth);

	// Eigenes Umsehen, oder mit dem Controller laufen: nur leicht helfen
	const bool bHelp = !bGuided && (Now - LastLookTime < 0.25f || (IsGamepad() && Hero->GetVelocity().SizeSquared2D() > FMath::Square(80.0)));
	const FVector2D Turn = FocusVelocity * DeltaTime + (bHelp ? Pull(Offset, Motion, GetPullConeDeg(), GetStrength(), DeltaTime) : FVector2D::ZeroVector);
	if (!Turn.IsNearlyZero(1e-4))
	{
		FRotator Control = PC->GetControlRotation();
		Control.Yaw += Turn.X;
		Control.Pitch = FMath::ClampAngle(Control.Pitch + Turn.Y, -80.0, 80.0);
		PC->SetControlRotation(Control);
	}
}

// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Character/EwigfelsAimAssistComponent.h"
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

void UEwigfelsAimAssistComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AEwigfelsCharacter* Hero = Cast<AEwigfelsCharacter>(GetOwner());
	APlayerController* PC = Hero ? Cast<APlayerController>(Hero->GetController()) : nullptr;
	if (!PC || !PC->IsLocalController() || Hero->GetLockOn()->GetTarget() || Hero->IsGameplayInputBlocked() || GetStrength() <= 0.f)
	{
		Target.Reset();
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextSearch)
	{
		NextSearch = Now + SearchInterval;
		AActor* Found = Hero->GetLockOn()->FindSoftTarget(GetConeDeg());
		if (Found != Target.Get())
		{
			Target = Found;
			LastDirection = FVector2D::ZeroVector;
		}
	}
	AActor* Current = Target.Get();
	const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Current);
	if (!Current || !Combat || Combat->IsDead())
	{
		Target.Reset();
		return;
	}
	FVector ViewLoc;
	FRotator ViewRot;
	PC->GetPlayerViewPoint(ViewLoc, ViewRot);
	const FRotator To = (Current->GetActorLocation() + FVector(0.0, 0.0, 25.0) - ViewLoc).Rotation();
	const FVector2D Direction(To.Yaw, To.Pitch);
	const FVector2D Offset(FRotator::NormalizeAxis(To.Yaw - ViewRot.Yaw), FRotator::NormalizeAxis(To.Pitch - ViewRot.Pitch));
	AngleDeg = Offset.Size();

	FVector2D Motion = FVector2D::ZeroVector;
	if (!LastDirection.IsZero())
	{
		Motion = FVector2D(FRotator::NormalizeAxis(Direction.X - LastDirection.X), FRotator::NormalizeAxis(Direction.Y - LastDirection.Y));
		Motion = Motion.ClampAxes(-90.0 * DeltaTime, 90.0 * DeltaTime); // Sprünge (Teleport) nicht mitmachen
	}
	LastDirection = Direction;

	// Nur helfen, wenn der Spieler gerade etwas tut: umsehen, oder mit dem Controller laufen
	const bool bLooking = Now - LastLookTime < 0.25f;
	const bool bMoving = IsGamepad() && Hero->GetVelocity().SizeSquared2D() > FMath::Square(80.0);
	if (bLooking || bMoving)
	{
		const FVector2D Turn = Pull(Offset, Motion, GetPullConeDeg(), GetStrength(), DeltaTime);
		FRotator Control = PC->GetControlRotation();
		Control.Yaw += Turn.X;
		Control.Pitch = FMath::ClampAngle(Control.Pitch + Turn.Y, -80.0, 80.0);
		PC->SetControlRotation(Control);
	}
}

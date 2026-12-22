// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Character/EwigfelsDodgeRollComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Animation/AnimMontage.h"
#include "GameFramework/Character.h"

UEwigfelsDodgeRollComponent::UEwigfelsDodgeRollComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PostPhysics; // nach der Bewegung, damit die Drehung zur Kapsel passt
	SetIsReplicatedByDefault(false);
}

void UEwigfelsDodgeRollComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	for (const FSoftObjectPath& Path : {MontageForward, MontageBackward, MontageLeft, MontageRight})
	{
		PreloadedMontages.Add(EwigfelsSpellVisuals::LoadIfExists(Path));
	}
}

void UEwigfelsDodgeRollComponent::PlayRoll(const FVector& Direction, float InDuration, USceneComponent* Body, bool bRoll)
{
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (!Character || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	StopRoll();
	WorldDirection = Direction.GetSafeNormal2D();
	if (WorldDirection.IsNearlyZero())
	{
		WorldDirection = -Character->GetActorForwardVector();
	}
	Duration = FMath::Max(0.1f, InDuration);

	bSpin = bRoll;
	UAnimMontage* Montage = nullptr;
	if (bRoll)
	{
		// Rolle: immer die Vorwärtsrolle, Figur dreht sich dafür in die Ausweichrichtung
		Montage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(MontageForward));
		if (Montage && (Character->HasAuthority() || Character->IsLocallyControlled()))
		{
			Character->SetActorRotation(WorldDirection.Rotation());
		}
	}
	else
	{
		// Ausweichschritt: Blickrichtung bleibt, Montage passend zur Seite
		const FVector Local = Character->GetActorRotation().UnrotateVector(WorldDirection);
		const FSoftObjectPath& Path = FMath::Abs(Local.X) >= FMath::Abs(Local.Y)
			? MontageBackward
			: (Local.Y >= 0.f ? MontageRight : MontageLeft);
		Montage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(Path));
	}
	if (Montage)
	{
		// Montage auf die Rollzeit strecken; der Schritt darf danach kurz ausfedern (Bewegung ist dann schon vorbei)
		const float PlayTime = bRoll ? Duration * 1.1f : Duration * 1.4f;
		Character->PlayAnimMontage(Montage, Montage->GetPlayLength() / PlayTime);
		return;
	}

	// Selbst-Rolle
	RollBody = Body;
	if (!RollBody)
	{
		return;
	}
	BaseBodyRelative = RollBody->GetRelativeTransform();
	Elapsed = 0.f;
	SetComponentTickEnabled(true);
}

void UEwigfelsDodgeRollComponent::StopRoll()
{
	if (Elapsed >= 0.f)
	{
		RestoreBody();
	}
	Elapsed = -1.f;
	SetComponentTickEnabled(false);
}

void UEwigfelsDodgeRollComponent::RestoreBody()
{
	if (RollBody)
	{
		RollBody->SetRelativeTransform(BaseBodyRelative);
	}
	RollBody = nullptr;
}

void UEwigfelsDodgeRollComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AActor* Owner = GetOwner();
	if (Elapsed < 0.f || !RollBody || !Owner)
	{
		StopRoll();
		return;
	}
	Elapsed += DeltaTime;
	const float T = FMath::Clamp(Elapsed / Duration, 0.f, 1.f);
	if (T >= 1.f)
	{
		StopRoll();
		return;
	}

	// Eine volle Drehung um die Achse quer zur Rollrichtung (Kopf voran), Drehpunkt = Kapselmitte (Hüfte).
	// Die Figur dreht sich während der Rolle evtl. mit, darum Richtung jedes Bild neu in Figur-Koordinaten.
	const FVector Dir = Owner->GetActorRotation().UnrotateVector(WorldDirection).GetSafeNormal2D();
	const FVector Axis = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal();
	const float Arc = FMath::Sin(PI * T);
	// Rolle: eine volle Drehung; Ausweichschritt: nur kurz in die Richtung lehnen
	const float Angle = bSpin ? TWO_PI * FMath::InterpEaseInOut(0.f, 1.f, T, 1.6f) : FMath::DegreesToRadians(14.f) * Arc;
	const float Scale = bSpin ? 1.f - Tuck * Arc : 1.f;
	const FVector Drop(0.f, 0.f, -Sink * Arc);

	const FTransform Spin(FQuat(Axis, Angle), Drop, FVector(Scale));
	RollBody->SetRelativeTransform(BaseBodyRelative * Spin);
}

// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMagicProp.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

namespace
{
	/** Pirouette eines Schilds: alle so viele Zeiteinheiten, so lange. */
	constexpr float SpinEvery = 17.f;
	constexpr float SpinTime = 1.8f;
}

AEwigfelsMagicProp::AEwigfelsMagicProp()
{
	PrimaryActorTick.bCanEverTick = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
}

void AEwigfelsMagicProp::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() == NM_DedicatedServer)
	{
		SetActorTickEnabled(false);
		return;
	}
	const FVector Spot = GetActorLocation();
	Phase = FMath::Frac(FMath::Abs(Spot.X * 0.0137 + Spot.Y * 0.0291 + Spot.Z * 0.0173)) * 60.f;
}

void AEwigfelsMagicProp::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// Kreisende Dinge können sich selbst ins Bild bewegen, alle anderen stehen still, solange sie niemand sieht
	if (Motion == EEwigfelsMagicMotion::Kreisen || Mesh->WasRecentlyRendered(0.3f))
	{
		Mesh->SetRelativeTransform(Pose(Motion, Amount, Speed, Radius, GetWorld()->GetTimeSeconds() + Phase));
	}
}

void AEwigfelsMagicProp::Setup(UStaticMesh* InMesh, EEwigfelsMagicMotion InMotion, float InAmount, float InSpeed, float InRadius)
{
	Modify();
	Mesh->Modify();
	Mesh->SetStaticMesh(InMesh);
	Motion = InMotion;
	Amount = InAmount;
	Speed = InSpeed;
	Radius = InRadius;
	// Schwebendes wirft keinen Schatten: spart das ständige Neuzeichnen der Schattenkarten
	Mesh->SetCastShadow(Motion != EEwigfelsMagicMotion::Schweben && Motion != EEwigfelsMagicMotion::Kreisen);
}

FTransform AEwigfelsMagicProp::Pose(EEwigfelsMagicMotion InMotion, float InAmount, float InSpeed, float InRadius, float InTime)
{
	const float T = InTime * InSpeed;
	switch (InMotion)
	{
	case EEwigfelsMagicMotion::Schweben:
		return FTransform(FRotator(3.f * FMath::Sin(T * 0.9f), 12.f * FMath::Sin(T * 0.37f), 3.f * FMath::Cos(T * 0.7f)),
			FVector(InRadius * FMath::Sin(T * 0.43f), InRadius * FMath::Cos(T * 0.61f), InAmount * FMath::Sin(T * 1.3f)));

	case EEwigfelsMagicMotion::Tanzen:
	{
		const float Spin = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(FMath::Fmod(T, SpinEvery) / SpinTime, 0.f, 1.f)) * 360.f;
		const float Swing = InAmount * (0.6f + 0.4f * FMath::Sin(T * 0.37f)) * FMath::Sin(T * 2.4f);
		return FTransform(FRotator(Swing, Spin + 7.f * FMath::Sin(T * 1.7f), 0.f), FVector::ZeroVector);
	}

	case EEwigfelsMagicMotion::Ruehren:
		return FTransform(FRotator(0.f, FMath::Fmod(T * 95.f, 360.f), 0.f), FVector(0.f, 0.f, InAmount * FMath::Sin(T * 2.1f)));

	case EEwigfelsMagicMotion::Fegen:
		return FTransform(FRotator(InAmount * FMath::Sin(T * 3.4f), 20.f * FMath::Sin(T * 0.45f), 0.f),
			FVector(InRadius * FMath::Sin(T * 0.5f), 0.f, 3.f * FMath::Abs(FMath::Cos(T * 3.4f))));

	case EEwigfelsMagicMotion::Kreisen:
		return FTransform(FRotator(-14.f, FMath::Fmod(FMath::RadiansToDegrees(T), 360.f), 6.f * FMath::Sin(T * 9.f)),
			FVector(InRadius * FMath::Cos(T), InRadius * FMath::Sin(T), InAmount * FMath::Sin(T * 2.3f)));

	case EEwigfelsMagicMotion::Drehen:
		return FTransform(FQuat(FVector::RightVector, FMath::Fmod(T * 2.6f, UE_TWO_PI)));
	}
	return FTransform::Identity;
}

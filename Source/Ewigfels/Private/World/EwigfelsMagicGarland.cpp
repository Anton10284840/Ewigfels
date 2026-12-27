// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMagicGarland.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

namespace
{
	/** Punkt der Bahn bei U (0..1) in cm. */
	FVector PathPoint(const FVector& End, float Radius, float U, float Time)
	{
		const float Wave = FMath::Sin(UE_TWO_PI * 1.4f * U - Time * 0.9f);
		if (Radius > 0.f)
		{
			const float Angle = UE_TWO_PI * U + Time * 0.12f;
			const float R = Radius + 35.f * FMath::Sin(UE_TWO_PI * 3.f * U - Time * 0.9f);
			return FVector(R * FMath::Cos(Angle), -R * FMath::Sin(Angle), 40.f * FMath::Sin(UE_TWO_PI * 2.f * U + Time * 0.7f));
		}
		// Y zeigt nach Süden: Seitenvektor passend zum Plan (dort zeigt n nach Norden)
		const FVector Side = FVector(End.Y, -End.X, 0.f).GetSafeNormal();
		const float Sway = 55.f * Wave * FMath::Min3(1.f, 4.f * U, 4.f * (1.f - U));
		return End * U + Side * Sway + FVector(0.f, 0.f, 38.f * FMath::Sin(UE_TWO_PI * 1.9f * U - Time * 1.3f));
	}
}

AEwigfelsMagicGarland::AEwigfelsMagicGarland()
{
	PrimaryActorTick.bCanEverTick = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	for (int32 i = 0; i < MaxParts; ++i)
	{
		UInstancedStaticMeshComponent* Strand = CreateDefaultSubobject<UInstancedStaticMeshComponent>(*FString::Printf(TEXT("Strand%d"), i));
		Strand->SetupAttachment(RootComponent);
		Strand->SetMobility(EComponentMobility::Movable);
		Strand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Strand->SetCanEverAffectNavigation(false);
		Strand->SetCastShadow(false);   // spart das ständige Neuzeichnen der Schattenkarten
		Strands.Add(Strand);
	}
}

void AEwigfelsMagicGarland::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() == NM_DedicatedServer || Count == 0)
	{
		SetActorTickEnabled(false);
	}
}

void AEwigfelsMagicGarland::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (WasRecentlyRendered(0.3f))
	{
		Arrange(GetWorld()->GetTimeSeconds() + Phase);
	}
}

void AEwigfelsMagicGarland::Setup(const TArray<UStaticMesh*>& Parts, FVector InEnd, float InRadius, int32 InCount, float InPhase)
{
	Modify();
	End = InEnd;
	Radius = InRadius;
	Count = FMath::Max(InCount, 0);
	Phase = InPhase;
	PartCount = FMath::Min(Parts.Num(), MaxParts);
	for (int32 i = 0; i < Strands.Num(); ++i)
	{
		Strands[i]->Modify();
		Strands[i]->ClearInstances();
		Strands[i]->SetStaticMesh(i < PartCount ? Parts[i] : nullptr);
	}
	if (PartCount == 0)
	{
		Count = 0;
		return;
	}
	for (int32 i = 0; i < Count; ++i)
	{
		Strands[i % PartCount]->AddInstance(Place(End, Radius, Count, i, Phase));
	}
}

void AEwigfelsMagicGarland::Arrange(float Time)
{
	TArray<FTransform> Spots;
	for (int32 Part = 0; Part < PartCount; ++Part)
	{
		Spots.Reset();
		for (int32 i = Part; i < Count; i += PartCount)
		{
			Spots.Add(Place(End, Radius, Count, i, Time));
		}
		if (Spots.Num() > 0)
		{
			Strands[Part]->BatchUpdateInstancesTransforms(0, Spots, false, true, true);
		}
	}
}

FTransform AEwigfelsMagicGarland::Place(const FVector& InEnd, float InRadius, int32 InCount, int32 InIndex, float InTime)
{
	const float U = (InIndex + 0.5f) / FMath::Max(InCount, 1);
	const FVector Spot = PathPoint(InEnd, InRadius, U, InTime);
	const FVector Along = PathPoint(InEnd, InRadius, U + 0.004f, InTime) - Spot;
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Along.Y, Along.X));
	const float Flutter = 24.f * FMath::Sin(InTime * 3.1f - InIndex * 0.9f);
	return FTransform(FRotator(0.f, Yaw, Flutter), Spot);
}

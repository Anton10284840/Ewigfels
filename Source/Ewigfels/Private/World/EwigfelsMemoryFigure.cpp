// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMemoryFigure.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

AEwigfelsMemoryFigure::AEwigfelsMemoryFigure()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	for (UStaticMeshComponent* Part : { Body.Get(), Head.Get() })
	{
		Part->SetupAttachment(RootComponent);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCastShadow(false);
	}
	// Umhang und Kopf: nur eine Ahnung von einem Menschen
	Body->SetRelativeLocation(FVector(0.0, 0.0, 75.0));
	Body->SetRelativeScale3D(FVector(0.6, 0.6, 1.5));
	Head->SetRelativeLocation(FVector(0.0, 0.0, 160.0));
	Head->SetRelativeScale3D(FVector(0.24, 0.24, 0.28));
}

void AEwigfelsMemoryFigure::Play(const FVector& InFrom, const FVector& InTo, float Height, float InSeconds)
{
	From = InFrom;
	To = InTo;
	Seconds = FMath::Max(1.f, InSeconds);
	SetActorLocation(From);
	SetActorScale3D(FVector(Height));
	if (UStaticMesh* Shade = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(TEXT("/Game/Environment/Kreaturen/SM_Kreatur_Echogestalt.SM_Kreatur_Echogestalt")))))
	{
		Body->SetStaticMesh(Shade);
		Body->SetRelativeTransform(FTransform(FRotator(0.0, (To - From).Rotation().Yaw - 90.0, 0.0)));
		Head->SetVisibility(false);
	}
	else
	{
		Body->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("cone")));
		Head->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("sphere")));
	}
	for (UStaticMeshComponent* Part : { Body.Get(), Head.Get() })
	{
		if (UMaterialInstanceDynamic* Mat = EwigfelsSpellVisuals::ApplyGlow(Part, FLinearColor(0.55f, 1.f, 0.72f), 1.8f))
		{
			Glows.Add(Mat);
		}
	}
	SetLifeSpan(Seconds);
	Tick(0.f);
}

void AEwigfelsMemoryFigure::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	const float Walk = FMath::SmoothStep(0.f, 1.f, Age / Seconds);
	SetActorLocation(FMath::Lerp(From, To, Walk) + FVector(0.0, 0.0, FMath::Sin(Age * 3.f) * 3.f));
	const float Fade = FMath::Clamp(FMath::Min(Age, Seconds - Age), 0.f, 1.f);
	for (UMaterialInstanceDynamic* Mat : Glows)
	{
		Mat->SetScalarParameterValue(TEXT("Opacity"), Fade * (0.35f + 0.06f * FMath::Sin(Age * 7.f)));
	}
}

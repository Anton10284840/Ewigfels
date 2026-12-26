// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Character/EwigfelsHandShieldComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "World/EwigfelsSound.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"

const FLinearColor UEwigfelsHandShieldComponent::ProtectColor(0.22f, 0.58f, 1.f);

namespace
{
	const float OpenTime = 0.12f;
	const float CloseTime = 0.1f;
	const float LightLumens = 2500.f;

	float EaseOutBack(float T)
	{
		const float C1 = 1.70158f, C3 = C1 + 1.f;
		return 1.f + C3 * FMath::Pow(T - 1.f, 3.f) + C1 * FMath::Square(T - 1.f);
	}
}

UEwigfelsHandShieldComponent::UEwigfelsHandShieldComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetIsReplicatedByDefault(false);
}

UStaticMeshComponent* UEwigfelsHandShieldComponent::MakePart(FName Shape, USceneComponent* Parent, float Glow, float Opacity)
{
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner());
	Part->SetStaticMesh(EwigfelsSpellVisuals::GetShape(Shape));
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetGenerateOverlapEvents(false);
	Part->SetCanEverAffectNavigation(false);
	Part->SetCastShadow(false);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetupAttachment(Parent);
	Part->RegisterComponent();
	if (UMaterialInstanceDynamic* Mat = EwigfelsSpellVisuals::ApplyGlow(Part, ShieldColor, Glow))
	{
		Mats.Add(Mat);
		BaseGlow.Add(Glow);
		BaseOpacity.Add(Opacity);
	}
	return Part;
}

void UEwigfelsHandShieldComponent::LayoutHexagon(const TArray<TObjectPtr<UStaticMeshComponent>>& Edges, float HexRadius, float Thickness)
{
	// Ebene des Schilds = lokale Y/Z, Blickrichtung = X. Kante k: Mitte bei Winkel k*60°+30°, Länge = Radius.
	const float MidDist = HexRadius * FMath::Cos(PI / 6.f);
	for (int32 K = 0; K < Edges.Num(); ++K)
	{
		const float A = FMath::DegreesToRadians(K * 60.f + 30.f);
		Edges[K]->SetRelativeLocation(FVector(0.f, FMath::Cos(A) * MidDist, FMath::Sin(A) * MidDist));
		// Würfel-Längsachse Y auf die Tangente drehen (Drehung um X: Y wandert Richtung Z)
		Edges[K]->SetRelativeRotation(FQuat(FVector::ForwardVector, A + HALF_PI));
		Edges[K]->SetRelativeScale3D(FVector(Thickness, HexRadius * 1.04f, Thickness) / 100.f);
	}
}

void UEwigfelsHandShieldComponent::Build()
{
	if (bBuilt || !GetOwner())
	{
		return;
	}
	bBuilt = true;

	Face = NewObject<USceneComponent>(GetOwner());
	Face->SetupAttachment(this);
	Face->RegisterComponent();

	// Scheibe: Zylinder-Achse (Z) nach vorn (X) kippen
	Disc = MakePart(TEXT("cylinder"), Face, 2.5f, 0.35f);
	Disc->SetRelativeRotation(FQuat(FVector::RightVector, HALF_PI));
	Disc->SetRelativeScale3D(FVector(Radius * 1.8f / 100.f, Radius * 1.8f / 100.f, 0.012f));

	for (int32 K = 0; K < 6; ++K)
	{
		Rim.Add(MakePart(TEXT("cube"), Face, 14.f, 1.f));
	}
	LayoutHexagon(Rim, Radius, 3.f);

	InnerRing = NewObject<USceneComponent>(GetOwner());
	InnerRing->SetupAttachment(Face);
	InnerRing->RegisterComponent();
	for (int32 K = 0; K < 6; ++K)
	{
		Runes.Add(MakePart(TEXT("cube"), InnerRing, 8.f, 0.7f));
	}
	LayoutHexagon(Runes, Radius * 0.52f, 1.6f);

	// Lichtfaden von der Hand zum Schild (Lage jedes Bild neu)
	Tether = MakePart(TEXT("cube"), this, 10.f, 0.8f);
	Tether->SetUsingAbsoluteLocation(true);
	Tether->SetUsingAbsoluteRotation(true);
	Tether->SetUsingAbsoluteScale(true);

	Light = NewObject<UPointLightComponent>(GetOwner());
	Light->SetupAttachment(Face);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(450.f);
	Light->SetCastShadows(false);
	Light->SetRelativeLocation(FVector(25.f, 0.f, 0.f));
	Light->RegisterComponent();

	SetRelativeLocation(FVector(Forward, -8.f, Height));
	SetVisibility(false, true);
}

void UEwigfelsHandShieldComponent::SetShieldUp(bool bUp, const FLinearColor& Color)
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	Build();
	ShieldColor = Color;
	if (bUp != bWantUp)
	{
		UEwigfelsSoundSubsystem::PlayAt(GetWorld(), bUp ? TEXT("SchildAuf") : TEXT("SchildZu"), GetComponentLocation());
	}
	bWantUp = bUp;
	if (bUp)
	{
		SetVisibility(true, true);
		PulseAmount = FMath::Max(PulseAmount, 0.35f); // kurzes Aufleuchten beim Aufspannen
	}
	SetComponentTickEnabled(true);
}

void UEwigfelsHandShieldComponent::Pulse(float Strength)
{
	if (bBuilt && IsShown())
	{
		PulseAmount = FMath::Max(PulseAmount, Strength);
		SetComponentTickEnabled(true);
	}
}

FVector UEwigfelsHandShieldComponent::GetHandLocation() const
{
	if (const ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		const USkeletalMeshComponent* Mesh = Character->GetMesh();
		static const FName HandL(TEXT("hand_l"));
		if (Mesh && Mesh->GetSkeletalMeshAsset() && Mesh->DoesSocketExist(HandL))
		{
			return Mesh->GetSocketLocation(HandL);
		}
	}
	// Platzhalter: linke Hand ungefähr vor der Brust
	return GetOwner()->GetActorTransform().TransformPosition(FVector(30.f, -28.f, 15.f));
}

void UEwigfelsHandShieldComponent::ApplyVisuals(float GlowBoost)
{
	for (int32 I = 0; I < Mats.Num(); ++I)
	{
		Mats[I]->SetVectorParameterValue(TEXT("Color"), ShieldColor);
		Mats[I]->SetScalarParameterValue(TEXT("Glow"), BaseGlow[I] * GlowBoost);
		Mats[I]->SetScalarParameterValue(TEXT("Opacity"), BaseOpacity[I] * FMath::Clamp(Open, 0.f, 1.f));
	}
	Light->SetLightColor(ShieldColor);
	Light->SetIntensity(LightLumens * Open * GlowBoost);
}

void UEwigfelsHandShieldComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bBuilt)
	{
		SetComponentTickEnabled(false);
		return;
	}
	Clock += DeltaTime;
	Open = bWantUp ? FMath::Min(1.f, Open + DeltaTime / OpenTime) : FMath::Max(0.f, Open - DeltaTime / CloseTime);
	PulseAmount = FMath::Max(0.f, PulseAmount - DeltaTime * 3.5f);

	// Aufklappen mit Überschwinger, Zuklappen: leicht aufweiten und verblassen
	const float Scale = bWantUp ? FMath::Max(0.05f, EaseOutBack(Open)) : 1.f + (1.f - Open) * 0.2f;
	const float Breath = 1.f + 0.02f * FMath::Sin(Clock * 6.f) + 0.08f * PulseAmount;
	Face->SetRelativeScale3D(FVector(1.f, Scale * Breath, Scale * Breath));
	InnerRing->SetRelativeRotation(FQuat(FVector::ForwardVector, -Clock * 1.4f));
	ApplyVisuals(1.f + 2.5f * PulseAmount);

	// Lichtfaden Hand → Schildmitte
	const FVector From = GetHandLocation();
	const FVector To = Face->GetComponentLocation();
	const FVector Span = To - From;
	const float Len = Span.Size();
	Tether->SetVisibility(Len > 5.f && Open > 0.f);
	if (Len > 5.f)
	{
		const float Width = 1.2f * Open * (1.f + PulseAmount);
		Tether->SetWorldLocationAndRotation(From + Span * 0.5f, FRotationMatrix::MakeFromX(Span).Rotator());
		Tether->SetWorldScale3D(FVector(Len / 100.f, Width / 100.f, Width / 100.f));
	}

	if (!bWantUp && Open <= 0.f)
	{
		SetVisibility(false, true);
		SetComponentTickEnabled(false);
	}
}

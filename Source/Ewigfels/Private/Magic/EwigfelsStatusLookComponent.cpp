// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsStatusLookComponent.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraComponent.h"

UEwigfelsStatusLookComponent::UEwigfelsStatusLookComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetIsReplicatedByDefault(false);
}

void UEwigfelsStatusLookComponent::BeginPlay()
{
	Super::BeginPlay();
	if (UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(GetOwner()))
	{
		Combat->OnStatusesChanged.AddDynamic(this, &UEwigfelsStatusLookComponent::Refresh);
	}
	Refresh();
}

void UEwigfelsStatusLookComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (FLook& L : Looks)
	{
		DestroyLook(L);
	}
	Looks.Reset();
	Super::EndPlay(EndPlayReason);
}

void UEwigfelsStatusLookComponent::GetBodySize(float& OutRadius, float& OutHalfHeight) const
{
	OutRadius = 40.f;
	OutHalfHeight = 90.f;
	if (const ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		if (const UCapsuleComponent* Capsule = Character->GetCapsuleComponent())
		{
			OutRadius = Capsule->GetScaledCapsuleRadius();
			OutHalfHeight = Capsule->GetScaledCapsuleHalfHeight();
		}
	}
}

void UEwigfelsStatusLookComponent::Refresh()
{
	const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(GetOwner());
	const UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	const UEwigfelsSpellSubsystem* Spells = GI ? GI->GetSubsystem<UEwigfelsSpellSubsystem>() : nullptr;
	if (!Combat || !Spells)
	{
		return;
	}

	// Gewünschte Looks aus den aktiven Status (ein Look pro Art, Farbe vom ersten Status)
	TMap<FName, FLinearColor> Wanted;
	if (!Combat->IsDead())
	{
		for (const FEwigfelsActiveStatus& S : Combat->GetActiveStatuses())
		{
			const FEwigfelsStatusDef* Def = Spells->FindStatus(S.Id);
			if (Def && !Def->Look.IsNone() && !Wanted.Contains(Def->Look))
			{
				Wanted.Add(Def->Look, Def->Color);
			}
		}
	}
	for (int32 i = Looks.Num() - 1; i >= 0; --i)
	{
		if (!Wanted.Contains(Looks[i].Look))
		{
			DestroyLook(Looks[i]);
			Looks.RemoveAt(i);
		}
	}
	SetBodyHidden(Wanted.Contains(TEXT("critter")));
	for (const TPair<FName, FLinearColor>& W : Wanted)
	{
		if (!Looks.ContainsByPredicate([&W](const FLook& L) { return L.Look == W.Key; }))
		{
			FLook& L = Looks.AddDefaulted_GetRef();
			L.Look = W.Key;
			BuildLook(L, W.Value);
		}
	}
	SetAnimsPaused(Wanted.Contains(TEXT("ice")));
	SetComponentTickEnabled(Looks.Num() > 0);
}

void UEwigfelsStatusLookComponent::BuildLook(FLook& Look, const FLinearColor& Color)
{
	AActor* Owner = GetOwner();
	USceneComponent* Root = Owner ? Owner->GetRootComponent() : nullptr;
	if (!Root)
	{
		return;
	}
	float Radius = 40.f;
	float Half = 90.f;
	GetBodySize(Radius, Half);

	UStaticMesh* Model = nullptr; // gesetzt: Modell statt Grundform
	auto LoadModel = [&Model](const TCHAR* Path) { return (Model = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(Path)))) != nullptr; };
	auto Add = [&](FName Shape, const FVector& Offset, const FVector& Scale, const FRotator& Rot, float Glow, float Opacity, float Phase,
		int32 Kind = 0) // 0 = Leuchten, 1 = Eis (Lichtbrechung), 2 = Hitzeflimmern, 3 = eigenes Material des Modells
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetStaticMesh(Model ? Model : EwigfelsSpellVisuals::GetShape(Shape));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetupAttachment(Root);
		C->RegisterComponent();
		C->SetRelativeLocationAndRotation(Offset, Rot);
		C->SetRelativeScale3D(Scale);
		UMaterialInstanceDynamic* M = Kind == 1 ? EwigfelsSpellVisuals::ApplyIce(C, Color)
			: Kind == 2 ? EwigfelsSpellVisuals::ApplyHeat(C, 0.08f)
			: Kind == 3 ? C->CreateDynamicMaterialInstance(0)
			: EwigfelsSpellVisuals::ApplyGlow(C, Color, Glow);
		if (Kind == 2 && !M)
		{
			C->DestroyComponent(); // kein Hitze-Material da: lieber gar nichts als ein grauer Kegel
			return;
		}
		if (M && Kind == 0)
		{
			M->SetScalarParameterValue(TEXT("Opacity"), Opacity);
		}
		Keep.Add(C);
		if (M)
		{
			Keep.Add(M);
		}
		if (M && Kind == 3)
		{
			C->SetCastShadow(true);
			M->SetVectorParameterValue(TEXT("Haut"), FLinearColor(0.17f, 0.09f, 0.045f));
			M->SetVectorParameterValue(TEXT("Akzent"), FLinearColor(0.62f, 0.5f, 0.38f));
			M->SetVectorParameterValue(TEXT("Augen"), FLinearColor(0.02f, 0.01f, 0.005f));
		}
		FLookPiece& P = Look.Pieces.AddDefaulted_GetRef();
		P.Comp = C;
		P.Mat = M;
		P.Offset = Offset;
		P.BaseScale = Scale;
		P.Phase = Phase;
	};

	const float D = Radius * 2.6f / 100.f; // BasicShapes = 100 cm
	// Partikel am Körper (EwigfelsSpellFxNeu.cpp, Status<>): Ursprung an den Füßen, gebaut für 180 cm Höhe
	const FString Fx = FString::Printf(TEXT("/Game/VFX/Neu/NS_Status_%s.NS_Status_%s"), *Look.Look.ToString(), *Look.Look.ToString());
	Look.Fire = EwigfelsSpellVisuals::SpawnNiagaraAttached(Root, FSoftObjectPath(Fx), Color, Half / 90.f, Color, Color);
	if (Look.Fire)
	{
		Look.Fire->SetRelativeLocation(FVector(0.f, 0.f, -Half));
		Keep.Add(Look.Fire);
	}
	if (Look.Look == TEXT("ice"))
	{
		// Kristalle wachsen vom Boden um den Körper (Modell: Radius 50, Höhe 200)
		if (LoadModel(TEXT("/Game/Environment/Kreaturen/SM_Kreatur_Eis.SM_Kreatur_Eis")))
		{
			Add(NAME_None, FVector(0.f, 0.f, -Half), FVector(D, D, Half / 100.f), FRotator::ZeroRotator, 1.6f, 0.38f, 0.f, 1);
		}
		else
		{
			Add(TEXT("cube"), FVector::ZeroVector, FVector(D, D, Half * 2.2f / 100.f), FRotator(0.f, 20.f, 0.f), 1.6f, 0.38f, 0.f, 1);
		}
	}
	else if (Look.Look == TEXT("notes") && !Look.Fire)
	{
		// drei leuchtende Noten kreisen über dem Kopf; klein und matt, sie schweben beim Begleiter dicht vor der Kamera
		for (int32 i = 0; i < 3; ++i)
		{
			Add(TEXT("sphere"), FVector(0.f, 0.f, Half + 22.f), FVector(0.05f), FRotator::ZeroRotator, 0.5f, 1.f, i * 2.f * PI / 3.f);
		}
	}
	else if (Look.Look == TEXT("flames"))
	{
		// Hitzeflimmern um den ganzen Körper
		Add(TEXT("cylinder"), FVector(0.f, 0.f, Half * 0.2f), FVector(D * 1.1f, D * 1.1f, Half * 2.6f / 100.f), FRotator::ZeroRotator, 0.f, 0.f, 0.f, 2);
	}
	else if (Look.Look == TEXT("lantern"))
	{
		// Lichtkugel schwebt über der Schulter und leuchtet die Umgebung aus
		Add(TEXT("sphere"), FVector(-15.f, 55.f, Half + 5.f), FVector(0.16f), FRotator::ZeroRotator, 30.f, 1.f, 0.f);
		UPointLightComponent* Lamp = NewObject<UPointLightComponent>(Owner);
		Lamp->SetupAttachment(Look.Pieces.Last().Comp);
		Lamp->SetIntensityUnits(ELightUnits::Lumens);
		Lamp->SetIntensity(4500.f);
		Lamp->SetAttenuationRadius(1500.f);
		Lamp->SetLightColor(Color);
		Lamp->SetCastShadows(false);
		Lamp->RegisterComponent();
		Keep.Add(Lamp);
		Look.Lamp = Lamp;
	}
	else if (Look.Look == TEXT("shell"))
	{
		Add(TEXT("sphere"), FVector::ZeroVector, FVector(D * 1.25f, D * 1.25f, Half * 2.6f / 100.f), FRotator::ZeroRotator, 1.2f, 0.22f, 0.f);
		Add(TEXT("cylinder"), FVector(0.f, 0.f, -Half + 4.f), FVector(D * 1.5f, D * 1.5f, 0.012f), FRotator::ZeroRotator, 9.f, 0.6f, 0.f);
	}
	else if (Look.Look == TEXT("critter"))
	{
		if (LoadModel(TEXT("/Game/Environment/Kreaturen/SM_Kreatur_Hase.SM_Kreatur_Hase")))
		{
			Add(NAME_None, FVector(0.f, 0.f, -Half), FVector(1.1f), FRotator(0.f, -90.f, 0.f), 0.f, 1.f, 0.f, 3);
		}
	}
	else if (Look.Look == TEXT("veil"))
	{
		// Flimmernder Schleier um die ganze Figur
		Add(TEXT("sphere"), FVector::ZeroVector, FVector(D, D, Half * 2.2f / 100.f), FRotator::ZeroRotator, 0.f, 0.f, 0.f, 2);
		Add(TEXT("sphere"), FVector::ZeroVector, FVector(D * 0.9f, D * 0.9f, Half * 2.1f / 100.f), FRotator::ZeroRotator, 0.25f, 0.12f, 0.f);
	}
	else if (Look.Look == TEXT("rings") && !Look.Fire)
	{
		for (int32 i = 0; i < 2; ++i)
		{
			Add(TEXT("cylinder"), FVector(0.f, 0.f, -Half - 10.f - i * 25.f), FVector(D * (1.1f + i * 0.35f), D * (1.1f + i * 0.35f), 0.012f),
				FRotator::ZeroRotator, 10.f, 0.6f, i * PI);
		}
	}
}

void UEwigfelsStatusLookComponent::DestroyLook(FLook& Look)
{
	for (FLookPiece& P : Look.Pieces)
	{
		if (P.Comp)
		{
			Keep.Remove(P.Comp);
			Keep.Remove(P.Mat);
			P.Comp->DestroyComponent();
		}
	}
	if (Look.Fire)
	{
		Keep.Remove(Look.Fire);
		Look.Fire->Deactivate(); // Flammen laufen aus, danach räumt sich das System selbst auf
		Look.Fire = nullptr;
	}
	if (Look.Lamp)
	{
		Keep.Remove(Look.Lamp);
		Look.Lamp->DestroyComponent();
		Look.Lamp = nullptr;
	}
	Look.Pieces.Reset();
}

void UEwigfelsStatusLookComponent::SetBodyHidden(bool bHidden)
{
	if (!bHidden)
	{
		for (const TWeakObjectPtr<UPrimitiveComponent>& Part : HiddenBody)
		{
			if (Part.IsValid())
			{
				Part->SetVisibility(true);
			}
		}
		HiddenBody.Reset();
		return;
	}
	if (HiddenBody.Num() > 0)
	{
		return;
	}
	TInlineComponentArray<UPrimitiveComponent*> Parts(GetOwner());
	for (UPrimitiveComponent* Part : Parts)
	{
		if (Part->IsA<UMeshComponent>() && Part->IsVisible() && !Keep.Contains(Part))
		{
			Part->SetVisibility(false);
			HiddenBody.Add(Part);
		}
	}
}

void UEwigfelsStatusLookComponent::SetAnimsPaused(bool bPaused)
{
	if (bPaused == bPausedAnims)
	{
		return;
	}
	bPausedAnims = bPaused;
	if (const ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		if (USkeletalMeshComponent* Mesh = Character->GetMesh())
		{
			Mesh->bPauseAnims = bPaused; // gefroren = Pose bleibt stehen
		}
	}
}

void UEwigfelsStatusLookComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Age += DeltaTime;
	for (FLook& L : Looks)
	{
		for (FLookPiece& P : L.Pieces)
		{
			if (!P.Comp)
			{
				continue;
			}
			if (L.Look == TEXT("lantern"))
			{
				P.Comp->SetRelativeLocation(P.Offset + FVector(FMath::Sin(Age * 0.9f) * 12.f, FMath::Cos(Age * 1.1f) * 8.f, FMath::Sin(Age * 1.7f) * 9.f));
			}
			else if (L.Look == TEXT("critter"))
			{
				P.Comp->SetRelativeLocation(P.Offset + FVector(0.f, 0.f, 14.f * FMath::Abs(FMath::Sin(Age * 9.f))));
			}
			else if (L.Look == TEXT("notes"))
			{
				const float A = Age * 3.4f + P.Phase;
				P.Comp->SetRelativeLocation(P.Offset + FVector(FMath::Cos(A) * 38.f, FMath::Sin(A) * 38.f, FMath::Sin(A * 2.f) * 8.f));
			}
			else if (L.Look == TEXT("rings"))
			{
				const float Pulse = 1.f + 0.08f * FMath::Sin(Age * 4.f + P.Phase);
				P.Comp->SetRelativeScale3D(FVector(P.BaseScale.X * Pulse, P.BaseScale.Y * Pulse, P.BaseScale.Z));
				P.Comp->SetRelativeRotation(FRotator(0.f, Age * 90.f * (P.Phase > 0.f ? -1.f : 1.f), 0.f));
			}
			else if (L.Look == TEXT("ice") && P.Mat)
			{
				P.Mat->SetScalarParameterValue(TEXT("Glow"), 1.6f + 0.4f * FMath::Sin(Age * 2.f));
			}
		}
	}
}

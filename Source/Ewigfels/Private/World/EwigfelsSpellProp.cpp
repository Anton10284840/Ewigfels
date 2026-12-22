// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsSpellProp.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "World/EwigfelsSpellTargetComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

AEwigfelsSpellProp::AEwigfelsSpellProp()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	SpellTarget = CreateDefaultSubobject<UEwigfelsSpellTargetComponent>(TEXT("SpellTarget"));
	SpellTarget->OnUnlocked.AddDynamic(this, &AEwigfelsSpellProp::HandleUnlocked);
}

void AEwigfelsSpellProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsSpellProp, Kind, COND_InitialOnly);
}

void AEwigfelsSpellProp::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (GetWorld() && !GetWorld()->IsGameWorld())
	{
		Build(); // Vorschau im Editor; im Spiel baut BeginPlay, dann ist Kind auch bei Mitspielern da
	}
}

void AEwigfelsSpellProp::BeginPlay()
{
	Build(); // vor Super: SpellTarget blendet dort die Teile ein und aus
	Super::BeginPlay();
	if (Lid && !SpellTarget->IsLocked())
	{
		HandleUnlocked();
	}
}

void AEwigfelsSpellProp::Build()
{
	for (UStaticMeshComponent* Old : Parts)
	{
		if (Old)
		{
			Old->DestroyComponent();
		}
	}
	Parts.Reset();
	Lid = nullptr;

	const FLinearColor Stone(0.24f, 0.23f, 0.22f);
	const FLinearColor Wood(0.14f, 0.075f, 0.035f);
	auto Add = [this](FName Shape, const FVector& At, const FVector& SizeCm, const FLinearColor& Color, FName Tag = NAME_None, const FRotator& Turn = FRotator::ZeroRotator)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this,
			GetWorld()->IsGameWorld() ? FName(*FString::Printf(TEXT("Teil_%d"), Parts.Num())) : NAME_None, RF_Transient);
		Part->SetNetAddressable(); // gleicher Name überall: Mitspieler können auf der Brücke stehen
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(EwigfelsSpellVisuals::GetShape(Shape));
		Part->SetupAttachment(RootComponent);
		Part->SetRelativeLocationAndRotation(At, Turn);
		Part->SetRelativeScale3D(SizeCm / 100.0);
		Part->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		if (!Tag.IsNone())
		{
			Part->ComponentTags.Add(Tag);
		}
		Part->RegisterComponent();
		EwigfelsSpellVisuals::ApplySolid(Part, Color);
		Parts.Add(Part);
		return Part;
	};
	const FName Whole(TEXT("Ganz"));
	const FName Broken(TEXT("Kaputt"));
	switch (Kind)
	{
	case EEwigfelsSpellPropKind::Statue:
		Add(TEXT("cube"), FVector(0.0, 0.0, 25.0), FVector(110.0, 110.0, 50.0), Stone);
		Add(TEXT("cone"), FVector(0.0, 0.0, 130.0), FVector(80.0, 80.0, 160.0), Stone, Whole);
		Add(TEXT("sphere"), FVector(0.0, 0.0, 220.0), FVector(42.0), Stone, Whole);
		Add(TEXT("cylinder"), FVector(0.0, 0.0, 70.0), FVector(70.0, 70.0, 40.0), Stone, Broken, FRotator(8.0, 0.0, 0.0));
		Add(TEXT("cone"), FVector(95.0, 40.0, 25.0), FVector(55.0, 55.0, 90.0), Stone, Broken, FRotator(84.0, 30.0, 0.0));
		Add(TEXT("sphere"), FVector(-90.0, 70.0, 20.0), FVector(42.0), Stone, Broken);
		break;
	case EEwigfelsSpellPropKind::Bridge:
		Add(TEXT("cube"), FVector(-330.0, 0.0, 60.0), FVector(60.0, 220.0, 120.0), Stone);
		Add(TEXT("cube"), FVector(330.0, 0.0, 60.0), FVector(60.0, 220.0, 120.0), Stone);
		Add(TEXT("cube"), FVector(0.0, 0.0, 112.0), FVector(610.0, 200.0, 16.0), Wood, Whole);
		Add(TEXT("cube"), FVector(-200.0, 20.0, 45.0), FVector(230.0, 190.0, 16.0), Wood, Broken, FRotator(28.0, 5.0, 0.0));
		Add(TEXT("cube"), FVector(180.0, -30.0, 30.0), FVector(260.0, 170.0, 16.0), Wood, Broken, FRotator(-18.0, -8.0, 4.0));
		break;
	case EEwigfelsSpellPropKind::Chest:
		Add(TEXT("cube"), FVector(0.0, 0.0, 28.0), FVector(60.0, 100.0, 56.0), Wood);
		Lid = Add(TEXT("cube"), FVector(0.0, 0.0, 65.0), FVector(64.0, 104.0, 18.0), Wood * 1.4f);
		EwigfelsSpellVisuals::ApplyGlow(Add(TEXT("sphere"), FVector(32.0, 0.0, 52.0), FVector(16.0), Stone), FLinearColor(1.f, 0.75f, 0.2f), 6.f);
		break;
	case EEwigfelsSpellPropKind::Memory:
		Add(TEXT("cylinder"), FVector(0.0, 0.0, 20.0), FVector(90.0, 90.0, 40.0), Stone);
		EwigfelsSpellVisuals::ApplyGlow(Add(TEXT("sphere"), FVector(0.0, 0.0, 70.0), FVector(26.0), Stone), FLinearColor(0.5f, 1.f, 0.7f), 5.f);
		break;
	}
}

void AEwigfelsSpellProp::HandleUnlocked()
{
	if (Lid)
	{
		Lid->SetRelativeLocationAndRotation(FVector(-40.0, 0.0, 92.0), FRotator(70.0, 0.0, 0.0));
	}
}

void AEwigfelsSpellProp::SpawnShowcase(UWorld* World, const FVector& Base)
{
	auto Spawn = [World](EEwigfelsSpellPropKind PropKind, const FVector& At, double Yaw, TFunctionRef<void(UEwigfelsSpellTargetComponent&)> Setup)
	{
		const FTransform Place(FRotator(0.0, Yaw, 0.0), At);
		if (AEwigfelsSpellProp* Prop = World->SpawnActorDeferred<AEwigfelsSpellProp>(StaticClass(), Place, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			Prop->Kind = PropKind;
			Setup(*Prop->SpellTarget);
			UGameplayStatics::FinishSpawningActor(Prop, Place);
		}
	};
	Spawn(EEwigfelsSpellPropKind::Statue, Base + FVector(-1500.0, -900.0, 0.0), 0.0, [](UEwigfelsSpellTargetComponent& T) { T.bBroken = true; });
	Spawn(EEwigfelsSpellPropKind::Bridge, Base + FVector(-1700.0, 0.0, 0.0), 90.0, [](UEwigfelsSpellTargetComponent& T) { T.bBroken = true; T.bRepairable = false; });
	Spawn(EEwigfelsSpellPropKind::Chest, Base + FVector(-1500.0, 900.0, 0.0), 0.0, [](UEwigfelsSpellTargetComponent& T) { T.bLocked = true; });
	Spawn(EEwigfelsSpellPropKind::Memory, Base + FVector(-1250.0, 1250.0, 0.0), 0.0, [](UEwigfelsSpellTargetComponent& T) { T.MemoryId = TEXT("Arena_Erste_Stunde"); });
}

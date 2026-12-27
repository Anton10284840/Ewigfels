// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsPlaces.h"
#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Appearance/EwigfelsAppearanceSubsystem.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "UI/EwigfelsJournal.h"
#include "World/EwigfelsMirror.h"
#include "World/EwigfelsMissionDirector.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#define LOCTEXT_NAMESPACE "EwigfelsPlaces"

// ---------------------------------------------------------------------------
// Daten

bool FEwigfelsPlaceDef::Parse(const FString& Json, TMap<FName, FEwigfelsPlaceDef>& Out, FString& OutError)
{
	Out.Reset();
	TSharedPtr<FJsonObject> Root;
	const TSharedPtr<FJsonObject>* Places = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid() || !Root->TryGetObjectField(TEXT("places"), Places))
	{
		OutError = TEXT("kein lesbares JSON mit \"places\"");
		return false;
	}
	for (const auto& Pair : (*Places)->Values)
	{
		const TSharedPtr<FJsonObject>* Place = nullptr;
		if (!Pair.Value->TryGetObject(Place))
		{
			OutError = TEXT("Ort ist kein Objekt");
			return false;
		}
		FEwigfelsPlaceDef& Def = Out.Add(FName(*FString(*Pair.Key)));
		auto Each = [Place](const TCHAR* Field, TFunctionRef<void(const TSharedPtr<FJsonObject>&, const FEwigfelsMissionNpc&)> Read, FString& Error)
		{
			const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
			if ((*Place)->TryGetArrayField(Field, List))
			{
				for (const TSharedPtr<FJsonValue>& Value : *List)
				{
					// loc und yaw heißen überall gleich, darum liest der Figuren-Leser mit
					if (const TSharedPtr<FJsonObject> O = Value->AsObject()) { Read(O, FEwigfelsMissionNpc::Parse(O, Error)); }
				}
			}
		};
		auto Name = [](const TSharedPtr<FJsonObject>& O, const TCHAR* Field) { FString S; O->TryGetStringField(Field, S); return FName(*S); };
		Each(TEXT("people"), [&](const TSharedPtr<FJsonObject>& O, const FEwigfelsMissionNpc& N) { Def.People.Add({ N, Name(O, TEXT("shop")) }); }, OutError);
		Each(TEXT("mirrors"), [&](const TSharedPtr<FJsonObject>& O, const FEwigfelsMissionNpc& N) { Def.Mirrors.Add({ Name(O, TEXT("shop")), N.Location, N.Yaw }); }, OutError);
		Each(TEXT("signs"), [&](const TSharedPtr<FJsonObject>& O, const FEwigfelsMissionNpc& N)
		{
			Def.Signs.Add({ Name(O, TEXT("to")), N.Location, N.Yaw, EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("prompt"))), EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("label"))) });
		}, OutError);
		Each(TEXT("stops"), [&](const TSharedPtr<FJsonObject>&, const FEwigfelsMissionNpc& N) { Def.Stops.Add({ N.Name, N.Location, N.Yaw }); }, OutError);
	}
	return true;
}

FName FEwigfelsPlaceDef::MapOf(const UWorld& World)
{
	return FName(*FPackageName::GetShortName(UWorld::RemovePIEPrefix(World.GetPackage()->GetName())));
}

FVector FEwigfelsPlaceDef::Ground(const UWorld& World, FVector Spot)
{
	FHitResult Hit;
	// Von Kopfhöhe nach unten: Stände haben ein Dach
	if (World.LineTraceSingleByChannel(Hit, Spot + FVector(0.0, 0.0, 160.0), Spot - FVector(0.0, 0.0, 600.0), ECC_WorldStatic)) { Spot.Z = Hit.ImpactPoint.Z; }
	return Spot;
}

const FEwigfelsPlaceDef* FEwigfelsPlaceDef::Find(FName Map)
{
	static const TMap<FName, FEwigfelsPlaceDef> All = []()
	{
		TMap<FName, FEwigfelsPlaceDef> Result;
		FString Text, Error;
		if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/World/Laeden.json"))) || !Parse(Text, Result, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Laeden.json: %s"), *Error);
		}
		return Result;
	}();
	return All.Find(Map);
}

// ---------------------------------------------------------------------------
// Aufstellen

bool UEwigfelsPlacesSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UEwigfelsPlacesSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	const FName Map = FEwigfelsPlaceDef::MapOf(InWorld);
	const FEwigfelsPlaceDef* Place = FEwigfelsPlaceDef::Find(Map);
	if (!Place || InWorld.GetNetMode() == NM_Client)
	{
		return;
	}
	auto Ground = [&InWorld](const FVector& Spot) { return FEwigfelsPlaceDef::Ground(InWorld, Spot); };
	for (int32 i = 0; i < Place->People.Num(); ++i)
	{
		const FEwigfelsMissionNpc& Npc = Place->People[i].Npc;
		const FTransform At(FRotator(0.f, Npc.Yaw, 0.f), Ground(Npc.Location) + FVector(0.0, 0.0, AEwigfelsStoryNPC::HalfHeightOf(Npc) + 2.0));
		if (AEwigfelsShopkeeper* Person = InWorld.SpawnActorDeferred<AEwigfelsShopkeeper>(AEwigfelsShopkeeper::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			Person->SetupPerson(Map, i);
			UGameplayStatics::FinishSpawningActor(Person, At);
		}
	}
	for (const FEwigfelsPlaceDef::FMirror& M : Place->Mirrors)
	{
		const FTransform At(FRotator(0.f, M.Yaw, 0.f), Ground(M.Location));
		if (AEwigfelsMirror* Mirror = InWorld.SpawnActorDeferred<AEwigfelsMirror>(AEwigfelsMirror::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			Mirror->ShopId = M.Shop;
			UGameplayStatics::FinishSpawningActor(Mirror, At);
		}
	}
	for (int32 i = 0; i < Place->Signs.Num(); ++i)
	{
		const FTransform At(FRotator(0.f, Place->Signs[i].Yaw, 0.f), Ground(Place->Signs[i].Location));
		if (AEwigfelsSignpost* Sign = InWorld.SpawnActorDeferred<AEwigfelsSignpost>(AEwigfelsSignpost::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			Sign->SetupSign(Map, i);
			UGameplayStatics::FinishSpawningActor(Sign, At);
		}
	}
}

// ---------------------------------------------------------------------------
// Händler

void AEwigfelsShopkeeper::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsShopkeeper, Map, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AEwigfelsShopkeeper, Index, COND_InitialOnly);
}

const FEwigfelsPlaceDef::FPerson* AEwigfelsShopkeeper::GetPerson() const
{
	const FEwigfelsPlaceDef* Place = FEwigfelsPlaceDef::Find(Map);
	return Place && Place->People.IsValidIndex(Index) ? &Place->People[Index] : nullptr;
}

const FEwigfelsMissionNpc* AEwigfelsShopkeeper::GetDef() const
{
	const FEwigfelsPlaceDef::FPerson* Person = GetPerson();
	return Person ? &Person->Npc : nullptr;
}

FName AEwigfelsShopkeeper::GetShop() const
{
	const FEwigfelsPlaceDef::FPerson* Person = GetPerson();
	return Person ? Person->Shop : NAME_None;
}

FText AEwigfelsShopkeeper::GetInteractPrompt_Implementation() const
{
	if (GetShop().IsNone())
	{
		return Super::GetInteractPrompt_Implementation();
	}
	const FEwigfelsMissionNpc* Def = GetDef();
	return Def ? FText::Format(LOCTEXT("Shop", "Bei {0} einkaufen"), Def->Name) : FText::GetEmpty();
}

void AEwigfelsShopkeeper::Interact_Implementation(APawn* InstigatorPawn)
{
	if (GetShop().IsNone())
	{
		Super::Interact_Implementation(InstigatorPawn);
		return;
	}
	APlayerController* PC = InstigatorPawn ? Cast<APlayerController>(InstigatorPawn->GetController()) : nullptr;
	const ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	const UEwigfelsInventorySubsystem* Bag = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr;
	if (!LP || !Bag)
	{
		return;
	}
	if (HasAuthority()) { Say(TEXT("shop"), InstigatorPawn); }
	if (Bag->FindShop(GetShop()))
	{
		LP->GetSubsystem<UEwigfelsJournalSubsystem>()->OpenShop(GetShop());
		return;
	}
	UEwigfelsAppearanceComponent* Look = InstigatorPawn->FindComponentByClass<UEwigfelsAppearanceComponent>();
	if (Look && Look->IsCreated())
	{
		// Rücken zum Stand: die Kamera steht vor der Figur und braucht freien Platz
		const FRotator Away(0.0, (InstigatorPawn->GetActorLocation() - GetActorLocation()).Rotation().Yaw, 0.0);
		PC->SetControlRotation(Away); // sonst dreht sich die Figur gleich wieder zum Blick
		InstigatorPawn->SetActorLocationAndRotation(InstigatorPawn->GetActorLocation() + Away.Vector() * 110.0, Away, true); // ein Schritt weg, sonst steht ein Fuß auf der Theke
		if (const ACharacter* Character = Cast<ACharacter>(InstigatorPawn))
		{
			Character->GetMesh()->InitAnim(true); // die Bewegungsanimation (Offset Root Bone) hielte sonst die alte Drehung
		}
		LP->GetSubsystem<UEwigfelsCreatorSubsystem>()->Open(Look, GetShop());
	}
}

// ---------------------------------------------------------------------------
// Wegweiser

AEwigfelsSignpost::AEwigfelsSignpost()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Post = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Post"));
	Post->SetupAttachment(RootComponent);
	Post->SetCollisionProfileName(TEXT("BlockAll"));
	Post->SetRelativeLocation(FVector(0.f, 0.f, 115.f));
	Post->SetRelativeScale3D(FVector(0.11f, 0.11f, 2.3f));
	Board = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Board"));
	Board->SetupAttachment(RootComponent);
	Board->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Board->SetRelativeLocation(FVector(6.f, 30.f, 185.f));
	Board->SetRelativeScale3D(FVector(0.05f, 1.05f, 0.26f));
	Label = CreateDefaultSubobject<UTextRenderComponent>(TEXT("Label"));
	Label->SetupAttachment(RootComponent);
	Label->SetRelativeLocation(FVector(9.f, 30.f, 185.f));
	Label->SetHorizontalAlignment(EHTA_Center);
	Label->SetVerticalAlignment(EVRTA_TextCenter);
	Label->SetWorldSize(17.f);
	Label->SetTextRenderColor(FColor(255, 226, 160));
}

void AEwigfelsSignpost::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsSignpost, Map, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AEwigfelsSignpost, Index, COND_InitialOnly);
}

void AEwigfelsSignpost::BeginPlay()
{
	Super::BeginPlay();
	if (const FEwigfelsPlaceDef::FSign* Sign = GetSign()) { Label->SetText(Sign->Label); }
	if (UStaticMesh* Model = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(TEXT("/Game/Environment/Prolog/SM_Wegweiser.SM_Wegweiser")))))
	{
		Post->SetStaticMesh(Model);
		Post->SetRelativeLocation(FVector::ZeroVector);
		Post->SetRelativeScale3D(FVector::OneVector);
		return;
	}
	// Ohne Baukasten: Grundformen
	Post->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("Cylinder")));
	Board->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("Cube")));
	if (UMaterialInterface* Wood = Cast<UMaterialInterface>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(TEXT("/Game/Environment/Materials/MI_Akad_Balken.MI_Akad_Balken")))))
	{
		Post->SetMaterial(0, Wood);
		Board->SetMaterial(0, Wood);
	}
	else
	{
		EwigfelsSpellVisuals::ApplySolid(Post, FLinearColor(0.10f, 0.055f, 0.03f), 0.75f);
		EwigfelsSpellVisuals::ApplySolid(Board, FLinearColor(0.24f, 0.14f, 0.07f), 0.7f);
	}
}

const FEwigfelsPlaceDef::FSign* AEwigfelsSignpost::GetSign() const
{
	const FEwigfelsPlaceDef* Place = FEwigfelsPlaceDef::Find(Map);
	return Place && Place->Signs.IsValidIndex(Index) ? &Place->Signs[Index] : nullptr;
}

bool AEwigfelsSignpost::CanTravel(const UWorld* World)
{
	const AEwigfelsMissionDirector* Director = World ? AEwigfelsMissionDirector::Find(World) : nullptr;
	return World && World->GetNetMode() == NM_Standalone && !(Director && Director->IsMissionActive());
}

FText AEwigfelsSignpost::GetInteractPrompt_Implementation() const
{
	const FEwigfelsPlaceDef::FSign* Sign = GetSign();
	return Sign && CanTravel(GetWorld()) ? Sign->Prompt : FText::GetEmpty();
}

void AEwigfelsSignpost::Interact_Implementation(APawn* InstigatorPawn)
{
	const FEwigfelsPlaceDef::FSign* Sign = GetSign();
	if (Sign && InstigatorPawn && CanTravel(GetWorld()))
	{
		TravelTo(InstigatorPawn, Sign->To);
	}
}

void AEwigfelsSignpost::TravelTo(APawn* Traveller, FName To)
{
	UEwigfelsAppearanceSubsystem* Looks = Traveller->GetGameInstance()->GetSubsystem<UEwigfelsAppearanceSubsystem>();
	const UEwigfelsAppearanceComponent* Look = Traveller->FindComponentByClass<UEwigfelsAppearanceComponent>();
	if (Looks && Look && Look->IsCreated())
	{
		Looks->TravelLook = Look->GetAppearance();
	}
	UGameplayStatics::OpenLevel(Traveller, FName(*(TEXT("/Game/Maps/") + To.ToString())));
}

#undef LOCTEXT_NAMESPACE

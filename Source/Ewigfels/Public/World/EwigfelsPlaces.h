// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/EwigfelsInteractable.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsStoryNPC.h"
#include "EwigfelsPlaces.generated.h"

class UStaticMeshComponent;
class UTextRenderComponent;

/** Was in einer Karte steht: Abschnitt "places" aus Content/Data/World/Laeden.json. */
struct EWIGFELS_API FEwigfelsPlaceDef
{
	struct FPerson { FEwigfelsMissionNpc Npc; FName Shop; };
	struct FMirror { FName Shop; FVector Location; float Yaw = 0.f; };
	struct FSign   { FName To; FVector Location; float Yaw = 0.f; FText Prompt; FText Label; };

	/** Ziel der Schnellreise auf der Karte. */
	struct FStop { FText Name; FVector Location; float Yaw = 0.f; };

	TArray<FPerson> People;
	TArray<FMirror> Mirrors;
	TArray<FSign> Signs;
	TArray<FStop> Stops;

	static const FEwigfelsPlaceDef* Find(FName Map);
	/** Kurzname der Karte, wie er in Laeden.json steht. */
	static FName MapOf(const UWorld& World);
	/** Punkt auf den Boden darunter setzen. */
	static FVector Ground(const UWorld& World, FVector Spot);
	static bool Parse(const FString& Json, TMap<FName, FEwigfelsPlaceDef>& Out, FString& OutError);
};

/** Stellt Händler, Spiegel und Wegweiser der Karte auf (nur Server). */
UCLASS()
class EWIGFELS_API UEwigfelsPlacesSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
};

/** Händler am Stand. E: Waren (Reisebuch im Laden-Modus) oder der Spiegel seines Ladens. Ohne "shop": Bewohner, der spaziert und plaudert. */
UCLASS(NotPlaceable)
class EWIGFELS_API AEwigfelsShopkeeper : public AEwigfelsStoryNPC
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual FText GetInteractPrompt_Implementation() const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	/** Vor dem Spawnen setzen (SpawnActorDeferred). */
	void SetupPerson(FName InMap, int32 InIndex) { Map = InMap; Index = InIndex; }
	FName GetShop() const;

protected:
	virtual const FEwigfelsMissionNpc* GetDef() const override;
	/** Kundschaft: Arbeit ruhen lassen. */
	virtual float NoticeDistance() const override { return GetShop().IsNone() ? Super::NoticeDistance() : 330.f; }

private:
	const FEwigfelsPlaceDef::FPerson* GetPerson() const;

	UPROPERTY(Replicated)
	FName Map;

	UPROPERTY(Replicated)
	int32 Index = INDEX_NONE;
};

/** Wegweiser zu einer anderen Karte. Geld, Tasche und Aussehen kommen mit. */
UCLASS(NotPlaceable)
class EWIGFELS_API AEwigfelsSignpost : public AActor, public IEwigfelsInteractable
{
	GENERATED_BODY()

public:
	AEwigfelsSignpost();
	virtual void BeginPlay() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual FText GetInteractPrompt_Implementation() const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	/** Während einer Mission bleibt man in ihrer Welt; im Koop reist noch niemand (Kartenwechsel für alle kommt mit den Regionen). */
	static bool CanTravel(const UWorld* World);
	/** Andere Karte öffnen, das Aussehen reist mit. */
	static void TravelTo(APawn* Traveller, FName To);

	void SetupSign(FName InMap, int32 InIndex) { Map = InMap; Index = InIndex; }

private:
	const FEwigfelsPlaceDef::FSign* GetSign() const;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> Post;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> Board;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UTextRenderComponent> Label;

	UPROPERTY(Replicated)
	FName Map;

	UPROPERTY(Replicated)
	int32 Index = INDEX_NONE;
};

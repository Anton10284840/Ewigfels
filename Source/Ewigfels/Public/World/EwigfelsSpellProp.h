// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EwigfelsSpellProp.generated.h"

class UEwigfelsSpellTargetComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EEwigfelsSpellPropKind : uint8
{
	/** Zerbrochene Statue für Wiederschein. */
	Statue,
	/** Eingestürzte Brücke: Rückschein stellt sie kurz wieder her. */
	Bridge,
	/** Truhe mit Runenschloss für Klinkenzauber. */
	Chest,
	/** Erinnerungsstein für Seelenecho. */
	Memory
};

/** Ding zum Verzaubern aus Grundformen, bis es echte Modelle gibt. Werte an SpellTarget einstellen. */
UCLASS()
class EWIGFELS_API AEwigfelsSpellProp : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsSpellProp();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	/** Je ein Stück hinter Base aufstellen (Testarena). Nur Server. */
	static void SpawnShowcase(UWorld* World, const FVector& Base);

	UEwigfelsSpellTargetComponent* GetSpellTarget() const { return SpellTarget; }

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Replicated, Category = "Ewigfels|World")
	EEwigfelsSpellPropKind Kind = EEwigfelsSpellPropKind::Statue;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UEwigfelsSpellTargetComponent> SpellTarget;

	/** Deckel der Truhe. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Lid;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	UFUNCTION()
	void HandleUnlocked();

private:
	void Build();
};

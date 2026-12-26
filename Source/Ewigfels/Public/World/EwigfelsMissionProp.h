// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/EwigfelsInteractable.h"
#include "EwigfelsMissionProp.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;
struct FEwigfelsMissionProp;

/**
 * Ding zum Anfassen in einer Mission: Glimmfalter (flattert, flüchtet), Laterne (wird angeschnippt, brennt dann
 * in der Magiefarbe des Spielers), Runenplatten, Fundstück oder ausgebüxter Tisch. Meldet dem Questsystem interact/cast/collect, wenn es fertig ist.
 * Benutzen entscheidet der Server, die Optik baut jede Maschine selbst aus den Daten.
 */
UCLASS(NotPlaceable)
class EWIGFELS_API AEwigfelsMissionProp : public AActor, public IEwigfelsInteractable
{
	GENERATED_BODY()

public:
	AEwigfelsMissionProp();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	virtual FText GetInteractPrompt_Implementation() const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	/** Vor dem Spawnen setzen (SpawnActorDeferred). */
	void Setup(FName InMissionId, FName InPropId) { MissionId = InMissionId; PropId = InPropId; }

	/** Nur Server: einmal benutzen (fangen, schnippen). */
	void Use(APawn* User);

	bool IsDone() const { return bDone; }
	const FEwigfelsMissionProp* GetDef() const;

protected:
	UFUNCTION()
	void OnRep_State();

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<USphereComponent> Trigger;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> Stand;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> Flame;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> WingL;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> WingR;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Replicated)
	FName MissionId;

	UPROPERTY(Replicated)
	FName PropId;

	UPROPERTY(ReplicatedUsing = OnRep_State)
	uint8 Step = 0;

	UPROPERTY(ReplicatedUsing = OnRep_State)
	bool bDone = false;

	/** Farbe der Flamme = Magiefarbe dessen, der sie angezündet hat. */
	UPROPERTY(ReplicatedUsing = OnRep_State)
	FLinearColor LitColor = FLinearColor(1.f, 0.72f, 0.32f);

private:
	bool IsMoth() const;
	bool IsRunes() const;
	bool IsRunner() const;
	void TickRunner(const FEwigfelsMissionProp& Def);
	/** Rune fertig gezeichnet bzw. einfach gedrückt: Geste zeigen und dem Server melden. */
	void Perform(APawn* User);
	void TickRunes(const FEwigfelsMissionProp& Def);
	void RefreshLook();
	FVector GetSpot() const;

	/** Trittplatten: erst die richtigen in Reihenfolge, dann die falschen. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Plates;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> PlateMats;

	uint8 ShownStep = 0;
	bool bShownDone = false;
	float LastUseTime = -10.f;
	/** Runner: gefangen an diesem Ort, zu dieser Zeit. */
	FVector CaughtAt = FVector::ZeroVector;
	float CaughtTime = 0.f;
};

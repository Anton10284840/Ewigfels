// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EwigfelsMagicGarland.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;

/**
 * Girlande ohne Schnur: Wimpel, Lichter und Sterne schlängeln sich als Schwarm durch die Luft oder kreisen um einen Punkt.
 * Reine Optik, läuft auf jedem Rechner für sich. Bahn: gleiche Formel wie Plan.girlande_ort in Scripts/Python/kesselbrunn_plan.py.
 */
UCLASS()
class EWIGFELS_API AEwigfelsMagicGarland : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsMagicGarland();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Vom Karten-Skript aufgerufen. Teile wechseln sich ab (höchstens MaxParts), End relativ zum Anfang, Radius > 0 = Kreis um den Ursprung. Alles in cm. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Welt")
	void Setup(const TArray<UStaticMesh*>& Parts, FVector InEnd, float InRadius, int32 InCount, float InPhase);

	/** Lage des Stücks Index zur Zeit Time, relativ zum Anfang. */
	static FTransform Place(const FVector& InEnd, float InRadius, int32 InCount, int32 InIndex, float InTime);

private:
	static constexpr int32 MaxParts = 6;

	void Arrange(float Time);

	/** Ein Bündel je Teil im Wechsel. */
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Strands;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	FVector End = FVector::ZeroVector;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	float Radius = 0.f;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	int32 Count = 0;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	int32 PartCount = 0;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	float Phase = 0.f;
};

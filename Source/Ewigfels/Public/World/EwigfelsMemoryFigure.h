// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EwigfelsMemoryFigure.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** Lichtgestalt in einer Erinnerung (Seelenecho). Rein lokal, geht einmal von A nach B und verblasst. */
UCLASS(NotPlaceable)
class EWIGFELS_API AEwigfelsMemoryFigure : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsMemoryFigure();

	virtual void Tick(float DeltaSeconds) override;

	/** Height 1 = Erwachsene. */
	void Play(const FVector& InFrom, const FVector& InTo, float Height, float InSeconds);

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Head;

	UPROPERTY()
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Glows;

	FVector From = FVector::ZeroVector;
	FVector To = FVector::ZeroVector;
	float Seconds = 1.f;
	float Age = 0.f;
};

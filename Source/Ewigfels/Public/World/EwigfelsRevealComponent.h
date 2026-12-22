// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EwigfelsRevealComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FEwigfelsRevealChanged, bool, bVisible);

/**
 * Verborgene Schrift, Fußspuren, Hinweise: Der Actor ist nur zu sehen, solange die eigene Figur mit Laternenlicht oder
 * Spurschein (Status mit reveal_radius) nah genug ist. Rein lokal: Im Koop sieht nur, wer den Zauber wirkt.
 */
UCLASS(ClassGroup = (Ewigfels), meta = (BlueprintSpawnableComponent))
class EWIGFELS_API UEwigfelsRevealComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsRevealComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|World")
	bool IsRevealed() const { return bRevealed; }

	/** Lokal, bei jedem Auftauchen und Verschwinden. */
	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|World")
	FEwigfelsRevealChanged OnRevealChanged;

private:
	void Show(bool bShow);

	bool bRevealed = false;
};

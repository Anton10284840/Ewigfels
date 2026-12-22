// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Engine/StreamableManager.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "EwigfelsPreloadSubsystem.generated.h"

/**
 * Lädt Effekte, Gesten, Gegner und Figurenteile gleich nach dem Start im Hintergrund und hält sie fest.
 * Sonst lädt jeder Zauber beim ersten Einsatz mitten im Kampf nach (spürbarer Hänger).
 */
UCLASS()
class EWIGFELS_API UEwigfelsPreloadSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** 0–1, für die Ladeanzeige im Startmenü. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Laden")
	float GetProgress() const;

private:
	void Begin();

	FStreamableManager Streamable;
	TSharedPtr<FStreamableHandle> Handle;
	double StartTime = 0.0;
	bool bStarted = false;
	bool bDone = false;
};

// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "EwigfelsSettings.generated.h"

/** Einstellungen des Spielers, gespeichert in Saved/Config (GameUserSettings.ini). Zugriff: UEwigfelsSettings::Get(). */
UCLASS(Config = GameUserSettings)
class EWIGFELS_API UEwigfelsSettings : public UObject
{
	GENERATED_BODY()

public:
	static UEwigfelsSettings* Get() { return GetMutableDefault<UEwigfelsSettings>(); }

	/** Zielhilfe 0–1, getrennt nach Gerät. 0 = aus. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0, ClampMax = 1))
	float AimAssistGamepad = 0.7f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0, ClampMax = 1))
	float AimAssistMouse = 0.25f;

	/** Faktor auf das Umsehen, 1 = Standard. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0.2, ClampMax = 3))
	float LookSpeedGamepad = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0.2, ClampMax = 3))
	float LookSpeedMouse = 1.f;
};

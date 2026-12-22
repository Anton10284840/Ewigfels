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
	float AimAssistMouse = 0.6f;

	/** Faktor auf das Umsehen, 1 = Standard. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0.5, ClampMax = 2))
	float LookSpeedGamepad = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0.5, ClampMax = 2))
	float LookSpeedMouse = 1.f;

	/** Stick: wie stark das Umsehen anläuft. 0 = sofort volles Tempo. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0, ClampMax = 1.5))
	float CameraAcceleration = 1.f;

	/** Controller: wie schnell die Kamera beim Laufen hinter die Figur dreht. 0 = nie. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0, ClampMax = 1.5))
	float FollowCameraSpeed = 1.f;

	/** Lio kämpft im Übungshof mit. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Begleiter")
	bool bCompanion = true;

	/** Tag, Nacht und Wetter im Übungshof. Aus = immer Abendlicht. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Himmel")
	bool bDayCycle = true;
};

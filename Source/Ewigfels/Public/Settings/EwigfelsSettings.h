// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "UObject/Object.h"
#include "EwigfelsSettings.generated.h"

/** Eine frei belegbare Taste (Maus/Tastatur). Controller, Zahlen und F1–F4 bleiben fest. */
struct FEwigfelsKeySlot
{
	FName Id;
	FText Name;
	FKey Default;
};

/** Einstellungen des Spielers, gespeichert in Saved/Config (GameUserSettings.ini). Zugriff: UEwigfelsSettings::Get(). */
UCLASS(Config = GameUserSettings)
class EWIGFELS_API UEwigfelsSettings : public UObject
{
	GENERATED_BODY()

public:
	static UEwigfelsSettings* Get() { return GetMutableDefault<UEwigfelsSettings>(); }

	/** Stufe aus Schwierigkeit.json: 0 Geschichte, 1 Normal, 2 Schwer, 3 Meister. Lesen über FEwigfelsDifficulty::Get(). */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Schwierigkeit", meta = (ClampMin = 0, ClampMax = 3))
	int32 Difficulty = 1;

	/** Zusätzlich zur Stufe: Schaden der Gegner und Zeit für den Konter. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Schwierigkeit", meta = (ClampMin = 0.25, ClampMax = 2))
	float EnemyDamageScale = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Schwierigkeit", meta = (ClampMin = 0.5, ClampMax = 2))
	float ParryTimeScale = 1.f;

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

	/** Wie schnell die Kamera im Kampf von selbst zum Gegner dreht. 0 = nie. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen", meta = (ClampMin = 0, ClampMax = 1.5))
	float CombatCamera = 1.f;

	/** Lio kämpft im Übungshof mit. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Begleiter")
	bool bCompanion = true;

	/** Tag, Nacht und Wetter im Übungshof. Aus = immer Abendlicht. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Himmel")
	bool bDayCycle = true;

	/** Lautstärken 0–1, 0 = aus. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Ton", meta = (ClampMin = 0, ClampMax = 1))
	float VolumeMaster = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Ton", meta = (ClampMin = 0, ClampMax = 1))
	float VolumeEffects = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Ton", meta = (ClampMin = 0, ClampMax = 1))
	float VolumeAmbience = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Ton", meta = (ClampMin = 0, ClampMax = 1))
	float VolumeInterface = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Ton", meta = (ClampMin = 0, ClampMax = 1))
	float VolumeMusic = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Zielen")
	bool bInvertLookY = false;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort", meta = (ClampMin = 0.8, ClampMax = 2))
	float SubtitleScale = 1.f;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort")
	bool bSubtitleBackground = true;

	/** Kompass am oberen Bildrand. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort")
	bool bCompass = true;

	/** Faktor auf Rückstoß und Wackeln der Kamera. 0 = ruhig. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort", meta = (ClampMin = 0, ClampMax = 1))
	float CameraShake = 1.f;

	/** Kurze Vollbild-Aufheller bei Zaubern und das Aufleuchten bei Gewitter. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort")
	bool bScreenFlashes = true;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Grafik")
	bool bMotionBlur = true;

	void ApplyMotionBlur() const;

	/** Farbfilter bei Farbschwäche: 0 aus, 1 Grün, 2 Rot, 3 Blau (Reihenfolge wie EColorVisionDeficiency). */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort", meta = (ClampMin = 0, ClampMax = 3))
	int32 ColorVision = 0;

	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Komfort", meta = (ClampMin = 0, ClampMax = 1))
	float ColorVisionStrength = 0.7f;

	void ApplyColorVision() const;

	/** Nur vom Standard abweichende Tasten, Id aus KeySlots(). */
	UPROPERTY(Config)
	TMap<FName, FKey> Keys;

	static TArray<FEwigfelsKeySlot> KeySlots();
	FKey KeyFor(FName Id) const;
	/** Belegt neu; war die Taste schon vergeben, tauschen beide. false = Taste ist fest vergeben. */
	bool SetKey(FName Id, const FKey& Key);
	/** Kurzer Name für Bildschirm und Menü. */
	static FText KeyLabel(const FKey& Key);

	/** Grafik läuft über UGameUserSettings der Engine; dort wird auch gespeichert. Stufe 0–3 (die niedrigste zählt). */
	static int32 GetQuality();
	static void SetQuality(int32 Level);
	static int32 GetFrameLimit();
	static void SetFrameLimit(int32 Limit);
	static bool IsVSync();
	static void SetVSync(bool bOn);
};

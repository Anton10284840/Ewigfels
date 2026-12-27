// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EwigfelsSky.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class APointLight;
class APostProcessVolume;
class ASkyLight;
class UHierarchicalInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;

/** Licht zu einer Uhrzeit (Content/Data/World/Himmel.json). Faktoren auf das Licht der Karte; Lücken = wie in der Karte. */
struct EWIGFELS_API FEwigfelsSkyKey
{
	float Hour = 0.f;
	float Sun = 1.f;
	float Sky = 1.f;
	float Fog = 1.f;
	float Lamps = 1.f;
	float Saturation = 1.f;
	TOptional<FLinearColor> FogColor;
	TOptional<float> Pitch;
	TOptional<float> Kelvin;
	TOptional<float> ExpMin;
	TOptional<float> ExpMax;
	TOptional<float> Bias;
	TOptional<float> White;
};

struct EWIGFELS_API FEwigfelsWeather
{
	FName Id;
	float Weight = 1.f;
	FVector2f Minutes = FVector2f(4.f, 6.f);
	float Sun = 1.f;
	float Sky = 1.f;
	float Fog = 1.f;
	float Saturation = 1.f;
	float Bias = 0.f;
	float Clouds = 0.f;
	float Wet = 0.f;
	float Puddles = 0.f;
	float Wind = 0.3f;
	float Rain = 0.f;
	float Lightning = 0.f;
};

struct EWIGFELS_API FEwigfelsSkyData
{
	float MapHour = 17.5f;
	float HoursPerMinute = 0.5f;
	/** Farbstimmung für alle Orte: Bloom nur auf hellen Stellen, kühle Schatten, warme Lichter. */
	float Bloom = 0.5f;
	float BloomThreshold = 1.f;
	float Contrast = 1.f;
	float Vignette = 0.25f;
	FLinearColor ShadowTint = FLinearColor::White;
	FLinearColor LightTint = FLinearColor::White;
	float NightFrom = 20.2f;
	float NightTo = 5.4f;
	float NightKelvin = 8000.f;
	float NightPitch = -34.f;
	TArray<FEwigfelsSkyKey> Keys; // nach Stunde sortiert
	TArray<FEwigfelsWeather> Weather;

	static bool Parse(const FString& JsonText, FEwigfelsSkyData& Out, FString& OutError);
	static const FEwigfelsSkyData& Get();

	/** Die beiden Stützstellen um diese Uhrzeit (über Mitternacht hinweg) und wie weit es zur zweiten ist. */
	void Around(float Hour, const FEwigfelsSkyKey*& OutA, const FEwigfelsSkyKey*& OutB, float& OutAlpha) const;
	bool IsNight(float Hour) const { return Hour >= NightFrom || Hour < NightTo; }
};

/**
 * Tag, Nacht und Wetter. Bewegt das Licht, das schon in der Karte steht (Sonne, Himmel, Nebel, Laternen, Belichtung), und
 * lässt es regnen. Uhrzeit und Wetter gibt der Server vor. In Missionen und im Titelbild steht das Licht der Karte still.
 *
 * Konsole: Ewigfels.Himmel.Uhr <0–24> · Ewigfels.Himmel.Wetter <klar|nebel|regen|gewitter>
 */
UCLASS()
class EWIGFELS_API AEwigfelsSky : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsSky();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	static AEwigfelsSky* Find(const UWorld* World);

	/** Hat die Karte bewegliches Licht, mit dem der Himmel arbeiten kann? */
	static bool CanRunIn(const UWorld* World);

	float GetHour() const;
	FName GetWeather() const { return Weather; }

	/** Was gerade zu sehen ist (für den Ton): steht das Licht still, gilt das Abendlicht der Karte. */
	float GetShownHour() const;
	float GetRain() const { return bHeld ? 0.f : Now.Rain; }
	float GetWind() const { return Now.Wind; }
	float GetWetness() const { return bHeld ? 0.f : Now.Wet; }

	/** Nur Server. */
	void SetHour(float NewHour);
	void SetWeather(FName Id, bool bInstant = false);

	/** Licht der Karte (oder das dieser Uhrzeit) sofort herstellen und halten, solange eine Mission läuft. */
	void ShowMapLight(float Hour = -1.f);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|Himmel")
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Rain;

	/** Uhrzeit zum Zeitpunkt HourStamp (Serverzeit). */
	UPROPERTY(Replicated)
	float HourAtStamp = 17.5f;

	UPROPERTY(Replicated)
	float HourStamp = 0.f;

	UPROPERTY(Replicated)
	FName Weather = TEXT("klar");

private:
	struct FLamp
	{
		TWeakObjectPtr<APointLight> Light;
		float Intensity = 0.f;
	};

	void Remember();
	bool ShouldHold() const;
	void Apply(float DeltaSeconds);
	void PickWeather();
	void UpdateRain();
	void UpdateLightning(float DeltaSeconds);
	float ServerTime() const;

	UPROPERTY()
	TObjectPtr<UMaterialParameterCollection> WeatherParams;

	/** Kopie des Wolken-Materials, damit sich der Himmel zuziehen kann. */
	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> CloudMaterial;

	TWeakObjectPtr<ADirectionalLight> Sun;
	TWeakObjectPtr<ASkyLight> SkyLight;
	TWeakObjectPtr<AExponentialHeightFog> Fog;
	TWeakObjectPtr<APostProcessVolume> Post;
	TArray<FLamp> Lamps;

	/** Werte der Karte. */
	FRotator MapSunRotation = FRotator::ZeroRotator;
	float MapSun = 0.f;
	float MapKelvin = 6500.f;
	float MapSky = 1.f;
	float MapFog = 0.01f;
	FLinearColor MapFogColor = FLinearColor::White;
	bool bMapMood = false; // Nebel der Karte trägt den Tag "Stimmung": seine Farbe gilt zu jeder Tageszeit
	float MapExpMin = 0.f;
	float MapExpMax = 0.f;
	float MapBias = 0.f;
	float MapWhite = 6500.f;
	float MapSaturation = 1.f;
	float MapWind = 0.3f;
	float MapCoverage = 0.f;
	float MapDensity = 0.f;

	/** Wetter gerade, läuft dem Ziel hinterher. */
	FEwigfelsWeather Now;
	float NextWeather = 0.f;
	float NextFlash = 0.f;
	float Flash = 0.f;
	float ReleaseAt = 0.f;
	bool bHeld = true;
	float HeldHour = -1.f; // < 0 = Uhrzeit der Karte
	FIntVector RainCell = FIntVector(MAX_int32);
};

// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsSky.h"
#include "Ewigfels.h"
#include "Settings/EwigfelsSettings.h"
#include "UI/EwigfelsTitleMenu.h"
#include "World/EwigfelsMissionDirector.h"
#include "World/EwigfelsSound.h"
#include "World/EwigfelsTestArena.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/LocalPlayer.h"
#include "Engine/PointLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TimerManager.h"
#include "UnrealClient.h"

namespace
{
	const TCHAR* RainMeshPath = TEXT("/Game/Environment/Academy/SM_Akad_Regen.SM_Akad_Regen");
	const TCHAR* WeatherParamsPath = TEXT("/Game/Environment/Materials/MPC_Weather.MPC_Weather");
	/** Eine Regenzelle ist 8 × 8 × 10 m (akademie_bauteile.py). */
	constexpr float RainCellSize = 800.f;
	constexpr int32 RainRange = 3;
	/** Heller wird keine Laterne (Lumen), sonst überstrahlt sie nachts die Gasse. */
	constexpr float LampMax = 170.f;
	/** Grad je Schritt der Sonne. */
	constexpr float SunStep = 0.15f;
	/** Nach einer Mission gehört der Nebel noch kurz dem Missions-Ablauf. */
	constexpr float ReleaseDelay = 4.f;
	const FName WeatherClear(TEXT("klar"));
	/** Parameter der Engine-Wolken (m_SimpleVolumetricCloud). */
	const FName CloudCoverage(TEXT("Cloud_GlobalCoverage"));
	const FName CloudDensity(TEXT("Cloud_GlobalDensity"));

	float SkyNum(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, float Default)
	{
		double V = Default;
		O->TryGetNumberField(Field, V);
		return static_cast<float>(V);
	}

	void SkyOpt(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, TOptional<float>& Out)
	{
		double V = 0.0;
		if (O->TryGetNumberField(Field, V)) { Out = static_cast<float>(V); }
	}

	TArray<float> SkyList(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		TArray<float> Out;
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (O->TryGetArrayField(Field, List))
		{
			for (const TSharedPtr<FJsonValue>& V : *List) { Out.Add(static_cast<float>(V->AsNumber())); }
		}
		return Out;
	}
}

// ---------------------------------------------------------------------------
// Daten

bool FEwigfelsSkyData::Parse(const FString& JsonText, FEwigfelsSkyData& Out, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* Keys = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* Weather = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Root) || !Root
		|| !Root->TryGetArrayField(TEXT("keys"), Keys) || !Root->TryGetArrayField(TEXT("weather"), Weather))
	{
		OutError = TEXT("kein gültiges JSON mit \"keys\" und \"weather\"");
		return false;
	}
	Out = FEwigfelsSkyData();
	Out.MapHour = SkyNum(Root, TEXT("map_hour"), Out.MapHour);
	Out.HoursPerMinute = SkyNum(Root, TEXT("hours_per_minute"), Out.HoursPerMinute);
	const TSharedPtr<FJsonObject>* Look = nullptr;
	if (Root->TryGetObjectField(TEXT("look"), Look))
	{
		Out.Bloom = SkyNum(*Look, TEXT("bloom"), Out.Bloom);
		Out.BloomThreshold = SkyNum(*Look, TEXT("bloom_threshold"), Out.BloomThreshold);
		Out.Contrast = SkyNum(*Look, TEXT("contrast"), Out.Contrast);
		Out.Vignette = SkyNum(*Look, TEXT("vignette"), Out.Vignette);
		if (const TArray<float> C = SkyList(*Look, TEXT("shadow_tint")); C.Num() == 3) { Out.ShadowTint = FLinearColor(C[0], C[1], C[2]); }
		if (const TArray<float> C = SkyList(*Look, TEXT("light_tint")); C.Num() == 3) { Out.LightTint = FLinearColor(C[0], C[1], C[2]); }
	}
	const TSharedPtr<FJsonObject>* Night = nullptr;
	if (Root->TryGetObjectField(TEXT("night"), Night))
	{
		Out.NightFrom = SkyNum(*Night, TEXT("from"), Out.NightFrom);
		Out.NightTo = SkyNum(*Night, TEXT("to"), Out.NightTo);
		Out.NightKelvin = SkyNum(*Night, TEXT("kelvin"), Out.NightKelvin);
		Out.NightPitch = SkyNum(*Night, TEXT("pitch"), Out.NightPitch);
	}
	for (const TSharedPtr<FJsonValue>& Value : *Keys)
	{
		const TSharedPtr<FJsonObject>* O = nullptr;
		if (!Value->TryGetObject(O) || !(*O)->HasField(TEXT("hour")))
		{
			OutError = TEXT("keys: Eintrag ohne hour");
			return false;
		}
		FEwigfelsSkyKey& K = Out.Keys.AddDefaulted_GetRef();
		K.Hour = SkyNum(*O, TEXT("hour"), 0.f);
		K.Sun = SkyNum(*O, TEXT("sun"), 1.f);
		K.Sky = SkyNum(*O, TEXT("sky"), 1.f);
		K.Fog = SkyNum(*O, TEXT("fog"), 1.f);
		K.Lamps = SkyNum(*O, TEXT("lamps"), 1.f);
		K.Saturation = SkyNum(*O, TEXT("saturation"), 1.f);
		SkyOpt(*O, TEXT("pitch"), K.Pitch);
		SkyOpt(*O, TEXT("kelvin"), K.Kelvin);
		SkyOpt(*O, TEXT("bias"), K.Bias);
		SkyOpt(*O, TEXT("white"), K.White);
		if (const TArray<float> C = SkyList(*O, TEXT("fog_color")); C.Num() == 3) { K.FogColor = FLinearColor(C[0], C[1], C[2]); }
		if (const TArray<float> E = SkyList(*O, TEXT("exp")); E.Num() == 2) { K.ExpMin = E[0]; K.ExpMax = E[1]; }
	}
	Out.Keys.Sort([](const FEwigfelsSkyKey& A, const FEwigfelsSkyKey& B) { return A.Hour < B.Hour; });
	for (const TSharedPtr<FJsonValue>& Value : *Weather)
	{
		const TSharedPtr<FJsonObject>* O = nullptr;
		FString Id;
		if (!Value->TryGetObject(O) || !(*O)->TryGetStringField(TEXT("id"), Id))
		{
			OutError = TEXT("weather: Eintrag ohne id");
			return false;
		}
		FEwigfelsWeather& W = Out.Weather.AddDefaulted_GetRef();
		W.Id = FName(*Id);
		W.Weight = SkyNum(*O, TEXT("weight"), 1.f);
		if (const TArray<float> M = SkyList(*O, TEXT("minutes")); M.Num() == 2) { W.Minutes = FVector2f(M[0], M[1]); }
		W.Sun = SkyNum(*O, TEXT("sun"), 1.f);
		W.Sky = SkyNum(*O, TEXT("sky"), 1.f);
		W.Fog = SkyNum(*O, TEXT("fog"), 1.f);
		W.Saturation = SkyNum(*O, TEXT("saturation"), 1.f);
		W.Bias = SkyNum(*O, TEXT("bias"), 0.f);
		W.Clouds = SkyNum(*O, TEXT("clouds"), 0.f);
		W.Wet = SkyNum(*O, TEXT("wet"), 0.f);
		W.Puddles = SkyNum(*O, TEXT("puddles"), 0.f);
		W.Wind = SkyNum(*O, TEXT("wind"), -1.f);
		W.Rain = SkyNum(*O, TEXT("rain"), 0.f);
		W.Lightning = SkyNum(*O, TEXT("lightning"), 0.f);
	}
	if (Out.Keys.Num() < 2 || Out.Weather.Num() == 0)
	{
		OutError = TEXT("mindestens zwei keys und ein Wetter nötig");
		return false;
	}
	return true;
}

const FEwigfelsSkyData& FEwigfelsSkyData::Get()
{
	static const FEwigfelsSkyData Data = []()
	{
		FEwigfelsSkyData D;
		FString Text, Error;
		const FString File = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("World"), TEXT("Himmel.json"));
		if (!FFileHelper::LoadFileToString(Text, *File) || !Parse(Text, D, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Himmel.json: %s"), *Error);
			D = FEwigfelsSkyData();
		}
		return D;
	}();
	return Data;
}

void FEwigfelsSkyData::Around(float Hour, const FEwigfelsSkyKey*& OutA, const FEwigfelsSkyKey*& OutB, float& OutAlpha) const
{
	int32 Next = Keys.IndexOfByPredicate([Hour](const FEwigfelsSkyKey& K) { return K.Hour > Hour; });
	Next = Next == INDEX_NONE ? 0 : Next;
	OutB = &Keys[Next];
	OutA = &Keys[(Next + Keys.Num() - 1) % Keys.Num()];
	const float Span = FMath::Fmod(OutB->Hour - OutA->Hour + 24.f, 24.f);
	OutAlpha = Span > KINDA_SMALL_NUMBER ? FMath::Clamp(FMath::Fmod(Hour - OutA->Hour + 24.f, 24.f) / Span, 0.f, 1.f) : 0.f;
}

// ---------------------------------------------------------------------------
// Aufbau

AEwigfelsSky::AEwigfelsSky()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(1.f);

	Rain = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Rain"));
	RootComponent = Rain;
	Rain->SetMobility(EComponentMobility::Movable);
	Rain->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rain->SetCastShadow(false);
	Rain->bAffectDynamicIndirectLighting = false;
	Rain->SetVisibility(false);
}

void AEwigfelsSky::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AEwigfelsSky, HourAtStamp);
	DOREPLIFETIME(AEwigfelsSky, HourStamp);
	DOREPLIFETIME(AEwigfelsSky, Weather);
}

AEwigfelsSky* AEwigfelsSky::Find(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<AEwigfelsSky> It(World); It; ++It) { return *It; }
	}
	return nullptr;
}

bool AEwigfelsSky::CanRunIn(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<ADirectionalLight> It(World); It; ++It)
		{
			if (It->GetLightComponent()->Mobility == EComponentMobility::Movable) { return true; }
		}
	}
	return false;
}

void AEwigfelsSky::BeginPlay()
{
	Super::BeginPlay();
	Remember();
	const FEwigfelsSkyData& Data = FEwigfelsSkyData::Get();
	Now.Wind = MapWind;
	if (HasAuthority())
	{
		SetHour(Data.MapHour);
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		Rain->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, RainMeshPath, nullptr, LOAD_NoWarn | LOAD_Quiet));
	}
}

void AEwigfelsSky::Remember()
{
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It && !Sun.IsValid(); ++It)
	{
		const UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(It->GetLightComponent());
		if (C && C->Mobility == EComponentMobility::Movable && C->GetAtmosphereSunLightIndex() == 0)
		{
			Sun = *It;
			MapSunRotation = It->GetActorRotation();
			MapSun = C->Intensity;
			MapKelvin = C->Temperature;
		}
	}
	if (TActorIterator<ASkyLight> It(GetWorld()); It)
	{
		SkyLight = *It;
		MapSky = It->GetLightComponent()->Intensity;
	}
	if (TActorIterator<AExponentialHeightFog> It(GetWorld()); It)
	{
		Fog = *It;
		MapFog = It->GetComponent()->FogDensity;
		MapFogColor = It->GetComponent()->FogInscatteringLuminance;
		bMapMood = It->ActorHasTag(TEXT("Stimmung"));
	}
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It && !Post.IsValid(); ++It)
	{
		if (It->bUnbound)
		{
			Post = *It;
			FPostProcessSettings& S = It->Settings;
			MapExpMin = S.AutoExposureMinBrightness;
			MapExpMax = S.AutoExposureMaxBrightness;
			MapBias = S.AutoExposureBias;
			MapWhite = S.WhiteTemp;
			MapSaturation = S.ColorSaturation.X;
			const FEwigfelsSkyData& Look = FEwigfelsSkyData::Get();
			S.bOverride_BloomIntensity = S.bOverride_BloomThreshold = S.bOverride_VignetteIntensity = true;
			S.bOverride_ColorContrast = S.bOverride_ColorGainShadows = S.bOverride_ColorGainHighlights = true;
			S.BloomIntensity = Look.Bloom;
			S.BloomThreshold = Look.BloomThreshold;
			S.VignetteIntensity = Look.Vignette;
			S.ColorContrast = FVector4(Look.Contrast, Look.Contrast, Look.Contrast, 1.f);
			S.ColorGainShadows = FVector4(Look.ShadowTint.R, Look.ShadowTint.G, Look.ShadowTint.B, 1.f);
			S.ColorGainHighlights = FVector4(Look.LightTint.R, Look.LightTint.G, Look.LightTint.B, 1.f);
		}
	}
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
	{
		if (It->GetLightComponent()->Mobility == EComponentMobility::Movable && It->Tags.Num() > 0)
		{
			Lamps.Add({ *It, It->GetLightComponent()->Intensity });
		}
	}
	if (TActorIterator<AVolumetricCloud> It(GetWorld()); It)
	{
		UVolumetricCloudComponent* C = It->FindComponentByClass<UVolumetricCloudComponent>();
		if (UMaterialInterface* Material = C ? C->GetMaterial() : nullptr)
		{
			Material->GetScalarParameterValue(CloudCoverage, MapCoverage);
			Material->GetScalarParameterValue(CloudDensity, MapDensity);
			CloudMaterial = UMaterialInstanceDynamic::Create(Material, this);
			C->SetMaterial(CloudMaterial);
		}
	}
	WeatherParams = LoadObject<UMaterialParameterCollection>(nullptr, WeatherParamsPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (WeatherParams)
	{
		GetWorld()->GetParameterCollectionInstance(WeatherParams)->GetScalarParameterValue(TEXT("WindStrength"), MapWind);
	}
	UE_LOG(LogEwigfels, Log, TEXT("Himmel: Sonne=%d Himmelslicht=%d Nebel=%d Belichtung=%d Lampen=%d Wetterwerte=%d"), Sun.IsValid(), SkyLight.IsValid(), Fog.IsValid(), Post.IsValid(), Lamps.Num(), WeatherParams != nullptr);
}

// ---------------------------------------------------------------------------
// Ablauf

float AEwigfelsSky::ServerTime() const
{
	const AGameStateBase* GS = GetWorld()->GetGameState();
	return GS ? static_cast<float>(GS->GetServerWorldTimeSeconds()) : GetWorld()->GetTimeSeconds();
}

float AEwigfelsSky::GetHour() const
{
	return FMath::Fmod(HourAtStamp + FMath::Max(0.f, ServerTime() - HourStamp) / 60.f * FEwigfelsSkyData::Get().HoursPerMinute, 24.f);
}

void AEwigfelsSky::SetHour(float NewHour)
{
	if (HasAuthority())
	{
		HourAtStamp = FMath::Fmod(FMath::Max(0.f, NewHour), 24.f);
		HourStamp = ServerTime();
	}
}

void AEwigfelsSky::SetWeather(FName Id, bool bInstant)
{
	const FEwigfelsWeather* W = FEwigfelsSkyData::Get().Weather.FindByPredicate([Id](const FEwigfelsWeather& E) { return E.Id == Id; });
	if (!HasAuthority() || !W)
	{
		return;
	}
	Weather = Id;
	NextWeather = GetWorld()->GetTimeSeconds() + FMath::FRandRange(W->Minutes.X, W->Minutes.Y) * 60.f;
	if (bInstant)
	{
		Now = *W;
		Now.Wind = W->Wind < 0.f ? MapWind : W->Wind;
	}
	UE_LOG(LogEwigfels, Log, TEXT("Himmel: Wetter %s"), *Id.ToString());
}

void AEwigfelsSky::PickWeather()
{
	const TArray<FEwigfelsWeather>& All = FEwigfelsSkyData::Get().Weather;
	float Sum = 0.f;
	for (const FEwigfelsWeather& W : All) { Sum += W.Id == Weather ? 0.f : W.Weight; }
	float Roll = FMath::FRand() * Sum;
	for (const FEwigfelsWeather& W : All)
	{
		if (W.Id != Weather && (Roll -= W.Weight) <= 0.f)
		{
			SetWeather(W.Id);
			return;
		}
	}
	SetWeather(WeatherClear);
}

bool AEwigfelsSky::ShouldHold() const
{
	if (!UEwigfelsSettings::Get()->bDayCycle)
	{
		return true;
	}
	const AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	if (Director && Director->IsMissionActive())
	{
		return true;
	}
	const ULocalPlayer* Local = GetWorld()->GetFirstLocalPlayerFromController();
	const UEwigfelsTitleMenuSubsystem* Title = Local ? Local->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr;
	return Title && Title->IsOpen();
}

float AEwigfelsSky::GetShownHour() const
{
	return !bHeld ? GetHour() : HeldHour >= 0.f ? HeldHour : FEwigfelsSkyData::Get().MapHour;
}

void AEwigfelsSky::ShowMapLight(float Hour)
{
	bHeld = true;
	HeldHour = Hour;
	Now = FEwigfelsWeather();
	Now.Wind = MapWind;
	Flash = 0.f;
	Apply(0.f);
	UpdateRain();
}

void AEwigfelsSky::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Time = GetWorld()->GetTimeSeconds();
	if (ShouldHold())
	{
		if (!bHeld)
		{
			ShowMapLight(HeldHour);
		}
		ReleaseAt = Time + ReleaseDelay;
		return;
	}
	if (bHeld)
	{
		if (Time < ReleaseAt)
		{
			return;
		}
		bHeld = false;
		if (HasAuthority())
		{
			SetHour(FEwigfelsSkyData::Get().MapHour); // ohne Sprung weiter
			SetWeather(WeatherClear);
		}
	}
	if (HasAuthority() && Time >= NextWeather)
	{
		PickWeather();
	}

	const FEwigfelsWeather* Target = FEwigfelsSkyData::Get().Weather.FindByPredicate([this](const FEwigfelsWeather& W) { return W.Id == Weather; });
	if (Target)
	{
		// Himmel zieht in rund 15 s zu, Boden wird langsam nass und trocknet noch langsamer
		auto Go = [DeltaSeconds](float& Value, float To, float Speed) { Value = FMath::FInterpTo(Value, To, DeltaSeconds, Speed); };
		Go(Now.Sun, Target->Sun, 0.25f);
		Go(Now.Sky, Target->Sky, 0.25f);
		Go(Now.Fog, Target->Fog, 0.2f);
		Go(Now.Saturation, Target->Saturation, 0.25f);
		Go(Now.Bias, Target->Bias, 0.25f);
		Go(Now.Clouds, Target->Clouds, 0.15f);
		Go(Now.Wind, Target->Wind < 0.f ? MapWind : Target->Wind, 0.3f);
		Now.Rain = FMath::FInterpConstantTo(Now.Rain, Target->Rain, DeltaSeconds, 0.08f);
		Now.Wet = FMath::FInterpConstantTo(Now.Wet, Target->Wet, DeltaSeconds, Target->Wet > Now.Wet ? 0.035f : 0.01f);
		Now.Puddles = FMath::FInterpConstantTo(Now.Puddles, Target->Puddles, DeltaSeconds, Target->Puddles > Now.Puddles ? 0.02f : 0.006f);
		Now.Lightning = Target->Lightning;
	}
	UpdateLightning(DeltaSeconds);
	Apply(DeltaSeconds);
	UpdateRain();
}

void AEwigfelsSky::UpdateLightning(float DeltaSeconds)
{
	const float Time = GetWorld()->GetTimeSeconds();
	Flash = FMath::FInterpConstantTo(Flash, 0.f, DeltaSeconds, 2.2f); // ein weicher Schein, kein Flackern
	if (Now.Lightning <= 0.f || Now.Rain < 0.5f)
	{
		NextFlash = 0.f;
		return;
	}
	if (NextFlash <= 0.f)
	{
		NextFlash = Time + FMath::FRandRange(0.5f, 1.5f) * 60.f / Now.Lightning;
	}
	else if (Time >= NextFlash)
	{
		Flash = UEwigfelsSettings::Get()->bScreenFlashes ? 1.f : 0.f;
		NextFlash = 0.f;
		if (UEwigfelsSoundSubsystem* Sound = GetWorld()->GetSubsystem<UEwigfelsSoundSubsystem>())
		{
			Sound->Thunder();
		}
	}
}

void AEwigfelsSky::Apply(float DeltaSeconds)
{
	const FEwigfelsSkyData& Data = FEwigfelsSkyData::Get();
	if (Data.Keys.Num() < 2)
	{
		return;
	}
	const float Hour = GetShownHour();
	const FEwigfelsSkyKey* A = nullptr;
	const FEwigfelsSkyKey* B = nullptr;
	float T = 0.f;
	Data.Around(Hour, A, B, T);
	auto Mix = [T](float X, float Y) { return FMath::Lerp(X, Y, T); };
	auto MixOpt = [&](const TOptional<float>& X, const TOptional<float>& Y, float Map) { return FMath::Lerp(X.Get(Map), Y.Get(Map), T); };
	const bool bNight = Data.IsNight(Hour);

	if (Sun.IsValid())
	{
		UDirectionalLightComponent* C = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
		C->SetIntensity(MapSun * (Mix(A->Sun, B->Sun) * Now.Sun + Flash * (bNight ? 0.25f : 0.5f)));
		C->SetTemperature(bNight ? Data.NightKelvin : MixOpt(A->Kelvin, B->Kelvin, MapKelvin));
		// Sonne und Mond wandern 15 Grad je Stunde; der Mond steht um Mitternacht dort, wo die Karte ihr Abendlicht hat
		const float Since = bNight ? FMath::Fmod(Hour + 12.f, 24.f) - 12.f : Hour - Data.MapHour;
		const float Pitch = bNight ? Data.NightPitch : MixOpt(A->Pitch, B->Pitch, MapSunRotation.Pitch);
		// Jede Drehung rechnet alle Schatten neu: darum in kleinen Schritten, die man nicht sieht
		const FRotator Aim(Pitch, MapSunRotation.Yaw + Since * (bNight ? 6.f : 15.f), 0.f);
		if (FMath::RadiansToDegrees(FMath::Acos(FMath::Min(1.0, Aim.Vector() | Sun->GetActorForwardVector()))) > SunStep)
		{
			Sun->SetActorRotation(Aim);
		}
	}
	if (SkyLight.IsValid())
	{
		SkyLight->GetLightComponent()->SetIntensity(MapSky * Mix(A->Sky, B->Sky) * Now.Sky);
	}
	if (Fog.IsValid())
	{
		Fog->GetComponent()->SetFogDensity(MapFog * Mix(A->Fog, B->Fog) * Now.Fog);
		// Unter dichten Wolken ist auch der Dunst grau statt hell
		FLinearColor Haze = FMath::Lerp(A->FogColor.Get(MapFogColor), B->FogColor.Get(MapFogColor), T);
		if (bMapMood) { Haze *= MapFogColor * (1.f / 0.6f); } // Wälder mit eigener Stimmung färben den Dunst der Tageszeit ein; 0.6 = heller Dunst am Tag
		Fog->GetComponent()->SetFogInscatteringColor(FMath::Lerp(Haze, FLinearColor(FVector(Haze.GetLuminance() * 0.5f)), Now.Clouds * 0.8f));
	}
	if (Post.IsValid())
	{
		FPostProcessSettings& S = Post->Settings;
		S.AutoExposureMinBrightness = MixOpt(A->ExpMin, B->ExpMin, MapExpMin);
		S.AutoExposureMaxBrightness = MixOpt(A->ExpMax, B->ExpMax, MapExpMax);
		S.AutoExposureBias = MixOpt(A->Bias, B->Bias, MapBias) + Now.Bias;
		S.WhiteTemp = MixOpt(A->White, B->White, MapWhite);
		const float Sat = MapSaturation * Mix(A->Saturation, B->Saturation) * Now.Saturation;
		S.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f);
	}
	if (CloudMaterial)
	{
		CloudMaterial->SetScalarParameterValue(CloudCoverage, FMath::Lerp(MapCoverage, 0.45f, Now.Clouds));
		CloudMaterial->SetScalarParameterValue(CloudDensity, FMath::Lerp(MapDensity, 0.03f, Now.Clouds));
	}
	// Bei Regen gehen die Laternen auch am Tag an
	const float Lamp = FMath::Max(Mix(A->Lamps, B->Lamps), 1.6f * (1.f - Now.Sun));
	for (const FLamp& L : Lamps)
	{
		if (APointLight* Light = L.Light.Get())
		{
			Light->GetLightComponent()->SetIntensity(FMath::Min(L.Intensity * Lamp, FMath::Max(L.Intensity, LampMax)));
			Light->GetLightComponent()->SetVisibility(Lamp > 0.02f);
		}
	}
	if (WeatherParams)
	{
		UMaterialParameterCollectionInstance* P = GetWorld()->GetParameterCollectionInstance(WeatherParams);
		P->SetScalarParameterValue(TEXT("Wetness"), Now.Wet);
		P->SetScalarParameterValue(TEXT("Puddles"), Now.Puddles);
		P->SetScalarParameterValue(TEXT("WindStrength"), Now.Wind);
		P->SetScalarParameterValue(TEXT("Lightning"), Flash);
	}
}

void AEwigfelsSky::UpdateRain()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const bool bShow = !bHeld && Now.Rain > 0.3f && Rain->GetStaticMesh() && PC && PC->IsLocalController() && PC->PlayerCameraManager;
	Rain->SetVisibility(bShow);
	if (!bShow)
	{
		RainCell = FIntVector(MAX_int32);
		return;
	}
	const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
	const FIntVector Cell(FMath::FloorToInt32(Eye.X / RainCellSize), FMath::FloorToInt32(Eye.Y / RainCellSize), FMath::FloorToInt32(Eye.Z / 300.f));
	if (Cell == RainCell)
	{
		return;
	}
	RainCell = Cell;
	// Zellen rund um die Kamera, aber nicht unter Dächern
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsRain), false);
	TArray<FTransform> Cells;
	for (int32 X = -RainRange; X <= RainRange; ++X)
	{
		for (int32 Y = -RainRange; Y <= RainRange; ++Y)
		{
			const FVector At((Cell.X + X + 0.5f) * RainCellSize, (Cell.Y + Y + 0.5f) * RainCellSize, Cell.Z * 300.f - 350.f);
			bool bOpen = true;
			for (const FVector2D& Corner : { FVector2D(0, 0), FVector2D(280, 280), FVector2D(-280, 280), FVector2D(280, -280), FVector2D(-280, -280) })
			{
				const FVector From = At + FVector(Corner.X, Corner.Y, 1000.f);
				if (GetWorld()->LineTraceTestByObjectType(From, From + FVector(0.f, 0.f, 6000.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params)
					|| GetWorld()->LineTraceTestByObjectType(At + FVector(Corner.X, Corner.Y, 550.f), From, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
				{
					bOpen = false;
					break;
				}
			}
			if (bOpen)
			{
				Cells.Add(FTransform(FRotator(4.f, ((Cell.X + X + Cell.Y + Y) & 3) * 90.f, 0.f), At));
			}
		}
	}
	Rain->ClearInstances();
	Rain->AddInstances(Cells, false, true);
}

// ---------------------------------------------------------------------------
// Konsole

namespace
{
	FAutoConsoleCommandWithWorldAndArgs GSkyHour(TEXT("Ewigfels.Himmel.Uhr"), TEXT("Uhrzeit setzen: 0–24"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AEwigfelsSky* Sky = Args.Num() > 0 ? AEwigfelsSky::Find(World) : nullptr) { Sky->SetHour(FCString::Atof(*Args[0])); }
		}));

	FAutoConsoleCommandWithWorldAndArgs GSkyWeather(TEXT("Ewigfels.Himmel.Wetter"), TEXT("Wetter setzen: klar, nebel, regen, gewitter"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AEwigfelsSky* Sky = Args.Num() > 0 ? AEwigfelsSky::Find(World) : nullptr) { Sky->SetWeather(FName(*Args[0])); }
		}));

#if !UE_BUILD_SHIPPING
	/** Alle Tageszeiten und Wetter nacheinander, je ein Bild nach Saved/Screenshots/Himmel. */
	FAutoConsoleCommandWithWorldAndArgs GSkyTest(TEXT("Ewigfels.Test.Himmel"), TEXT("Tageszeiten und Wetter durchgehen, Bilder nach Saved/Screenshots/Himmel [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			struct FStep { float Hour; const TCHAR* Weather; };
			static const FStep Steps[] = { { 17.5f, TEXT("klar") }, { 19.f, TEXT("klar") }, { 19.9f, TEXT("klar") }, { 23.f, TEXT("klar") }, { 5.9f, TEXT("klar") }, { 7.f, TEXT("klar") },
				{ 9.f, TEXT("klar") }, { 13.f, TEXT("klar") }, { 9.f, TEXT("nebel") }, { 13.f, TEXT("regen") }, { 23.f, TEXT("regen") }, { 18.5f, TEXT("gewitter") } };
			const bool bQuit = Args.Contains(TEXT("quit"));
			// Freier Blick ohne Kämpfe; Ort wahlweise als x= y= z= yaw= pitch=
			FVector At(-3000.f, -2400.f, 700.f);
			FRotator Look(2.f, 18.f, 0.f);
			for (const FString& Arg : Args)
			{
				FParse::Value(*Arg, TEXT("x="), At.X);
				FParse::Value(*Arg, TEXT("y="), At.Y);
				FParse::Value(*Arg, TEXT("z="), At.Z);
				FParse::Value(*Arg, TEXT("yaw="), Look.Yaw);
				FParse::Value(*Arg, TEXT("pitch="), Look.Pitch);
			}
			for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It) { It->SetPaused(true); }
			ACameraActor* Camera = World->SpawnActor<ACameraActor>(At, Look);
			Camera->GetCameraComponent()->SetFieldOfView(78.f);
			Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
			FTimerHandle View;
			World->GetTimerManager().SetTimer(View, FTimerDelegate::CreateLambda([WeakCamera = MakeWeakObjectPtr(Camera), World]()
			{
				APlayerController* PC = World->GetFirstPlayerController();
				if (PC && WeakCamera.IsValid())
				{
					if (PC->GetPawn()) { PC->GetPawn()->SetActorHiddenInGame(true); }
					PC->SetViewTarget(WeakCamera.Get());
				}
			}), 0.5f, true);
			TSharedRef<int32> Index = MakeShared<int32>(0);
			TSharedRef<FTimerHandle> Handle = MakeShared<FTimerHandle>();
			TWeakObjectPtr<UWorld> Weak(World);
			World->GetTimerManager().SetTimer(*Handle, FTimerDelegate::CreateLambda([Weak, Index, Handle, bQuit]()
			{
				AEwigfelsSky* Sky = AEwigfelsSky::Find(Weak.Get());
				const int32 Half = (*Index)++;
				const int32 i = Half / 2;
				if (!Sky || i >= UE_ARRAY_COUNT(Steps))
				{
					UE_LOG(LogEwigfels, Display, TEXT("[Himmel-Test] fertig"));
					FTimerHandle Copy = *Handle;
					if (Weak.IsValid()) { Weak->GetTimerManager().ClearTimer(Copy); }
					if (bQuit) { FPlatformMisc::RequestExit(false); }
					return;
				}
				if (Half % 2 == 0)
				{
					Sky->SetHour(Steps[i].Hour);
					Sky->SetWeather(Steps[i].Weather, true);
				}
				else
				{
					const FString Name = FString::Printf(TEXT("%02d_%s_%s.png"), i, *FString::SanitizeFloat(Steps[i].Hour), Steps[i].Weather);
					FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Himmel") / Name, false, false);
					UE_LOG(LogEwigfels, Display, TEXT("[Himmel-Test] %s Uhr=%.2f"), *Name, Sky->GetHour());
				}
			}), 4.f, true, 8.f);
		}));
#endif
}

// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Settings/EwigfelsSettings.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"

namespace
{
	UGameUserSettings* EngineSettings()
	{
		return GEngine ? GEngine->GetGameUserSettings() : nullptr;
	}

	void Store(UGameUserSettings* G)
	{
		G->ApplyNonResolutionSettings();
		G->SaveSettings();
	}
}

int32 UEwigfelsSettings::GetQuality()
{
	const UGameUserSettings* G = EngineSettings();
	// Ohne die Auflösung, sonst gälte jede eigene Auflösung als „gemischt“
	return G ? FMath::Clamp(G->ScalabilityQuality.GetMinQualityLevel(), 0, 3) : 3;
}

void UEwigfelsSettings::SetQuality(int32 Level)
{
	if (UGameUserSettings* G = EngineSettings())
	{
		// Die Stufe soll nicht nebenbei die Auflösung verstellen
		const float Resolution = G->ScalabilityQuality.ResolutionQuality;
		G->SetOverallScalabilityLevel(Level);
		G->ScalabilityQuality.ResolutionQuality = Resolution;
		Store(G);
	}
}

int32 UEwigfelsSettings::GetFrameLimit()
{
	const UGameUserSettings* G = EngineSettings();
	return G ? FMath::RoundToInt32(G->GetFrameRateLimit()) : 0;
}

void UEwigfelsSettings::SetFrameLimit(int32 Limit)
{
	if (UGameUserSettings* G = EngineSettings())
	{
		G->SetFrameRateLimit(Limit);
		Store(G);
	}
}

bool UEwigfelsSettings::IsVSync()
{
	const UGameUserSettings* G = EngineSettings();
	return G && G->IsVSyncEnabled();
}

void UEwigfelsSettings::SetVSync(bool bOn)
{
	if (UGameUserSettings* G = EngineSettings())
	{
		G->SetVSyncEnabled(bOn);
		Store(G);
	}
}

void UEwigfelsSettings::ApplyMotionBlur() const
{
	if (IConsoleVariable* Amount = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MotionBlur.Amount")))
	{
		Amount->Set(bMotionBlur ? -1.f : 0.f, ECVF_SetByGameSetting); // -1 = Wert aus der Karte
	}
}

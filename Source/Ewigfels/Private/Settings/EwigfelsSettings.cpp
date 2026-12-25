// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Settings/EwigfelsSettings.h"
#include "Engine/Engine.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Rendering/SlateRenderer.h"

#define LOCTEXT_NAMESPACE "EwigfelsKeys"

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

void UEwigfelsSettings::ApplyColorVision() const
{
	if (FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())
	{
		FSlateApplication::Get().GetRenderer()->SetColorVisionDeficiencyType(static_cast<EColorVisionDeficiency>(FMath::Clamp(ColorVision, 0, 3)),
			FMath::RoundToInt32(ColorVisionStrength * 10.f), true, false);
	}
}

TArray<FEwigfelsKeySlot> UEwigfelsSettings::KeySlots()
{
	return {
		{ TEXT("Forward"), LOCTEXT("Forward", "Vorwärts"), EKeys::W },
		{ TEXT("Backward"), LOCTEXT("Backward", "Rückwärts"), EKeys::S },
		{ TEXT("Left"), LOCTEXT("Left", "Nach links"), EKeys::A },
		{ TEXT("Right"), LOCTEXT("Right", "Nach rechts"), EKeys::D },
		{ TEXT("Jump"), LOCTEXT("Jump", "Springen"), EKeys::SpaceBar },
		{ TEXT("Sprint"), LOCTEXT("Sprint", "Rennen"), EKeys::LeftShift },
		{ TEXT("Dodge"), LOCTEXT("Dodge", "Ausweichen"), EKeys::C },
		{ TEXT("Cast"), LOCTEXT("Cast", "Zaubern"), EKeys::LeftMouseButton },
		{ TEXT("Shield"), LOCTEXT("Shield", "Schild"), EKeys::RightMouseButton },
		{ TEXT("Finisher"), LOCTEXT("Finisher", "Finisher"), EKeys::G },
		{ TEXT("LockOn"), LOCTEXT("LockOn", "Ziel festhalten"), EKeys::Tab },
		{ TEXT("Interact"), LOCTEXT("Interact", "Ansprechen und benutzen"), EKeys::E },
		{ TEXT("Book"), LOCTEXT("Book", "Zauberbuch"), EKeys::B },
		{ TEXT("Journal"), LOCTEXT("Journal", "Reisebuch"), EKeys::J },
		{ TEXT("Map"), LOCTEXT("Map", "Karte"), EKeys::M },
		{ TEXT("Bag"), LOCTEXT("Bag", "Tasche"), EKeys::I },
		{ TEXT("Help"), LOCTEXT("Help", "Hilfe"), EKeys::H },
	};
}

FKey UEwigfelsSettings::KeyFor(FName Id) const
{
	if (const FKey* Own = Keys.Find(Id); Own && Own->IsValid())
	{
		return *Own;
	}
	const TArray<FEwigfelsKeySlot> Slots = KeySlots();
	const FEwigfelsKeySlot* Slot = Slots.FindByPredicate([Id](const FEwigfelsKeySlot& S) { return S.Id == Id; });
	check(Slot); // Tippfehler im Code
	return Slot->Default;
}

bool UEwigfelsSettings::SetKey(FName Id, const FKey& Key)
{
	static const TSet<FKey> Fixed = { EKeys::Escape, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six,
		EKeys::F1, EKeys::F2, EKeys::F3, EKeys::F4, EKeys::LeftAlt, EKeys::MiddleMouseButton, EKeys::LeftCommand, EKeys::RightCommand };
	if (!Key.IsValid() || Key.IsGamepadKey() || Key.IsAnalog() || Key.IsTouch() || Fixed.Contains(Key))
	{
		return false;
	}
	const FKey Old = KeyFor(Id);
	for (const FEwigfelsKeySlot& Slot : KeySlots())
	{
		if (Slot.Id != Id && KeyFor(Slot.Id) == Key)
		{
			Keys.Add(Slot.Id, Old);
		}
	}
	Keys.Add(Id, Key);
	return true;
}

FText UEwigfelsSettings::KeyLabel(const FKey& Key)
{
	if (Key == EKeys::SpaceBar) { return LOCTEXT("KeySpace", "Leertaste"); }
	if (Key == EKeys::LeftShift) { return LOCTEXT("KeyShift", "Shift"); }
	if (Key == EKeys::LeftControl) { return LOCTEXT("KeyCtrl", "Strg"); }
	if (Key == EKeys::LeftMouseButton) { return LOCTEXT("KeyMouseL", "L-Maus"); }
	if (Key == EKeys::RightMouseButton) { return LOCTEXT("KeyMouseR", "R-Maus"); }
	if (Key == EKeys::ThumbMouseButton) { return LOCTEXT("KeyMouse4", "Maus 4"); }
	if (Key == EKeys::ThumbMouseButton2) { return LOCTEXT("KeyMouse5", "Maus 5"); }
	return Key.GetDisplayName(false);
}

#undef LOCTEXT_NAMESPACE

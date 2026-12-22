// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "EwigfelsLanguage.h"
#include "Ewigfels.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "HAL/IConsoleManager.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "Internationalization/PolyglotTextData.h"
#include "Internationalization/TextLocalizationManager.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Misc/SecureHash.h"

namespace
{
	const TCHAR* NativeLang = TEXT("de");
	const TCHAR* DataNamespace = TEXT("EwigfelsData");

	/** "en", "en-US", "EN" → "en"; alles andere → "de". */
	FString Normalize(const FString& Lang)
	{
		return Lang.StartsWith(TEXT("en"), ESearchCase::IgnoreCase) ? FString(TEXT("en")) : FString(NativeLang);
	}

	FAutoConsoleCommand GLanguageCmd(
		TEXT("Ewigfels.Language"),
		TEXT("Spielsprache: Ewigfels.Language en | de (ohne Wert: aktuelle Sprache anzeigen)"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			if (Args.Num() > 0)
			{
				EwigfelsLanguage::Set(Args[0]);
			}
			UE_LOG(LogEwigfels, Display, TEXT("Spielsprache: %s"), *EwigfelsLanguage::Get());
		}));
}

FString EwigfelsLanguage::Get()
{
#if WITH_EDITOR
	if (GIsEditor)
	{
		// Editor: Spieltexte sind Deutsch (Ausgangssprache), außer die Vorschau-Spielsprache ist an.
		// Die Editor-Sprache (oft Englisch) zählt nicht.
		FTextLocalizationManager& Loc = FTextLocalizationManager::Get();
		return Loc.IsGameLocalizationPreviewEnabled() ? Normalize(Loc.GetConfiguredGameLocalizationPreviewLanguage()) : FString(NativeLang);
	}
#endif
	return Normalize(FInternationalization::Get().GetCurrentLanguage()->GetTwoLetterISOLanguageName());
}

bool EwigfelsLanguage::Set(const FString& InLang, bool bSave)
{
	const FString Lang = Normalize(InLang);
#if WITH_EDITOR
	if (GIsEditor)
	{
		// Editor-Oberfläche bleibt, nur die Spieltexte wechseln (wie „Vorschau-Spielsprache“).
		if (Lang == NativeLang)
		{
			FTextLocalizationManager::Get().DisableGameLocalizationPreview();
		}
		else
		{
			FTextLocalizationManager::Get().EnableGameLocalizationPreview(Lang);
		}
		return true;
	}
#endif
	if (!FInternationalization::Get().SetCurrentCulture(Lang))
	{
		UE_LOG(LogEwigfels, Warning, TEXT("Sprache '%s' nicht verfügbar"), *Lang);
		return false;
	}
	if (bSave && GConfig)
	{
		// Gleicher Eintrag, den die Engine beim Start liest
		GConfig->SetString(TEXT("Internationalization"), TEXT("Culture"), *Lang, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
	return true;
}

void EwigfelsLanguage::ApplyStartup()
{
	FString FromCmd;
	if (FParse::Value(FCommandLine::Get(), TEXT("EwigfelsLanguage="), FromCmd) && !FromCmd.IsEmpty())
	{
		Set(FromCmd, false);
		return;
	}
	if (GIsEditor || !GConfig)
	{
		return;
	}
	FString Saved;
	const bool bHasChoice = GConfig->GetString(TEXT("Internationalization"), TEXT("Culture"), Saved, GGameUserSettingsIni) && !Saved.IsEmpty();
	// Sprache des Betriebssystems, nicht die aktuelle: ohne fertige de-Übersetzungsdatei fiele die Engine sonst auf Englisch
	const FString System = FInternationalization::Get().GetDefaultLanguage()->GetTwoLetterISOLanguageName();
	if (!bHasChoice && System.Equals(TEXT("de"), ESearchCase::IgnoreCase))
	{
		Set(TEXT("de"), false);
	}
	else if (!bHasChoice && !System.Equals(TEXT("de"), ESearchCase::IgnoreCase) && !System.Equals(TEXT("en"), ESearchCase::IgnoreCase))
	{
		// Französisch, Spanisch … → Englisch statt Deutsch (nicht speichern, Spieler wählt selbst)
		Set(TEXT("en"), false);
	}
}

FText EwigfelsLanguage::TextFromJson(const TSharedPtr<FJsonValue>& Value)
{
	if (!Value.IsValid())
	{
		return FText::GetEmpty();
	}
	FString Plain;
	if (Value->TryGetString(Plain))
	{
		return FText::FromString(Plain);
	}
	const TSharedPtr<FJsonObject>* LocObj = nullptr;
	if (!Value->TryGetObject(LocObj) || !LocObj)
	{
		return FText::GetEmpty();
	}
	FString De, En;
	(*LocObj)->TryGetStringField(TEXT("de"), De);
	(*LocObj)->TryGetStringField(TEXT("en"), En);
	if (De.IsEmpty() || En.IsEmpty())
	{
		return FText::FromString(De.IsEmpty() ? En : De);
	}
	// Schlüssel aus beiden Texten: gleiche Paare teilen sich einen Eintrag, Neuladen überschreibt ihn.
	const FString Key = FMD5::HashAnsiString(*(De + TEXT("\x1F") + En));
	FPolyglotTextData Data(ELocalizedTextSourceCategory::Game, DataNamespace, Key, De, NativeLang);
	Data.AddLocalizedString(TEXT("en"), En);
	FTextLocalizationManager::Get().RegisterPolyglotTextData(Data);
	return Data.GetText();
}

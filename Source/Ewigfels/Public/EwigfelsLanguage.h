// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"

class FJsonValue;

/**
 * Spielsprache Deutsch/Englisch. EINE Quelle: die UE-Kultur (gilt für LOCTEXT, SUDS-Dialoge und JSON-Daten).
 * Umschalten: Konsole "Ewigfels.Language en", Startparameter -EwigfelsLanguage=en (oder -culture=en), später Optionsmenü.
 * Doku: docs/LOCALIZATION.md
 */
namespace EwigfelsLanguage
{
	/** Aktuelle Spielsprache: "de" oder "en" (alles andere zählt als Deutsch). */
	EWIGFELS_API FString Get();

	/**
	 * Sprache wechseln, wirkt sofort auf alle Texte (auch schon geladene JSON-Texte).
	 * Im Spiel: setzt die Kultur, bSave = in GameUserSettings merken. Im Editor (PIE): nur Spielsprachen-Vorschau.
	 */
	EWIGFELS_API bool Set(const FString& Lang, bool bSave = true);

	/** Beim Modulstart: Startparameter anwenden; erster Start ohne gespeicherte Wahl und fremde Systemsprache → Englisch. */
	void ApplyStartup();

	/**
	 * JSON-Text → FText. Erlaubt "Text" (unübersetzt) oder {"de": "…", "en": "…"}.
	 * Mit beiden Sprachen entsteht ein Polyglot-Text, der beim Sprachwechsel von selbst umschaltet.
	 * Fehlt "en", bleibt Deutsch (Lücken zeigt Scripts/Tools/lokalisierung.py check).
	 */
	EWIGFELS_API FText TextFromJson(const TSharedPtr<FJsonValue>& Value);
}

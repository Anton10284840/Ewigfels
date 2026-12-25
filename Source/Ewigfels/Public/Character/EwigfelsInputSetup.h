// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "EwigfelsInputSetup.generated.h"

class UInputAction;
class UInputMappingContext;

/**
 * Steuerung nach GDD §8, in C++ gebaut (keine Input-Assets nötig, sofort spielbar).
 * Später durch Assets ersetzbar: In der Figur DefaultMappingContext setzen, dann wird dieses hier nicht benutzt.
 * Controller und Maus/Tastatur sind gleichwertig:
 *   4 Zauber-Sets à 4 Plätze. Tastatur: 1–4 wirken, F1–F4 bzw. Mausrad = Set wechseln.
 *   Controller: RB halten + Y/B/A/X = Platz 1–4, Steuerkreuz oben/rechts/unten/links = Set 1–4.
 *   Zauberbuch (B / Menü): alle 4 Sets aus allen gelernten Weisen belegen.
 */
UCLASS()
class EWIGFELS_API UEwigfelsInputSetup : public UObject
{
	GENERATED_BODY()

public:
	/** Baut alle Aktionen und den Erkundungs-/Kampf-Kontext. */
	static UEwigfelsInputSetup* Create(UObject* Outer);

	/** Nach geänderter Tastenbelegung: alle laufenden Kontexte neu belegen. */
	static void ReloadKeys();

	UPROPERTY() TObjectPtr<UInputMappingContext> Context;

	UPROPERTY() TObjectPtr<UInputAction> Move;
	UPROPERTY() TObjectPtr<UInputAction> Look;
	/** Rechter Stick getrennt von der Maus: Stick = Rate pro Sekunde, Maus = Pixel-Delta. */
	UPROPERTY() TObjectPtr<UInputAction> LookStick;
	UPROPERTY() TObjectPtr<UInputAction> Jump;
	UPROPERTY() TObjectPtr<UInputAction> Sprint;
	UPROPERTY() TObjectPtr<UInputAction> Dodge;
	UPROPERTY() TObjectPtr<UInputAction> CastBasic;
	UPROPERTY() TObjectPtr<UInputAction> Shield;
	UPROPERTY() TObjectPtr<UInputAction> Spell1;
	UPROPERTY() TObjectPtr<UInputAction> Spell2;
	UPROPERTY() TObjectPtr<UInputAction> Spell3;
	UPROPERTY() TObjectPtr<UInputAction> Spell4;
	UPROPERTY() TObjectPtr<UInputAction> Spell5;
	UPROPERTY() TObjectPtr<UInputAction> Spell6;
	/** Set direkt wählen (F1–F4, Steuerkreuz). */
	UPROPERTY() TObjectPtr<UInputAction> Set1;
	UPROPERTY() TObjectPtr<UInputAction> Set2;
	UPROPERTY() TObjectPtr<UInputAction> Set3;
	UPROPERTY() TObjectPtr<UInputAction> Set4;
	/** Mausrad: nächstes/voriges Set. */
	UPROPERTY() TObjectPtr<UInputAction> SetCycle;
	/** Controller: RB halten = Zauber-Ebene (Face-Buttons wirken Platz 1–4 statt Springen/Ausweichen …). */
	UPROPERTY() TObjectPtr<UInputAction> SpellLayer;
	/** Kontext, solange RB gehalten wird: Y/B/A/X → Spell1–4. Priorität über Context. */
	UPROPERTY() TObjectPtr<UInputMappingContext> LayerContext;
	/** Zauberbuch auf/zu (B / Menü-Taste): 4 Sets belegen. */
	UPROPERTY() TObjectPtr<UInputAction> Spellbook;
	UPROPERTY() TObjectPtr<UInputAction> LockOn;
	UPROPERTY() TObjectPtr<UInputAction> SwitchTarget;
	UPROPERTY() TObjectPtr<UInputAction> Interact;
	UPROPERTY() TObjectPtr<UInputAction> ToggleHelp;
	/** Reisebuch: Aufträge (J / View) und Karte (M). */
	UPROPERTY() TObjectPtr<UInputAction> Journal;
	UPROPERTY() TObjectPtr<UInputAction> Map;
	UPROPERTY() TObjectPtr<UInputAction> Bag;
	UPROPERTY() TObjectPtr<UInputAction> Finisher;
	/** Ohne Bindung: schluckt Tasten, die im Game Animation Sample sonst Unsinn auslösen. */
	UPROPERTY() TObjectPtr<UInputAction> Swallow;

	/** Priorität unseres Kontexts: über IMC_Sandbox (0), unter Menüs wie dem Zauberbuch (100). */
	static constexpr int32 ContextPriority = 10;
	static constexpr int32 LayerPriority = 20;

private:
	void MapKeys();
};

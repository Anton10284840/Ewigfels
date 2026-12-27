// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"

class UEwigfelsQuestSubsystem;

/** Wann die Spielfigur eine Weise lernt: ab dieser Etappe, ohne Etappe nach Abschluss der Quest. */
struct EWIGFELS_API FEwigfelsSpellLesson
{
	FName Spell;
	FName Quest;
	FName Stage;
	/** Wer sie zeigt, für die Einblendung. */
	FText Who;
};

/**
 * Lernplan der Zauber (Content/Data/World/Zauber_Lernen.json). Was die Figur kann, steht nicht im Spielstand,
 * sondern folgt aus dem Stand der Quests: gilt darum auch für alte Spielstände.
 */
namespace EwigfelsSpellLessons
{
	EWIGFELS_API bool Parse(const FString& Json, TArray<FEwigfelsSpellLesson>& Out, FString& OutError);
	EWIGFELS_API const TArray<FEwigfelsSpellLesson>& All();

	/** Läuft die Geschichte? Sonst (Übungshof, Werkzeug-Läufe) sind alle Weisen frei. */
	EWIGFELS_API bool IsStory(const UEwigfelsQuestSubsystem& Quests);

	EWIGFELS_API bool IsLearned(const FEwigfelsSpellLesson& Lesson, const UEwigfelsQuestSubsystem& Quests);
}

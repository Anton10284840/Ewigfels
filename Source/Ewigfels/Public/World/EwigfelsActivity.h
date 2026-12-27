// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "UObject/SoftObjectPath.h"

/** Was Leute tun können (Content/Data/World/Taetigkeiten.json): Bewegung und Werkzeug in der Hand. */
struct EWIGFELS_API FEwigfelsActivity
{
	FName Id;
	/** Standard: /Game/Animations/Leute/A_Leute_<Id>. Fehlt der Clip, steht die Figur ruhig da. */
	FSoftObjectPath Clip;
	/** false = einmal abspielen (winken), sonst in Schleife. */
	bool bLoop = true;
	/** Werkzeug, Ursprung = Griff. Leer = freie Hände. */
	FSoftObjectPath Tool;
	FName Socket = TEXT("hand_r");

	/** Kein Clip, sondern: geht ins Haus und ist weg, bis die Tageszeit der Aufgabe vorbei ist. */
	static const FName Home;

	static bool Parse(const FString& Json, TMap<FName, FEwigfelsActivity>& Out, FString& OutError);
	static const FEwigfelsActivity* Find(FName Id);
};

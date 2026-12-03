// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"

/**
 * Neuer Zauber-Look: Effekt-Materialien ganz ohne fremde Texturen (/Game/VFX/Neu/Materials/M_EwFx_*).
 * Alle Formen (Glühen, Funken, Strahl, Rauch, Hitzeflimmern, Hex-Rune, Brandfleck) entstehen rechnerisch im Shader.
 * Konsolenbefehl: Ewigfels.FX.Materialien
 */
namespace EwigfelsFxMaterials
{
	/** Baut alle M_EwFx_*. Rückgabe: Anzahl ohne Fehler. */
	int32 BuildAll();

	/** Objektpfad /Game/VFX/Neu/Materials/<Name>.<Name>. */
	FString Path(const TCHAR* Name);

	/** true, wenn alle Materialien schon da sind. */
	bool AllExist();
}

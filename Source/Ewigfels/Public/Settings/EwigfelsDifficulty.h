// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"

/**
 * Eine Schwierigkeitsstufe aus Content/Data/World/Schwierigkeit.json, alles Faktoren auf die Normalwerte.
 * Gewählt wird in den Einstellungen; gerechnet wird auf dem Server, im Koop zählt also die Stufe des Gastgebers.
 */
struct EWIGFELS_API FEwigfelsDifficulty
{
	/** Kürzer holt auch auf der höchsten Stufe niemand aus (außer der Angriff ist schon von sich aus kürzer). */
	static constexpr float MinWarning = 0.4f;

	FName Id = TEXT("Normal");
	float EnemyDamage = 1.f;
	float EnemyHealth = 1.f;
	float BossHealth = 1.f;
	float Warning = 1.f;
	float BossWarning = 1.f;
	float Pause = 1.f;
	float Parry = 1.f;
	int32 MeleeAttackers = 2;
	/** Bosse bekommen in ihren Phasen zusätzlich master_spell. */
	bool bMasterSpells = false;

	/** Aktuelle Stufe samt Einzeloptionen (Gegnerschaden, Konterzeit). Automatiktests laufen immer auf Normal. */
	static FEwigfelsDifficulty Get();

	static const TArray<FEwigfelsDifficulty>& GetLevels();
	static bool Parse(const FString& Json, TArray<FEwigfelsDifficulty>& Out, FString& OutError);

	float HealthFor(float Base, bool bBoss) const { return Base * (bBoss ? BossHealth : EnemyHealth); }
	float WarningFor(float CastTime, bool bBoss) const;
};

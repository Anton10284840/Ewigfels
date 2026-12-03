// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "EwigfelsComboComponent.generated.h"

/**
 * Kombo-Zähler + Finisher-Leiste des Spielers. Jeder Treffer auf einen Gegner zählt hoch, ein eigener Treffer
 * (nicht geblockt) oder ComboWindow Sekunden Pause setzen zurück. Treffer und perfekte Paraden laden die
 * Finisher-Leiste (SegmentCount Segmente), lange Kombos laden schneller.
 * Server-autoritativ, Werte nur an den Besitzer repliziert. Gefüttert von UEwigfelsCombatComponent::ApplyDamage.
 */
UCLASS(ClassGroup = (Ewigfels), meta = (BlueprintSpawnableComponent))
class EWIGFELS_API UEwigfelsComboComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsComboComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static constexpr int32 SegmentCount = 3;
	static constexpr float SegmentSize = 100.f;

	/** Server: eigener Angriff hat einen Gegner getroffen. */
	void RegisterHit(EEwigfelsHitResult Result, bool bSilent);

	/** Server: perfekte Parade (Reinklang). */
	void RegisterParry();

	/** Server: selbst getroffen → Kombo bricht ab. */
	void BreakCombo();

	/** Server: volle Segmente verbrauchen (Finisher). false, wenn nicht genug da. */
	bool TrySpendSegments(int32 Count);

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combo")
	int32 GetComboCount() const { return ComboCount; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combo")
	float GetFinisherEnergy() const { return FinisherEnergy; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combo")
	int32 GetFullSegments() const { return FMath::FloorToInt(FinisherEnergy / SegmentSize); }

	/** Faktor für Ladung und Anzeige: 1 / 1.5 / 2 / 3 ab 10 / 25 / 50 Treffern. */
	static float GetComboMultiplier(int32 Count);

	/** Nur Anzeige (Besitzer): Echtzeit des letzten Zählerwechsels und ob er gerade gebrochen wurde. */
	double GetLastChangeTime() const { return LastChangeTime; }
	int32 GetLastBrokenCount() const { return LastBrokenCount; }
	float GetComboWindow() const { return ComboWindow; }

	/** Pause ohne Treffer, nach der die Kombo endet (Sekunden). */
	UPROPERTY(EditAnywhere, Category = "Ewigfels|Combo")
	float ComboWindow = 3.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Combo")
	float EnergyPerHit = 5.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Combo")
	float EnergyPerKill = 15.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Combo")
	float EnergyPerParry = 25.f;

private:
	void AddEnergy(float Amount);
	void SetCount(int32 NewCount);
	void ComboTimedOut();

	UFUNCTION()
	void OnRep_ComboCount(int32 OldCount);

	UPROPERTY(ReplicatedUsing = OnRep_ComboCount)
	int32 ComboCount = 0;

	UPROPERTY(Replicated)
	float FinisherEnergy = 0.f;

	FTimerHandle WindowTimer;
	double LastChangeTime = -100.0;
	int32 LastBrokenCount = 0;
};

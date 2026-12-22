// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EwigfelsBossComponent.generated.h"

class AEwigfelsEnemy;
struct FEwigfelsBossPhase;
struct FEwigfelsCreatureDef;
struct FEwigfelsSummon;

/**
 * Kampfphasen, Aufgeben, gerufene Helfer und Platzen in Brut. Werte: phases, surrender, on_death_spawn in Content/Data/Creatures.
 * Sitzt auf jedem Gegner, tickt nur auf dem Server und nur, wenn der Typ etwas davon hat.
 */
UCLASS(ClassGroup = (Ewigfels))
class EWIGFELS_API UEwigfelsBossComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsBossComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Laufende Phase, nullptr = Startwerte. */
	const FEwigfelsBossPhase* GetPhase() const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	int32 GetPhaseIndex() const { return PhaseIndex; }

	/** Hat aufgegeben: kniet, ist neutral, zählt als besiegt. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	bool HasSurrendered() const { return bSurrendered; }

	/** Gibt sofort auf (auch für Missionen). Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|AI")
	void Surrender();

	/** Reine Rechenfunktion (getestet): Index der Phase, die bei diesem Lebensanteil auf Current folgt (oder Current). */
	static int32 NextPhase(const TArray<FEwigfelsBossPhase>& Phases, int32 Current, float HealthFraction);

	/** Reine Rechenfunktion (getestet): Lebensanteil, unter den Treffer in Phase Current nicht führen (0 = darf sterben). */
	static float FloorFraction(const FEwigfelsCreatureDef& Def, int32 Current);

protected:
	UFUNCTION()
	void OnRep_Phase();

	UFUNCTION()
	void OnRep_Surrendered();

	UFUNCTION()
	void HandleDied(AActor* Killer);

private:
	AEwigfelsEnemy* GetEnemy() const;
	void EnterPhase(int32 NewIndex);
	void UpdateFloor();
	void Summon(const FEwigfelsSummon& What);
	/** Gebundene Helfer (Marionetten) fallen mit ihrem Meister. */
	void ReleaseBoundMinions();
	/** Kurze Einblendung für alle lokalen Spieler in der Nähe. */
	void Announce(const FText& Text, const FLinearColor& Color, float Seconds) const;

	UPROPERTY(ReplicatedUsing = OnRep_Phase)
	int32 PhaseIndex = INDEX_NONE;

	UPROPERTY(ReplicatedUsing = OnRep_Surrendered)
	bool bSurrendered = false;

	/** Nur Server: Würfel für surrender.chance. */
	bool bMaySurrender = false;
	TArray<TWeakObjectPtr<AEwigfelsEnemy>> BoundMinions;
};

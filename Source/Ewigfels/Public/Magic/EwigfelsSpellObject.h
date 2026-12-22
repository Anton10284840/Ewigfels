// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "EwigfelsSpellObject.generated.h"

class UBoxComponent;
class UCapsuleComponent;
class UEwigfelsCombatComponent;

/**
 * Was ein Siegel mit delivery "object" in die Welt stellt: Lichtwand, Bannkreis, Nebel, Geräusch, Lichtbild.
 * Spielregeln nur auf dem Server, Optik baut jede Maschine selbst aus der replizierten SpellId. Helfer (helper) sind Gegner-Actors
 * auf der eigenen Seite (AEwigfelsEnemy::SpawnHelper).
 */
UCLASS()
class EWIGFELS_API AEwigfelsSpellObject : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsSpellObject();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Stellt das Objekt der Weise bei Point (Boden) auf. Je Zaubernde und Weise gibt es nur eins. Nur Server. */
	static void Place(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Point);

	/** Kombos mit Glut: Nebel verdampft und blendet, die Lichtwand wird zur Feuerwand. Nur Server. */
	static void HandleSpell(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& AimPoint);

	/** Liegt Nebel zwischen From und To? Aus nächster Nähe sieht man sich trotzdem. */
	static bool IsInMist(const UWorld* World, const FVector& From, const FVector& To);

	/** Nächstes feindliches Lichtbild in Reichweite. */
	static AActor* FindDouble(const AActor* Seeker, float MaxDistance);

	/** Nächstes Geräusch in Hörweite. */
	static bool FindLure(const AActor* Listener, FVector& OutPoint);

	EEwigfelsSpellObject GetKind() const;

protected:
	UPROPERTY(ReplicatedUsing = OnRep_SpellId)
	FName SpellId;

	UPROPERTY(ReplicatedUsing = OnRep_Burning)
	bool bBurning = false;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|Magic")
	TObjectPtr<UBoxComponent> Barrier;

	/** Nur beim Lichtbild an: fängt Treffer ab. */
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|Magic")
	TObjectPtr<UCapsuleComponent> Figure;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|Magic")
	TObjectPtr<UEwigfelsCombatComponent> Combat;

	UFUNCTION()
	void OnRep_SpellId();

	UFUNCTION()
	void OnRep_Burning();

	UFUNCTION()
	void HandleDied(AActor* Killer);

private:
	const FEwigfelsSpellDef* GetSpell() const;
	void Configure();
	void BuildLook(const FEwigfelsSpellDef& Spell);
	void BuildDouble(const FEwigfelsSpellDef& Spell);
	void PushOut(const FEwigfelsSpellDef& Spell) const;

	bool bConfigured = false;
};

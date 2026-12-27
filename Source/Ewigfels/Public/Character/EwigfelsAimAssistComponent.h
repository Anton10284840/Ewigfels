// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EwigfelsAimAssistComponent.generated.h"

/**
 * Zielhilfe und Kampfkamera, nur beim eigenen Spieler.
 * Kampf: Sobald ein Gegner angreift, dreht die Kamera von selbst zu ihm und bleibt an ihm. Eigenes Umsehen hat Vorrang,
 * wechselt zum Gegner, zu dem man schaut, und nach kurzer Ruhe führt die Kamera wieder. Weglaufen im Sprint gibt sie frei.
 * Sonst:
 *  - Reibung: nahe am Gegner dreht die Kamera langsamer
 *  - Mitgehen: ein Teil der Bewegung des Gegners im Bild wird ausgeglichen
 *  - Sog: beim Umsehen oder Laufen zieht es das Fadenkreuz leicht zum Gegner
 * Stärken: UEwigfelsSettings.
 */
UCLASS(ClassGroup = (Ewigfels))
class EWIGFELS_API UEwigfelsAimAssistComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsAimAssistComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Faktor für die Dreh-Eingabe dieses Bildes (Reibung × Umseh-Tempo). Merkt sich, dass umgesehen wird. */
	float FilterLook(float Value);

	/** Gegner unter dem Fadenkreuz, nullptr = keiner. */
	AActor* GetTarget() const { return Target.Get(); }

	/** Ziel kämpft gegen uns oder ist aufgeschaltet: Kampfkamera, Ring und Balken. */
	bool IsFighting() const { return bFighting && Target.IsValid(); }

	/** Kegel (Grad) für Ziel und Zauber: Controller größer als Maus. */
	float GetConeDeg() const;
	float GetPullConeDeg() const;

	/** Reine Rechenfunktion (getestet): Drehung dieses Bildes in Grad. Nie über das Ziel hinaus. */
	static FVector2D Pull(const FVector2D& Offset, const FVector2D& TargetMotion, float ConeDeg, float Strength, float DeltaTime);

	/** Reine Rechenfunktion (getestet): 1 = frei, kleiner = gebremst. */
	static float Friction(float AngleDeg, float ConeDeg, float Strength);

	/** Reine Rechenfunktion (getestet): gewünschtes Tempo (Grad/s) der Kampfkamera. Ruhig nahe der Mitte, begrenzt bei großen Winkeln. */
	static FVector2D FocusSpeed(const FVector2D& Offset, float DeadZoneDeg);

private:
	void FindTarget(const FVector& ViewLoc, const FRotator& ViewRot, float Now);
	float GetStrength() const;
	bool IsGamepad() const;

	TWeakObjectPtr<AActor> Target;
	/** Richtung zum Ziel im letzten Bild (Gier, Nick), für das Mitgehen. */
	FVector2D LastDirection = FVector2D::ZeroVector;
	float AngleDeg = 180.f;
	float NextSearch = 0.f;
	float LastLookTime = -10.f;
	bool bFighting = false;
	/** Letzter Augenblick mit freier Sicht zum Ziel: eine Säule dazwischen beendet den Blick nicht sofort. */
	float LastSeenTime = -10.f;
	/** Tempo der Kampfkamera, weich an- und auslaufend. */
	FVector2D FocusVelocity = FVector2D::ZeroVector;
};

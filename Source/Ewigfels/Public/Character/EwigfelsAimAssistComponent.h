// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EwigfelsAimAssistComponent.generated.h"

/**
 * Weiche Zielhilfe ohne Aufschaltung, nur beim eigenen Spieler:
 *  - Reibung: nahe am Gegner dreht die Kamera langsamer
 *  - Mitgehen: ein Teil der Bewegung des Gegners im Bild wird ausgeglichen
 *  - Sog: beim Umsehen oder Laufen zieht es das Fadenkreuz leicht zum Gegner
 * Ohne Eingabe bewegt sich die Kamera nie von selbst. Stärke: UEwigfelsSettings.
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

	/** Kegel (Grad) für Ziel und Zauber: Controller größer als Maus. */
	float GetConeDeg() const;
	float GetPullConeDeg() const;

	/** Reine Rechenfunktion (getestet): Drehung dieses Bildes in Grad. Nie über das Ziel hinaus. */
	static FVector2D Pull(const FVector2D& Offset, const FVector2D& TargetMotion, float ConeDeg, float Strength, float DeltaTime);

	/** Reine Rechenfunktion (getestet): 1 = frei, kleiner = gebremst. */
	static float Friction(float AngleDeg, float ConeDeg, float Strength);

private:
	float GetStrength() const;
	bool IsGamepad() const;

	TWeakObjectPtr<AActor> Target;
	/** Richtung zum Ziel im letzten Bild (Gier, Nick), für das Mitgehen. */
	FVector2D LastDirection = FVector2D::ZeroVector;
	float AngleDeg = 180.f;
	float NextSearch = 0.f;
	float LastLookTime = -10.f;
};

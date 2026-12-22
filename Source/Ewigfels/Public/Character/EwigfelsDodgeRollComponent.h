// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EwigfelsDodgeRollComponent.generated.h"

/**
 * Optik der Ausweichrolle. Gibt es eine Roll-Montage (je Richtung), spielt sie die. Sonst rollt der Körper selbst:
 * das Mesh dreht sich einmal um die Hüfte in Laufrichtung und zieht sich dabei zusammen. Bewegung macht der Charakter
 * (Root-Motion-Kraft), dieses Bauteil ist nur Optik und läuft auf jedem Rechner.
 */
UCLASS(ClassGroup = (Ewigfels))
class EWIGFELS_API UEwigfelsDodgeRollComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsDodgeRollComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Rolle in Weltrichtung Direction (flach), Dauer in Sekunden. Body = sichtbarer Körper (Mesh oder Platzhalter). */
	void PlayRoll(const FVector& Direction, float InDuration, USceneComponent* Body, bool bRoll = true);

	/** Abbrechen (Treffer, Tod): Körper sofort wieder gerade. */
	void StopRoll();

	bool IsRolling() const { return Elapsed >= 0.f; }

	/** Vor = Rolle (für alle Richtungen), zurück/links/rechts = Ausweichschritt. Fehlt eine, bewegt sich der Körper selbst. */
	UPROPERTY(EditAnywhere, Category = "Ewigfels|Rolle")
	FSoftObjectPath MontageForward = FSoftObjectPath(TEXT("/Game/Animations/Combat/AM_Rolle_Vor.AM_Rolle_Vor"));

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Rolle")
	FSoftObjectPath MontageBackward = FSoftObjectPath(TEXT("/Game/Animations/Combat/AM_Rolle_Zurueck.AM_Rolle_Zurueck"));

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Rolle")
	FSoftObjectPath MontageLeft = FSoftObjectPath(TEXT("/Game/Animations/Combat/AM_Rolle_Links.AM_Rolle_Links"));

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Rolle")
	FSoftObjectPath MontageRight = FSoftObjectPath(TEXT("/Game/Animations/Combat/AM_Rolle_Rechts.AM_Rolle_Rechts"));

	/** Selbst-Rolle: wie tief der Körper zur Mitte der Rolle absinkt (cm), wie stark er sich zusammenzieht (0–1). */
	UPROPERTY(EditAnywhere, Category = "Ewigfels|Rolle")
	float Sink = 0.f; // 03.12.: 32 ließ die Figur in den Boden rutschen

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Rolle")
	float Tuck = 0.45f;

private:
	/** Ab Spielstart geladen, damit die erste Rolle nicht ruckelt. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UObject>> PreloadedMontages;

	void RestoreBody();

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> RollBody;

	FTransform BaseBodyRelative;
	FVector WorldDirection = FVector::ForwardVector;
	float Duration = 0.4f;
	float Elapsed = -1.f; // < 0 = keine Rolle
	bool bSpin = true; // false = Ausweichschritt (nur lehnen)
};

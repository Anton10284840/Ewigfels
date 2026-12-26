// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "EwigfelsCreatureAnim.generated.h"

/**
 * Animation der Gegner ganz ohne AnimBP: mischt Stehen, Laufen in vier Richtungen, Luft und Benommen selbst,
 * Zauber, Treffer und Aufstehen laufen als dynamische Montagen im "DefaultSlot".
 * Clips kommen aus Content/Data/Creatures (anim_sets).
 */
UCLASS(Transient)
class EWIGFELS_API UEwigfelsCreatureAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	enum EPose : int32 { Idle, Fwd, Bwd, Left, Right, Air, Stun, Run, PoseCount };

	void SetClips(const FEwigfelsAnimSet& Set);

	/** Laufgewichte aus der Geschwindigkeit im Körperraum (X vorn, Y rechts). Reine Rechenfunktion (getestet). */
	static void MoveWeights(const FVector2D& LocalVelocity, float FullSpeed, float OutWeights[PoseCount]);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequenceBase>> Clips;

	/** Tempo, bei dem die Lauf-Clips mit Rate 1 passen. */
	float ClipSpeed = 480.f;

	/** Wie ClipSpeed für den Galopp (Run); 0 = kein eigener Clip, dann läuft Fwd bis zum vollen Tempo. */
	float RunSpeed = 0.f;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

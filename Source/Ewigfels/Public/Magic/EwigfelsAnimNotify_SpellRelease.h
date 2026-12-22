// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "EwigfelsAnimNotify_SpellRelease.generated.h"

/**
 * "Zauber los": in eine Gesten-Montage gesetzt, löst die Weise genau im Moment der Handbewegung aus
 * (statt nach fester cast_time). Wirkt nur bei Weisen mit anim.release = "notify". Setzen per Editor-Befehl
 * Ewigfels.FX.Notify (sucht den schnellsten Moment der Fingerspitze).
 */
UCLASS(meta = (DisplayName = "Ewigfels: Zauber los"))
class EWIGFELS_API UEwigfelsAnimNotify_SpellRelease : public UAnimNotify
{
	GENERATED_BODY()

public:
	/** Aus welcher Hand die Weise in diesem Moment kommt. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	EEwigfelsCastHand Hand = EEwigfelsCastHand::Right;

	virtual void Notify(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;
	virtual FString GetNotifyName_Implementation() const override;
};

// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsAnimNotify_SpellRelease.h"

#include "Components/SkeletalMeshComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"

void UEwigfelsAnimNotify_SpellRelease::Notify(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	Super::Notify(MeshComp, Animation, EventReference);
	AActor* Owner = MeshComp ? MeshComp->GetOwner() : nullptr;
	if (UEwigfelsSpellCasterComponent* Caster = Owner ? Owner->FindComponentByClass<UEwigfelsSpellCasterComponent>() : nullptr)
	{
		Caster->HandleReleaseNotify(Hand); // prüft selbst: nur Server, nur passende Weise
	}
}

FString UEwigfelsAnimNotify_SpellRelease::GetNotifyName_Implementation() const
{
	return Hand == EEwigfelsCastHand::Left ? TEXT("Zauber los (links)")
		: (Hand == EEwigfelsCastHand::Both ? TEXT("Zauber los (beide)") : TEXT("Zauber los"));
}

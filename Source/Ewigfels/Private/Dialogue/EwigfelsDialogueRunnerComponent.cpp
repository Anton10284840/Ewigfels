// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Camera/EwigfelsDialogueCameraComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Dialogue/EwigfelsDialogueBridge.h"
#include "Ewigfels.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Save/EwigfelsSaveSubsystem.h"
#include "World/EwigfelsMissionProp.h"
#include "World/EwigfelsStoryNPC.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "SUDSDialogue.h"
#include "SUDSScript.h"

#define LOCTEXT_NAMESPACE "EwigfelsDialogueRunner"

namespace
{
	const FName DialogueSaveBlock(TEXT("Dialog"));
	const TCHAR* DialoguePlayerId = TEXT("Player");
	/** Schutz gegen Durchklicken: Zeile bzw. Auswahl muss kurz stehen. */
	constexpr float DialogueLineGuard = 0.25f;
	constexpr float DialogueChoiceGuard = 0.4f;
}

UEwigfelsDialogueRunnerComponent::UEwigfelsDialogueRunnerComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true); // für Server_UseProp
}

void UEwigfelsDialogueRunnerComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (Dialogue)
	{
		Dialogue->End(true); // still: ein abgebrochenes Gespräch zählt nicht als geführt
		Finish();
	}
	Super::EndPlay(EndPlayReason);
}

UEwigfelsDialogueCameraComponent* UEwigfelsDialogueRunnerComponent::GetCamera() const
{
	const AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(GetOwner());
	return Player ? Player->GetDialogueCamera() : nullptr;
}

void UEwigfelsDialogueRunnerComponent::StartDialogue(FName DialogueId, const FString& Folder, AEwigfelsStoryNPC* Partner)
{
	AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(GetOwner());
	UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	if (IsActive() || !Player || !Player->HasAuthority() || !Partner || !GI)
	{
		return;
	}
	const FString Id = DialogueId.ToString();
	USUDSScript* Script = Cast<USUDSScript>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(FString::Printf(TEXT("%s/%s.%s"), *Folder, *Id, *Id))));
	if (!Script)
	{
		UE_LOG(LogEwigfels, Error, TEXT("Dialogue: %s/%s fehlt. Im Editor Scripts/Python/mission_vorbereiten.py laufen lassen."), *Folder, *Id);
		Player->ShowMessage(LOCTEXT("Missing", "Gespräch fehlt noch (Dialog nicht importiert)"), FLinearColor(1.f, 0.6f, 0.5f), 3.f);
		if (UEwigfelsQuestSubsystem* Quests = GI->GetSubsystem<UEwigfelsQuestSubsystem>())
		{
			Quests->ReportEvent(TEXT("dialogue"), Id);
		}
		return;
	}
	UEwigfelsDialogueCameraComponent* Camera = GetCamera();
	Camera->BeginDialogue(Partner, {});
	if (!Camera->IsDialogueActive())
	{
		return;
	}
	MainPartner = Partner;
	bFirstLine = true;
	NextCamera = NAME_None;
	NextIntensity = 0.3f;
	SetPlayerHeld(true);
	Dialogue = UEwigfelsDialogueBridge::StartDialogue(this, Script, {});
	if (!Dialogue)
	{
		Finish();
		return;
	}
	for (UObject* Participant : Dialogue->GetParticipants())
	{
		if (UEwigfelsDialogueBridge* Bridge = Cast<UEwigfelsDialogueBridge>(Participant))
		{
			Bridge->OnCue.AddDynamic(this, &UEwigfelsDialogueRunnerComponent::HandleCue);
		}
	}
	Refresh();
}

void UEwigfelsDialogueRunnerComponent::SetPlayerHeld(bool bHeld)
{
	if (bHeld == bPlayerHeld)
	{
		return;
	}
	bPlayerHeld = bHeld;
	const APawn* Pawn = Cast<APawn>(GetOwner());
	// Hält auch die Figur aus dem Blueprint an, die ihre Laufeingabe selbst liest
	if (APlayerController* PC = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr)
	{
		PC->SetIgnoreMoveInput(bHeld);
	}
	const UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	if (UEwigfelsSaveSubsystem* Save = GI ? GI->GetSubsystem<UEwigfelsSaveSubsystem>() : nullptr)
	{
		bHeld ? Save->BlockAutosave(DialogueSaveBlock) : Save->UnblockAutosave(DialogueSaveBlock);
	}
}

AActor* UEwigfelsDialogueRunnerComponent::FindSpeaker(const FString& SpeakerId) const
{
	for (TActorIterator<AEwigfelsStoryNPC> It(GetWorld()); It; ++It)
	{
		if (It->GetNpcId().ToString() == SpeakerId)
		{
			return *It;
		}
	}
	return MainPartner.Get();
}

void UEwigfelsDialogueRunnerComponent::Refresh()
{
	if (!Dialogue || Dialogue->IsEnded())
	{
		Finish();
		return;
	}
	View = FEwigfelsDialogueView();
	const FString SpeakerId = Dialogue->GetSpeakerID();
	View.bPlayerSpeaks = SpeakerId == DialoguePlayerId;
	View.Speaker = Dialogue->GetSpeakerDisplayName();
	View.Text = Dialogue->GetText();
	if (!Dialogue->IsSimpleContinue())
	{
		for (int32 i = 0; i < Dialogue->GetNumberOfChoices(); ++i)
		{
			View.Choices.Add(Dialogue->GetChoiceText(i));
		}
	}
	LineShownAt = GetWorld()->GetRealTimeSeconds();

	UEwigfelsDialogueCameraComponent* Camera = GetCamera();
	if (!View.bPlayerSpeaks)
	{
		Camera->SetPartner(FindSpeaker(SpeakerId));
	}
	FEwigfelsDialogueLine Line;
	Line.Camera = NextCamera;
	Line.Intensity = NextIntensity;
	Camera->SetShot(UEwigfelsDialogueCameraComponent::ChooseShot(Line, bFirstLine), !View.bPlayerSpeaks);
	bFirstLine = false;
	NextCamera = NAME_None;
	NextIntensity = 0.3f;
}

void UEwigfelsDialogueRunnerComponent::Advance()
{
	if (!Dialogue)
	{
		return;
	}
	if (View.Choices.Num() > 0)
	{
		Choose(View.Selected);
	}
	else if (GetWorld()->GetRealTimeSeconds() - LineShownAt >= DialogueLineGuard)
	{
		Dialogue->Continue();
		Refresh();
	}
}

void UEwigfelsDialogueRunnerComponent::Choose(int32 Index)
{
	if (Dialogue && View.Choices.IsValidIndex(Index) && GetWorld()->GetRealTimeSeconds() - LineShownAt >= DialogueChoiceGuard)
	{
		Dialogue->Choose(Index);
		Refresh();
	}
}

void UEwigfelsDialogueRunnerComponent::MoveSelection(int32 Direction)
{
	const int32 Count = View.Choices.Num();
	if (Dialogue && Count > 0)
	{
		View.Selected = (View.Selected + (Direction > 0 ? 1 : Count - 1)) % Count;
	}
}

void UEwigfelsDialogueRunnerComponent::Finish()
{
	Dialogue = nullptr;
	View = FEwigfelsDialogueView();
	MainPartner.Reset();
	if (UEwigfelsDialogueCameraComponent* Camera = GetCamera())
	{
		Camera->EndDialogue();
	}
	SetPlayerHeld(false);
}

void UEwigfelsDialogueRunnerComponent::HandleCue(USUDSDialogue* InDialogue, FName Cue, const TArray<FString>& Arguments)
{
	if (Arguments.Num() == 0)
	{
		return;
	}
	if (Cue == TEXT("camera"))
	{
		NextCamera = FName(*Arguments[0]);
	}
	else if (Cue == TEXT("emotion"))
	{
		// Starke Gefühle nah, Alltag über die Schulter (ANIMATION_BIBLE §5.1)
		static const TSet<FString> Strong = { TEXT("angry"), TEXT("sad"), TEXT("scared"), TEXT("soft") };
		NextIntensity = Strong.Contains(Arguments[0]) ? 0.8f : 0.4f;
	}
}

void UEwigfelsDialogueRunnerComponent::Server_UseProp_Implementation(AEwigfelsMissionProp* Prop)
{
	if (Prop)
	{
		Prop->Use(Cast<APawn>(GetOwner())); // prüft Reichweite und Zustand selbst
	}
}

#undef LOCTEXT_NAMESPACE

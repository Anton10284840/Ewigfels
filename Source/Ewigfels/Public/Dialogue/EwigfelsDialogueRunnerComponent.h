// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EwigfelsDialogueRunnerComponent.generated.h"

class AEwigfelsMissionProp;
class AEwigfelsStoryNPC;
class UEwigfelsDialogueCameraComponent;
class UAudioComponent;
class USUDSDialogue;

/** Was das HUD vom laufenden Gespräch zeigt. */
struct EWIGFELS_API FEwigfelsDialogueView
{
	FText Speaker;
	FText Text;
	/** Leer = nur "weiter". */
	TArray<FText> Choices;
	int32 Selected = 0;
	/** Der Spieler selbst spricht. */
	bool bPlayerSpeaks = false;
};

/**
 * Spielt SUDS-Dialoge an der Spielfigur ab: Zeilen, Antwort-Auswahl, Kamera. Ruhig bedienbar mit Controller und Maus/Tastatur
 * (Belegung in AEwigfelsCharacter: E/X, A, Leertaste, Klick = weiter · 1–6 = Antwort · Steuerkreuz/Mausrad = wählen).
 * Läuft beim Host, denn dort liegen Quests und Weltstatus.
 */
UCLASS(ClassGroup = (Ewigfels))
class EWIGFELS_API UEwigfelsDialogueRunnerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsDialogueRunnerComponent();

	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Fehlt das Skript-Asset, wird das Gespräch als geführt gemeldet, damit die Mission nicht hängt. */
	void StartDialogue(FName DialogueId, const FString& Folder, AEwigfelsStoryNPC* Partner);

	bool IsActive() const { return Dialogue != nullptr; }
	const FEwigfelsDialogueView& GetView() const { return View; }

	/** Nächste Zeile bzw. gewählte Antwort nehmen. */
	void Advance();
	/** Antwort direkt nehmen (0 = erste). */
	void Choose(int32 Index);
	void MoveSelection(int32 Direction);

	/** Mitspieler benutzt ein Missions-Ding (RPC braucht eine eigene Figur). */
	UFUNCTION(Server, Reliable)
	void Server_UseProp(AEwigfelsMissionProp* Prop);

	/** Mitspieler spricht eine Figur an (nur kurze Sätze). */
	UFUNCTION(Server, Reliable)
	void Server_Chat(AEwigfelsStoryNPC* Npc);

private:
	void Refresh();
	/** Gesprochene Antwort ist fertig: jetzt erst weiter im Skript. */
	void TakePendingChoice();
	void PlayVoice(const AActor* Speaker, const FString& SpeakerId, const FText& Text);
	void Finish();
	void SetPlayerHeld(bool bHeld);
	AActor* FindSpeaker(const FString& SpeakerId) const;
	UEwigfelsDialogueCameraComponent* GetCamera() const;

	UFUNCTION()
	void HandleCue(USUDSDialogue* InDialogue, FName Cue, const TArray<FString>& Arguments);

	UPROPERTY(Transient)
	TObjectPtr<USUDSDialogue> Dialogue;

	TWeakObjectPtr<AEwigfelsStoryNPC> MainPartner;
	FEwigfelsDialogueView View;
	/** Aus [event emotion]/[event camera], gelten für die nächste Zeile. */
	FName NextCamera;
	float NextIntensity = 0.3f;
	bool bFirstLine = true;
	bool bPlayerHeld = false;
	float LineShownAt = 0.f;
	/** Diese Antwort spricht die Spielfigur gerade aus. */
	int32 PendingChoice = INDEX_NONE;
	FTimerHandle ChoiceTimer;
	TWeakObjectPtr<UAudioComponent> Voice;
};

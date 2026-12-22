// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/LocalPlayerSubsystem.h"
#include "Tickable.h"
#include "EwigfelsTitleMenu.generated.h"

class ACameraActor;
class SEwigfelsTitleWidget;
class SWidget;
class UEwigfelsAppearanceComponent;
class UEwigfelsSaveSubsystem;

UENUM(BlueprintType)
enum class EEwigfelsTitleChoice : uint8
{
	None UMETA(DisplayName = "Noch nichts gewählt"),
	Continue UMETA(DisplayName = "Fortsetzen"),
	NewGame UMETA(DisplayName = "Neues Spiel"),
	Practice UMETA(DisplayName = "Übungshof ohne Geschichte")
};

/**
 * Startbildschirm vor dem Schloss und Pausenmenü (Esc). Nur Einzelspieler.
 * Beim Start: UEwigfelsAppearanceComponent fragt OpenAtStart, der Charakter-Editor kommt erst nach der Wahl;
 * AEwigfelsMissionDirector wartet, solange IsHoldingStory() gilt.
 * Aus bei -NoTitle, -NoStory, -NewGame und Werkzeug-Läufen mit -ExecCmds. Test: Ewigfels.Test.Titel [quit]
 */
UCLASS()
class EWIGFELS_API UEwigfelsTitleMenuSubsystem : public ULocalPlayerSubsystem, public FTickableGameObject
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;

	/** Startbildschirm zeigen, falls gewünscht. true = Menü ist offen und öffnet den Charakter-Editor später selbst. */
	bool OpenAtStart(UEwigfelsAppearanceComponent* InTarget, bool bForce = false);
	/** Pausenmenü. false = gerade ist etwas anderes offen. */
	bool OpenPause();

	bool IsOpen() const { return WidgetContainer.IsValid(); }
	bool IsPauseMenu() const { return bPause; }
	/** Startbildschirm offen oder gleich zu erwarten. */
	bool IsHoldingStory() const;
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Menue")
	EEwigfelsTitleChoice GetChoice() const { return Choice; }

	// --- vom Widget gerufen ---
	void ContinueGame();
	void NewGame();
	void Practice();
	void Resume();
	void BackToTitle();
	void QuitGame();
	/** Name und Datum des neuesten Spielstands, leer = keiner da. */
	FText GetContinueInfo() const;
	float GetLoadProgress() const;

	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickable() const override { return Camera != nullptr; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UEwigfelsTitleMenuSubsystem, STATGROUP_Tickables); }
	virtual UWorld* GetTickableGameObjectWorld() const override;

	TSharedPtr<SEwigfelsTitleWidget> GetWidget() const { return Widget; }

private:
	bool WantsTitle() const;
	UEwigfelsSaveSubsystem* GetSave() const;
	APlayerController* GetPC() const;
	void ShowWidget();
	void Close();
	void SetArenaPaused(bool bPaused) const;
	void OpenCreator();

	TWeakObjectPtr<UEwigfelsAppearanceComponent> Target;
	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> Camera;
	TSharedPtr<SEwigfelsTitleWidget> Widget;
	TSharedPtr<SWidget> WidgetContainer;
	EEwigfelsTitleChoice Choice = EEwigfelsTitleChoice::None;
	float Clock = 0.f;
	bool bPause = false;
	bool bShown = false;
};

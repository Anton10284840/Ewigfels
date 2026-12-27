// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "EwigfelsCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UInputMappingContext;
class UEwigfelsCombatComponent;
class UEwigfelsSpellCasterComponent;
class UEwigfelsAimAssistComponent;
class UEwigfelsLockOnComponent;
class UEwigfelsPlaceholderBody;
class UEwigfelsHandShieldComponent;
class UEwigfelsComboComponent;
class UEwigfelsDodgeRollComponent;
class UEwigfelsDialogueCameraComponent;
class UEwigfelsDialogueRunnerComponent;
class UEwigfelsAppearanceComponent;
class UEwigfelsSpellbookComponent;
class UEwigfelsInputSetup;
class UEwigfelsCharacterMovementComponent;
class UAnimMontage;
class UNiagaraComponent;
struct FInputActionValue;

/**
 * Spielfigur (Third Person). Bewegung, Kamera, Zielaufschaltung, Ausweichen; Weisen über
 * UEwigfelsSpellCasterComponent, Leben/Status über UEwigfelsCombatComponent.
 *
 * Optik:
 *   - Ohne Mesh: Platzhalter-Körper (sofort spielbar).
 *   - Mit Mesh: in DefaultGame.ini DefaultMesh/DefaultAnimClass setzen (z. B. Mannequin aus dem Game Animation Sample)
 *     oder einen Blueprint von dieser Klasse ableiten (BP_NocturnaPlayer) bzw. CBP_SandboxCharacter auf sie umhängen
 *     (Anleitung: docs/PHASE3_EDITOR.md).
 *
 * Netzwerk: Bewegung über die (vorhergesagte) Character Movement; Ausweichen als Root-Motion-Quelle auf Client und
 * Server; alles Spielrelevante (Atem, Schaden, i-Frames) entscheidet der Server.
 */
UCLASS(Config = Game)
class EWIGFELS_API AEwigfelsCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AEwigfelsCharacter(const FObjectInitializer& ObjectInitializer);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	/** Alles Umsehen (C++, Blueprint, Beispielprojekt) läuft hier durch die Zielhilfe. */
	virtual void AddControllerYawInput(float Val) override;
	virtual void AddControllerPitchInput(float Val) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void NotifyControllerChanged() override;
	virtual void Landed(const FHitResult& Hit) override;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsCombatComponent* GetCombat() const { return Combat; }

	/** Letzter Treffer am eigenen Leib: wann und aus welcher Richtung (für den Riss am Bildrand). */
	float GetHurtTime() const { return HurtTime; }
	const FVector& GetHurtFrom() const { return HurtFrom; }
	UEwigfelsComboComponent* GetCombo() const { return Combo; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsSpellCasterComponent* GetCaster() const { return Caster; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsLockOnComponent* GetLockOn() const { return LockOn; }

	UEwigfelsAimAssistComponent* GetAimAssist() const { return AimAssist; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsDialogueCameraComponent* GetDialogueCamera() const { return DialogueCamera; }

	/** Laufendes Story-Gespräch (SUDS). */
	UEwigfelsDialogueRunnerComponent* GetDialogueRunner() const { return DialogueRunner; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsCharacterMovementComponent* GetEwigfelsMovement() const;

	/** Aussehen (Charakter-Editor, Läden). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsAppearanceComponent* GetAppearance() const { return Appearance; }

	/** Zauberbuch (4 Zauber-Sets belegen). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	UEwigfelsSpellbookComponent* GetSpellbook() const { return Spellbook; }

	/** Strafen statt in Laufrichtung drehen (Lock-On, Zaubern, Schild). Für das AnimBP. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	bool IsStrafing() const { return bStrafing; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	bool IsDodging() const;

	/** Nächstes Objekt, mit dem E etwas tut (HUD zeigt den Hinweis). Nur lokal. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Character")
	AActor* GetFocusedInteractable() const { return FocusedInteractable.Get(); }

	/** Steuerung aus (Dialog, Menü). Kamera bleibt. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Character")
	void SetGameplayInputBlocked(bool bBlocked);

	bool IsGameplayInputBlocked() const { return bInputBlocked; }

	/** Zielpunkt der Kamera-Mitte (für Weisen). Nur lokal sinnvoll. */
	FVector ComputeAimPoint() const;

	bool IsHelpVisible() const { return bShowHelp; }
	void SetHelpVisible(bool bVisible) { bShowHelp = bVisible; }

	// --- Zauber-Sets und Eingabegerät (nur lokal, fürs HUD) ---

	/** Controller: RB gehalten, Face-Buttons wirken Platz 1–4. */
	bool IsSpellLayerHeld() const { return bSpellLayerHeld; }

	/** Echtzeit des letzten Set-Wechsels (HUD lässt das Set kurz aufleuchten). */
	float GetLastSetSwitchTime() const { return LastSetSwitchTime; }

	/** true = zuletzt Controller benutzt, false = Maus/Tastatur. HUD zeigt passende Tasten-Symbole. */
	bool IsUsingGamepad() const { return bUsingGamepad; }

	/** Kurzer Hinweis in der Bildmitte („Kein Atem“, „Reinklang!“). Nur lokal. */
	void ShowMessage(const FText& Text, const FLinearColor& Color, float Seconds = 1.2f);

	/** Für Test-Befehle (Ewigfels.Test.Gesten): Zauber-Platz auslösen wie per Taste (0 = linke Maus). */
	void TestCastSlot(int32 Slot) { CastSlot(Slot); }

	/** Für Test-Befehle (Ewigfels.Test.UI): Set wählen bzw. Zauber-Ebene halten wie per Taste. */
	void TestSelectSet(int32 SetIndex) { SelectSet(SetIndex); }
	void TestHoldSpellLayer(bool bHeld, bool bGamepad) { SetUsingGamepad(bGamepad); bHeld ? InputSpellLayerStart() : InputSpellLayerEnd(); }
	void TestToggleSpellbook(bool bGamepad) { SetUsingGamepad(bGamepad); InputSpellbook(); }

	/** Aktueller Hinweis, false wenn abgelaufen. Alpha blendet aus. */
	bool GetMessage(FText& OutText, FLinearColor& OutColor, float& OutAlpha) const;

	/** Zuruf eines Begleiters: unten im Bild, damit ihn die Zauberworte nicht verdrängen. */
	void ShowBark(const FText& Speaker, const FText& Text, float Seconds);
	bool GetBark(FText& OutSpeaker, FText& OutText, float& OutAlpha) const;

	// --- Einstellungen (DefaultGame.ini: [/Script/Ewigfels.EwigfelsCharacter]) ---

	/** Skeletal Mesh, das C++ beim Start setzt, wenn im Blueprint keins zugewiesen ist. Leer = Platzhalter. */
	UPROPERTY(Config, EditDefaultsOnly, Category = "Ewigfels|Look")
	FSoftObjectPath DefaultMesh;

	UPROPERTY(Config, EditDefaultsOnly, Category = "Ewigfels|Look")
	FSoftClassPath DefaultAnimClass;

	/** false, wenn ein Blueprint (z. B. aus dem Game Animation Sample) Bewegung und Kamera selbst steuert. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Input")
	bool bUseBuiltInMovementInput = true;

	/** true, wenn der Blueprint eine eigene Kamera mitbringt (GameplayCameraComponent des Game Animation Sample).
	 *  Dann wird CameraBoom/FollowCamera nicht nachgeführt; Zielaufschaltung wirkt über die Control Rotation. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Camera")
	bool UsesExternalCamera() const { return bExternalCamera; }

	/** Eigene Input-Assets statt der C++-Steuerung (optional). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Input")
	float MouseSensitivity = 0.42f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Input")
	float GamepadLookRate = 140.f;

	/** false: Kamera kreist frei, die Figur dreht sich nur beim Laufen und Zaubern. true: Figur dreht sich beim Umsehen immer mit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Camera")
	bool bTurnWithCamera = false;

	/** So weit neben der Bildmitte (Grad) sucht ein Zauber noch ein Ziel. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Input")
	float CastCone = 45.f;

	/** Lock-On: so viel seitlicher Mausweg (Look-Werte) in kurzer Zeit wechselt das Ziel. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Input")
	float TargetFlickThreshold = 45.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Dodge")
	float DodgeDistance = 500.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Dodge")
	float DodgeDuration = 0.55f;

	/** Unverwundbar ab Beginn des Ausweichens (i-Frames). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Dodge")
	float DodgeInvulnerability = 0.4f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Dodge")
	float DodgeAtemCost = 12.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Dodge")
	float DodgeCooldown = 0.45f;

	/** Finisher: Schaden je verbrauchtem Segment, Reichweite (cm), Wegschleudern. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Finisher")
	float FinisherDamagePerSegment = 70.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Finisher")
	float FinisherRange = 1600.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Finisher")
	float FinisherLaunch = 1300.f;

	/** Wieder aufstehen nach dem Tod (Testarena). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Combat")
	float RespawnDelay = 3.f;

	/** Jemanden angerempelt: Schulter vor, die Beine laufen weiter. */
	void PlayBump(bool bHard);

protected:
	// Komponenten
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UCameraComponent> FollowCamera;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|Character")
	TObjectPtr<class UPointLightComponent> FillLight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsCombatComponent> Combat;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsSpellCasterComponent> Caster;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsLockOnComponent> LockOn;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsAimAssistComponent> AimAssist;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsDialogueCameraComponent> DialogueCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsDialogueRunnerComponent> DialogueRunner;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsPlaceholderBody> PlaceholderBody;

	/** Kombo-Zähler + Finisher-Leiste. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsComboComponent> Combo;

	/** Leuchtender Schild vor der Figur, aus der linken Hand (nur Optik). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsHandShieldComponent> HandShield;

	/** Optik der Ausweichrolle (Montage oder Selbst-Rolle). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsDodgeRollComponent> DodgeRoll;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsAppearanceComponent> Appearance;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|Character")
	TObjectPtr<UEwigfelsSpellbookComponent> Spellbook;

	// Eingabe
	void InputMove(const FInputActionValue& Value);
	void InputLook(const FInputActionValue& Value);
	void InputJump();
	void InputJumpReleased();
	void InputSprint(const FInputActionValue& Value);
	void InputDodge();
	void InputCastBasic();
	void InputShieldStart();
	void InputShieldEnd();
	void InputSpell1() { CastSlot(1); }
	void InputSpell2() { CastSlot(2); }
	void InputSpell3() { CastSlot(3); }
	void InputSpell4() { CastSlot(4); }
	void InputSpell5() { CastSlot(5); }
	void InputSpell6() { CastSlot(6); }
	void InputSet1() { SelectSet(0); }
	void InputSet2() { SelectSet(1); }
	void InputSet3() { SelectSet(2); }
	void InputSet4() { SelectSet(3); }
	void InputSetCycle(const FInputActionValue& Value);
	void InputSpellLayerStart();
	void InputSpellLayerEnd();
	void SelectSet(int32 SetIndex);
	void InputLockOn();
	void InputSwitchTarget(const FInputActionValue& Value);
	void InputInteract();
	void InputToggleHelp();
	void InputSpellbook();
	void InputJournal();
	void InputMap();
	void InputBag();
	void InputPauseMenu();
	void InputAnyKey(FKey Key);
	/** Maus-Look: Geräte-Erkennung und Zielwechsel per Ruck bei Lock-On. */
	void InputLookMouseExtra(const FInputActionValue& Value);
	void InputLookStickExtra(const FInputActionValue& Value);
	void CastSlot(int32 Slot);

	// Netzwerk
	UFUNCTION(Server, Reliable)
	void Server_Dodge(FVector_NetQuantizeNormal Direction);

	UFUNCTION(Server, Reliable)
	void Server_SetLockedOn(bool bLocked);

	UFUNCTION(Server, Reliable)
	void Server_ReportTutorial(FName Step);

	/** Magische Landung für alle anderen sichtbar machen (Server und eigener Client spielen sie selbst). */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_FallCatchFx();

	/** Ausweichrolle für alle anderen sichtbar machen (der eigene Client spielt sie schon bei der Eingabe). */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_DodgeFx(FVector_NetQuantizeNormal Direction);

	/** Getroffen (EwigfelsCharacterHit.cpp): bHeavy = weggeschleudert, sonst taumeln. */
	UFUNCTION(NetMulticast, Reliable)
	void Multicast_HitReact(FVector_NetQuantizeNormal Away, bool bHeavy);
	void HandleImpulse(const FVector& Velocity);
	void ReactToDamage(float Amount, const AActor* Attacker);
	void ReactToHit(const FVector& Push, bool bHeavy);
	void UpdateHitReact();
	void LandHitReact();
	bool IsHitReacting() const;

	// Finisher (EwigfelsCharacterFinisher.cpp): verbraucht alle vollen Segmente, Wucht wächst mit der Zahl
	void InputFinisher();

	UFUNCTION(Server, Reliable)
	void Server_Finisher();

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_FinisherFx(AActor* Target, FVector_NetQuantize Location, uint8 Segments);

	/** Server: bester Gegner für den Finisher (vor der Figur, in Reichweite, lebendig). */
	AActor* FindFinisherTarget() const;

	// Ereignisse aus den Komponenten
	UFUNCTION()
	void HandleCastStarted(FName SpellId, uint8 ChainIndex, float CastTime);

	UFUNCTION()
	void HandleSpellReleased(FName SpellId, FVector Origin, FVector Direction);

	UFUNCTION()
	void HandleCastFailed(FName SpellId, EEwigfelsCastFailReason Reason);

	UFUNCTION()
	void HandleShieldChanged(bool bUp);

	UFUNCTION()
	void HandleParried(AActor* Attacker, FVector Location);

	UFUNCTION()
	void HandleHitFeedback(float Amount, FVector Location, EEwigfelsHitResult Result, AActor* InstigatorActor);

	UFUNCTION()
	void HandleDied(AActor* Killer);

	UFUNCTION()
	void HandleLockOnChanged(AActor* NewTarget);

	UFUNCTION()
	void HandleStaggered(float Seconds);

	UFUNCTION()
	void HandleBeamFired(FName SpellId, FVector Start, FVector End, bool bHitTarget, uint8 ChainIndex);

	UFUNCTION()
	void HandleImpactFx(FName SpellId, FVector Location, FVector Normal, bool bBig);

	/** Haltepose der linken Hand beim Schild (create_left_gestures.py); fehlt sie, bleibt die normale Haltung. */
	UPROPERTY(EditDefaultsOnly, Category = "Ewigfels|Magic")
	FSoftObjectPath ShieldHoldMontage = FSoftObjectPath(TEXT("/Game/Animations/Magic/Gesten/AM_Schild_Halten.AM_Schild_Halten"));

	/** Montage für die Abfang-Geste beim Fallen (optional, sonst nur Licht und Klangring). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ewigfels|Look")
	FSoftObjectPath FallCatchMontage = FSoftObjectPath(TEXT("/Game/Animations/Magic/AM_Magic_FallCatch.AM_Magic_FallCatch"));

	/** Kamerastoß beim Zaubern/Treffer (Grad Nicken). 0 = aus. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ewigfels|Camera")
	float CameraPunchStrength = 0.35f; // 03.12.: Nutzer fand das Wackeln viel zu stark

private:
	void ApplyDefaultLook();
	void StartDodge(const FVector& Direction);
	void PlayDodgeFx(const FVector& Direction);
	/** Nach vorn (Blickrichtung der Kamera) = Rolle, sonst Ausweichschritt. */
	void UpdateRotationMode();
	void SetBlueprintStrafe(bool bStrafe, bool bTurnInPlace);
	void UpdateCamera(float DeltaSeconds);
	void UpdateCameraFade();
	/** Umsehen mit dem Stick: Kurve, Anlauf, Glättung, Folgekamera. */
	void UpdateLook(float DeltaSeconds);
	FVector2D LookStick = FVector2D::ZeroVector;
	FVector2D LookSmooth = FVector2D::ZeroVector;
	float LookHeld = 0.f;
	float NoLookTime = 0.f;
	float CombatViewUntil = -1.f;
	/** Nur eigenes Umsehen durchlassen, das des Blueprints verwerfen. */
	bool bOwnLook = false;
	/** true = Kamera des Blueprints (Game Animation Sample) statt der eigenen Schulterkamera. */
	UPROPERTY(EditDefaultsOnly, Category = "Ewigfels|Camera")
	bool bUseBlueprintCamera = false;
	void DetectExternalCamera();
	bool bExternalCamera = false;
	/** Kurzer Kamerastoß über die Control Rotation (wirkt mit jeder Kamera, auch der des Samples). Nur lokal. */
	void AddCameraPunch(float PitchDeg, float YawDeg);
	void UpdateCameraPunch(float DeltaSeconds);
	/** Abklingendes Zittern (Grad), 150–400 ms. */
	void AddCameraShake(float AmplitudeDeg, float Seconds);
	float ShakeAmp = 0.f;
	float ShakeDuration = 0.f;
	float ShakeAge = -1.f;
	void PlayFallCatchFx(bool bLanding);
	FRotator PunchApplied = FRotator::ZeroRotator;
	FRotator PunchPeak = FRotator::ZeroRotator;
	float PunchAge = -1.f;
	bool bWasFallCatching = false;
	float LastFallCatchFxTime = -10.f;
	void UpdateInteractFocus();
	void UpdateInputDevice();
	void SetUsingGamepad(bool bGamepad);
	void Respawn();
	void NoteTutorialStep(FName Step);
	void PlaySpellMontage(FName SpellId, uint8 ChainIndex = 0, float CastTime = 0.f);
	/** Bewegung im Oberkörper, im Stehen dazu Hüfte und Beine (<Name>_Stand). */
	void PlayBodyMontage(UAnimMontage* UpperBody, float Rate);
	/** Läuft die Figur los, übernehmen die Beine wieder die Laufbewegung. */
	void UpdateBodyMontage();

	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> StandingMontage;

	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> HitMontage;
	float HitReactTime = -100.f;
	float HitReactUntil = 0.f;
	/** Nur Server: vorher keine neue Treffer-Bewegung, sonst käme man nie wieder hoch. */
	float HitReactAgain = 0.f;
	bool bHitHeavy = false;
	/** Vor dem Treffer weg; am Boden rutscht und rollt die Figur darin weiter. */
	FVector HitAway = FVector::ZeroVector;
	bool bHitFront = true;
	float HitLandTime = 0.f;
	float HurtTime = -100.f;
	FVector HurtFrom = FVector::ForwardVector;


	UPROPERTY(Transient)
	TObjectPtr<UEwigfelsInputSetup> InputSetup;

	/** Niagara-Schild (falls die Weise einen hat), hängt am Hand-Schild. Nur Optik. */
	UPROPERTY(Transient)
	TObjectPtr<UNiagaraComponent> ShieldFx;

	UPROPERTY(Replicated)
	bool bLockedOnReplicated = false;

	bool bStrafing = false;
	bool bInputBlocked = false;
	/** Stand vom letzten Bild: Esc darf das Pausenmenü öffnen. */
	bool bMenuFree = false;
	bool bShowHelp = false;
	bool bSpellLayerHeld = false;
	float LastSetSwitchTime = -100.f;
	/** Seitlicher Mausweg seit dem letzten Zielwechsel (klingt ab). */
	float TargetFlick = 0.f;
	float LastTargetFlickTime = -100.f;
	/** Rechter Stick muss zwischen zwei Zielwechseln zur Mitte zurück. */
	bool bStickFlickArmed = true;
	bool bUsingGamepad = false;
	float LastDodgeTime = -100.f;
	bool bBodyFaded = false;
	/** Laufendes Ausweichen ist eine Rolle (Figur dreht sich mit) statt ein Schritt (Blick bleibt). */
	bool bStrafeSearched = false;
	const FBoolProperty* StrafeProperty = nullptr;
	const FBoolProperty* AimProperty = nullptr;
	void* StrafeContainer = nullptr;
	float LocalCastPoseUntil = 0.f;
	float DefaultArmLength = 265.f;
	float DefaultFov = 70.f;
	FVector DefaultSocketOffset = FVector::ZeroVector;
	TWeakObjectPtr<AActor> FocusedInteractable;
	TSet<FName> TutorialSteps;
	bool bTutorialReported = false;
	FText MessageText;
	FLinearColor MessageColor = FLinearColor::White;
	float MessageStart = -100.f;
	float MessageLength = 1.f;
	FText BarkSpeaker;
	FText BarkText;
	float BarkUntil = -100.f;
	FTimerHandle RespawnTimer;
};

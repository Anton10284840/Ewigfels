// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Character/EwigfelsCharacter.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Character/EwigfelsCharacterMovementComponent.h"
#include "Character/EwigfelsDodgeRollComponent.h"
#include "Character/EwigfelsHandShieldComponent.h"
#include "Character/EwigfelsInputSetup.h"
#include "Character/EwigfelsAimAssistComponent.h"
#include "Character/EwigfelsLockOnComponent.h"
#include "Character/EwigfelsPlaceholderBody.h"
#include "Camera/EwigfelsDialogueCameraComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsComboComponent.h"
#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "UI/EwigfelsSpellbookComponent.h"
#include "UI/EwigfelsJournal.h"
#include "UI/EwigfelsTitleMenu.h"
#include "Settings/EwigfelsSettings.h"
#include "World/EwigfelsInteractable.h"
#include "World/EwigfelsStoryNPC.h"
#include "Ewigfels.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/OverlapResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/RootMotionSource.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"
#include "NiagaraComponent.h"
#include "Components/PointLightComponent.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "World/EwigfelsSound.h"

#define LOCTEXT_NAMESPACE "EwigfelsCharacter"

namespace
{
	const FName DodgeSourceName(TEXT("EwigfelsDodge"));
	const FName StepMove(TEXT("move"));
	const FName StepJump(TEXT("jump"));
	const FName StepDodge(TEXT("dodge"));
	const FName TutorialMovement(TEXT("Tutorial_Movement"));
}

AEwigfelsCharacter::AEwigfelsCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UEwigfelsCharacterMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(38.f, 90.f);
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	// Mannequin/MetaHuman-Standard: Füße am Kapselboden, Blick entlang +X
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; // Fingerspitzen auch auf dem Server

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = DefaultArmLength;
	CameraBoom->TargetOffset = FVector(0.f, 0.f, 58.f); // ab Kopfhöhe, sonst schiebt jede niedrige Mauer die Kamera in die Figur
	CameraBoom->SocketOffset = FVector(0.f, 48.f, 0.f); // über die rechte Schulter
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 11.f;
	CameraBoom->CameraLagMaxDistance = 35.f;
	CameraBoom->ProbeSize = 14.f;
	DefaultSocketOffset = CameraBoom->SocketOffset;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(DefaultFov);
	// Schwaches Aufhelllicht von der Kamera her: in Räumen mit Gegenlicht wäre die Figur sonst nur ein schwarzer Umriss
	FillLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FillLight"));
	FillLight->SetupAttachment(FollowCamera);
	FillLight->SetRelativeLocation(FVector(-150.f, 30.f, 60.f));
	FillLight->SetIntensityUnits(ELightUnits::Lumens);
	FillLight->SetIntensity(1000.f);
	FillLight->SetLightColor(FLinearColor(1.f, 0.93f, 0.85f));
	FillLight->SetAttenuationRadius(650.f);
	FillLight->SetCastShadows(false);
	FillLight->SetSpecularScale(0.f);
	FillLight->SetVolumetricScatteringIntensity(0.f);
	FillLight->SetVisibility(false);

	Combat = CreateDefaultSubobject<UEwigfelsCombatComponent>(TEXT("Combat"));
	Combat->SetTeam(EEwigfelsTeam::Player);
	Combat->DefaultMaxHealth = 120.f;
	Combat->StaggerThreshold = 25.f;

	Caster = CreateDefaultSubobject<UEwigfelsSpellCasterComponent>(TEXT("Caster"));
	LockOn = CreateDefaultSubobject<UEwigfelsLockOnComponent>(TEXT("LockOn"));
	AimAssist = CreateDefaultSubobject<UEwigfelsAimAssistComponent>(TEXT("AimAssist"));
	DialogueCamera = CreateDefaultSubobject<UEwigfelsDialogueCameraComponent>(TEXT("DialogueCamera"));
	DialogueRunner = CreateDefaultSubobject<UEwigfelsDialogueRunnerComponent>(TEXT("DialogueRunner"));
	Appearance = CreateDefaultSubobject<UEwigfelsAppearanceComponent>(TEXT("Appearance"));
	Spellbook = CreateDefaultSubobject<UEwigfelsSpellbookComponent>(TEXT("Spellbook"));

	PlaceholderBody = CreateDefaultSubobject<UEwigfelsPlaceholderBody>(TEXT("PlaceholderBody"));
	PlaceholderBody->SetupAttachment(RootComponent);
	PlaceholderBody->SetLook(FLinearColor(0.035f, 0.05f, 0.11f), FLinearColor(1.f, 0.78f, 0.42f), FLinearColor(0.75f, 0.9f, 1.f), 1.f, false);

	Combo = CreateDefaultSubobject<UEwigfelsComboComponent>(TEXT("Combo"));
	HandShield = CreateDefaultSubobject<UEwigfelsHandShieldComponent>(TEXT("HandShield"));
	HandShield->SetupAttachment(RootComponent);
	DodgeRoll = CreateDefaultSubobject<UEwigfelsDodgeRollComponent>(TEXT("DodgeRoll"));
}

void AEwigfelsCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsCharacter, bLockedOnReplicated, COND_SkipOwner);
}

UEwigfelsCharacterMovementComponent* AEwigfelsCharacter::GetEwigfelsMovement() const
{
	return Cast<UEwigfelsCharacterMovementComponent>(GetCharacterMovement());
}

void AEwigfelsCharacter::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	ApplyDefaultLook();
}

void AEwigfelsCharacter::ApplyDefaultLook()
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (!SkelMesh || SkelMesh->GetSkeletalMeshAsset() || DefaultMesh.IsNull())
	{
		return;
	}
	if (USkeletalMesh* Asset = Cast<USkeletalMesh>(EwigfelsSpellVisuals::LoadIfExists(DefaultMesh)))
	{
		SkelMesh->SetSkeletalMesh(Asset);
		if (UClass* AnimClass = DefaultAnimClass.TryLoadClass<UAnimInstance>())
		{
			SkelMesh->SetAnimInstanceClass(AnimClass);
		}
	}
	else
	{
		UE_LOG(LogEwigfels, Log, TEXT("Figur: %s nicht gefunden, nutze Platzhalter-Koerper"), *DefaultMesh.ToString());
	}
}

void AEwigfelsCharacter::BeginPlay()
{
	Super::BeginPlay();
	DefaultArmLength = CameraBoom->TargetArmLength;
	DefaultFov = FollowCamera->FieldOfView;
	DetectExternalCamera();

	Caster->OnCastStarted.AddDynamic(this, &AEwigfelsCharacter::HandleCastStarted);
	Caster->OnSpellReleased.AddDynamic(this, &AEwigfelsCharacter::HandleSpellReleased);
	Caster->OnCastFailed.AddDynamic(this, &AEwigfelsCharacter::HandleCastFailed);
	Caster->OnShieldChanged.AddDynamic(this, &AEwigfelsCharacter::HandleShieldChanged);
	Caster->OnParried.AddDynamic(this, &AEwigfelsCharacter::HandleParried);
	Caster->OnBeamFired.AddDynamic(this, &AEwigfelsCharacter::HandleBeamFired);
	Caster->OnImpactFx.AddDynamic(this, &AEwigfelsCharacter::HandleImpactFx);
	Combat->OnHitFeedback.AddDynamic(this, &AEwigfelsCharacter::HandleHitFeedback);
	Combat->OnDied.AddDynamic(this, &AEwigfelsCharacter::HandleDied);
	Combat->OnStaggered.AddDynamic(this, &AEwigfelsCharacter::HandleStaggered);
	Combat->OnImpulse.AddUObject(this, &AEwigfelsCharacter::HandleImpulse);
	LockOn->OnTargetChanged.AddDynamic(this, &AEwigfelsCharacter::HandleLockOnChanged);

	TWeakObjectPtr<AEwigfelsCharacter> WeakThis(this);
	Caster->SetAimPointProvider([WeakThis]()
	{
		return WeakThis.IsValid() ? WeakThis->ComputeAimPoint() : FVector::ZeroVector;
	});
}

// ---------------------------------------------------------------------------
// Eingabe

void AEwigfelsCharacter::NotifyControllerChanged()
{
	Super::NotifyControllerChanged();
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !PC->IsLocalController())
	{
		return;
	}
	if (!InputSetup)
	{
		InputSetup = UEwigfelsInputSetup::Create(this);
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(DefaultMappingContext ? DefaultMappingContext.Get() : InputSetup->Context.Get(), UEwigfelsInputSetup::ContextPriority);
	}
}

void AEwigfelsCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Input)
	{
		UE_LOG(LogEwigfels, Error, TEXT("Figur: Enhanced Input fehlt (DefaultInput.ini)"));
		return;
	}
	if (!InputSetup)
	{
		InputSetup = UEwigfelsInputSetup::Create(this);
	}
	const UEwigfelsInputSetup* S = InputSetup;
	if (bUseBuiltInMovementInput)
	{
		Input->BindAction(S->Move, ETriggerEvent::Triggered, this, &AEwigfelsCharacter::InputMove);
		Input->BindAction(S->Jump, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputJump);
		Input->BindAction(S->Jump, ETriggerEvent::Completed, this, &AEwigfelsCharacter::InputJumpReleased);
		Input->BindAction(S->Sprint, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSprint);
		Input->BindAction(S->Sprint, ETriggerEvent::Completed, this, &AEwigfelsCharacter::InputSprint);
	}
	Input->BindAction(S->Dodge, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputDodge);
	Input->BindAction(S->CastBasic, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputCastBasic);
	Input->BindAction(S->Shield, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputShieldStart);
	Input->BindAction(S->Shield, ETriggerEvent::Completed, this, &AEwigfelsCharacter::InputShieldEnd);
	Input->BindAction(S->Spell1, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell1);
	Input->BindAction(S->Spell2, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell2);
	Input->BindAction(S->Spell3, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell3);
	Input->BindAction(S->Spell4, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell4);
	Input->BindAction(S->Spell5, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell5);
	Input->BindAction(S->Spell6, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell6);
	Input->BindAction(S->Set1, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSet1);
	Input->BindAction(S->Set2, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSet2);
	Input->BindAction(S->Set3, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSet3);
	Input->BindAction(S->Set4, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSet4);
	Input->BindAction(S->SetCycle, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSetCycle);
	Input->BindAction(S->SpellLayer, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpellLayerStart);
	Input->BindAction(S->SpellLayer, ETriggerEvent::Completed, this, &AEwigfelsCharacter::InputSpellLayerEnd);
	Input->BindAction(S->LockOn, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputLockOn);
	Input->BindAction(S->SwitchTarget, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSwitchTarget);
	Input->BindAction(S->Interact, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputInteract);
	Input->BindAction(S->ToggleHelp, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputToggleHelp);
	Input->BindAction(S->Finisher, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputFinisher);
	Input->BindAction(S->Spellbook, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpellbook);
	Input->BindAction(S->Journal, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputJournal);
	Input->BindAction(S->Map, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputMap);
	Input->BindAction(S->Bag, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputBag);
	Spellbook->BindInput(Input);
	PlayerInputComponent->BindKey(EKeys::Escape, IE_Pressed, this, &AEwigfelsCharacter::InputPauseMenu);
	// Umsehen immer von hier, auch wenn ein Blueprint die Bewegung selbst steuert (dessen Umsehen wird verworfen)
	Input->BindAction(S->Look, ETriggerEvent::Triggered, this, &AEwigfelsCharacter::InputLook);
	Input->BindAction(S->Look, ETriggerEvent::Triggered, this, &AEwigfelsCharacter::InputLookMouseExtra);
	Input->BindAction(S->LookStick, ETriggerEvent::Triggered, this, &AEwigfelsCharacter::InputLookStickExtra);
	Input->BindAction(S->LookStick, ETriggerEvent::Completed, this, &AEwigfelsCharacter::InputLookStickExtra);
	// Jede Taste meldet das Gerät (Controller oder Maus/Tastatur), ohne sie zu verschlucken
	// Enhanced Input sperrt BindKey (= delete), die Basisklasse UInputComponent kann es noch
	FInputKeyBinding& AnyKey = static_cast<UInputComponent*>(Input)->BindKey(EKeys::AnyKey, IE_Pressed, this, &AEwigfelsCharacter::InputAnyKey);
	AnyKey.bConsumeInput = false;
}

void AEwigfelsCharacter::SetGameplayInputBlocked(bool bBlocked)
{
	bInputBlocked = bBlocked;
	if (bBlocked)
	{
		if (UEwigfelsCharacterMovementComponent* Move = GetEwigfelsMovement())
		{
			Move->SetSprinting(false);
		}
		Caster->RequestShield(false);
		LockOn->Release();
		InputSpellLayerEnd();
	}
}

void AEwigfelsCharacter::InputMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (bInputBlocked || !Controller || Combat->IsDead())
	{
		return;
	}
	const FRotator Yaw(0.f, Controller->GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::X), Axis.Y);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), Axis.X);
	if (Axis.SizeSquared() > 0.25f && GetVelocity().SizeSquared2D() > FMath::Square(200.f))
	{
		NoteTutorialStep(StepMove);
	}
}

void AEwigfelsCharacter::InputLook(const FInputActionValue& Value)
{
	if (bInputBlocked || LockOn->GetTarget() || DialogueCamera->IsDialogueActive())
	{
		return;
	}
	// Maus 1:1 ohne Beschleunigung
	const FVector2D Axis = Value.Get<FVector2D>();
	TGuardValue<bool> Guard(bOwnLook, true);
	AddControllerYawInput(Axis.X * MouseSensitivity);
	AddControllerPitchInput(-Axis.Y * MouseSensitivity * (UEwigfelsSettings::Get()->bInvertLookY ? -1.f : 1.f));
}

void AEwigfelsCharacter::AddControllerYawInput(float Val)
{
	if (bOwnLook)
	{
		Super::AddControllerYawInput(AimAssist->FilterLook(Val));
	}
}

void AEwigfelsCharacter::AddControllerPitchInput(float Val)
{
	if (bOwnLook)
	{
		Super::AddControllerPitchInput(AimAssist->FilterLook(Val));
	}
}

void AEwigfelsCharacter::InputJump()
{
	if (DialogueRunner->IsActive())
	{
		DialogueRunner->Advance();
		return;
	}
	if (bInputBlocked || !Combat->CanAct())
	{
		return;
	}
	Jump();
	NoteTutorialStep(StepJump);
}

void AEwigfelsCharacter::InputJumpReleased()
{
	StopJumping();
}

void AEwigfelsCharacter::InputSprint(const FInputActionValue& Value)
{
	if (UEwigfelsCharacterMovementComponent* Move = GetEwigfelsMovement())
	{
		Move->SetSprinting(Value.Get<bool>() && !bInputBlocked);
	}
}

void AEwigfelsCharacter::InputDodge()
{
	if (bInputBlocked || !Combat->CanAct() || !GetCharacterMovement()->IsMovingOnGround() || IsDodging())
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - LastDodgeTime < DodgeCooldown)
	{
		return;
	}
	if (Caster->GetAtem() < DodgeAtemCost)
	{
		ShowMessage(LOCTEXT("NoAtemDodge", "Kein Atem zum Ausweichen"), FLinearColor(0.45f, 0.7f, 1.f));
		return;
	}
	FVector Dir = GetLastMovementInputVector().GetSafeNormal2D();
	if (Dir.IsNearlyZero())
	{
		Dir = GetActorForwardVector();
	}
	LastDodgeTime = Now;
	if (!HasAuthority())
	{
		StartDodge(Dir); // Vorhersage
		PlayDodgeFx(Dir);
	}
	Server_Dodge(Dir);
	NoteTutorialStep(StepDodge);
}

void AEwigfelsCharacter::Server_Dodge_Implementation(FVector_NetQuantizeNormal Direction)
{
	if (!Combat->CanAct() || IsDodging() || !Caster->TrySpendAtem(DodgeAtemCost))
	{
		return; // der Client korrigiert sich über die normale Bewegungskorrektur
	}
	Caster->CancelForDefense();
	Caster->RequestShield(false);
	Combat->SetInvulnerableFor(DodgeInvulnerability);
	StartDodge(FVector(Direction).GetSafeNormal2D());
	Multicast_DodgeFx(Direction);
}

void AEwigfelsCharacter::Multicast_DodgeFx_Implementation(FVector_NetQuantizeNormal Direction)
{
	// Der eigene Client hat schon bei der Eingabe gerollt
	if (HasAuthority() || !IsLocallyControlled())
	{
		PlayDodgeFx(FVector(Direction).GetSafeNormal2D());
	}
}

void AEwigfelsCharacter::PlayDodgeFx(const FVector& Direction)
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	USceneComponent* Body = (GetMesh() && GetMesh()->GetSkeletalMeshAsset()) ? static_cast<USceneComponent*>(GetMesh()) : PlaceholderBody.Get();
	DodgeRoll->PlayRoll(Direction, DodgeDuration, Body);
	UEwigfelsSoundSubsystem::PlayAt(GetWorld(), TEXT("Ausweichen"), GetActorLocation());
	// Bewusst ohne Lichtblitz: die Scheibe am Boden überstrahlte die Figur
}

void AEwigfelsCharacter::StartDodge(const FVector& Direction)
{
	TSharedPtr<FRootMotionSource_ConstantForce> Force = MakeShared<FRootMotionSource_ConstantForce>();
	Force->InstanceName = DodgeSourceName;
	Force->AccumulateMode = ERootMotionAccumulateMode::Override;
	Force->Priority = 5;
	Force->Force = Direction * (DodgeDistance / DodgeDuration);
	Force->Duration = DodgeDuration;
	Force->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::ClampVelocity;
	Force->FinishVelocityParams.ClampVelocity = GetCharacterMovement()->MaxWalkSpeed;
	GetCharacterMovement()->ApplyRootMotionSource(Force);
}

bool AEwigfelsCharacter::IsDodging() const
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (!Move)
	{
		return false;
	}
	// GetRootMotionSource ist nicht const, darum selbst suchen
	for (const TSharedPtr<FRootMotionSource>& Source : Move->CurrentRootMotion.RootMotionSources)
	{
		if (Source.IsValid() && Source->InstanceName == DodgeSourceName)
		{
			return true;
		}
	}
	return false;
}

void AEwigfelsCharacter::InputCastBasic()
{
	CastSlot(0);
}

void AEwigfelsCharacter::CastSlot(int32 Slot)
{
	if (DialogueRunner->IsActive())
	{
		// Im Gespräch: Klick/RT = weiter, 1–6 = Antwort
		Slot == 0 ? DialogueRunner->Advance() : DialogueRunner->Choose(Slot - 1);
		return;
	}
	if (bInputBlocked || Combat->IsDead())
	{
		return;
	}
	// Ziel: Lock-On, sonst der Gegner an der Bildmitte, sonst der nächste weiter außen im Bild
	AActor* Target = LockOn->GetTarget();
	if (!Target)
	{
		Target = AimAssist->GetTarget() ? AimAssist->GetTarget() : LockOn->FindSoftTarget(CastCone);
	}
	Caster->SetAimTarget(Target);
	Caster->RequestCastSlot(Slot);
}

// --- Zauber-Sets ----------------------------------------------------------

void AEwigfelsCharacter::SelectSet(int32 SetIndex)
{
	if (DialogueRunner->IsActive())
	{
		// Steuerkreuz: oben/links = vorige Antwort, unten/rechts = nächste
		DialogueRunner->MoveSelection(SetIndex == 0 || SetIndex == 3 ? -1 : 1);
		return;
	}
	if (bInputBlocked || Combat->IsDead() || SetIndex == Caster->GetActiveSet())
	{
		return;
	}
	Caster->RequestSelectSet(SetIndex);
	LastSetSwitchTime = GetWorld()->GetRealTimeSeconds();
}

void AEwigfelsCharacter::InputSetCycle(const FInputActionValue& Value)
{
	const float Axis = Value.Get<float>();
	if (FMath::IsNearlyZero(Axis))
	{
		return;
	}
	if (DialogueRunner->IsActive())
	{
		DialogueRunner->MoveSelection(Axis > 0.f ? -1 : 1);
		return;
	}
	// Rad nach oben = voriges Set, nach unten = nächstes (wie Waffenwechsel üblich)
	const int32 Count = UEwigfelsSpellCasterComponent::SetCount;
	SelectSet((Caster->GetActiveSet() + (Axis > 0.f ? Count - 1 : 1)) % Count);
}

void AEwigfelsCharacter::InputSpellLayerStart()
{
	if (bSpellLayerHeld || !InputSetup || !InputSetup->LayerContext)
	{
		return;
	}
	const APlayerController* PC = Cast<APlayerController>(Controller);
	UEnhancedInputLocalPlayerSubsystem* Subsystem = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
	if (Subsystem)
	{
		Subsystem->AddMappingContext(InputSetup->LayerContext, UEwigfelsInputSetup::LayerPriority);
	}
	bSpellLayerHeld = true;
}

void AEwigfelsCharacter::InputSpellLayerEnd()
{
	if (!bSpellLayerHeld)
	{
		return;
	}
	bSpellLayerHeld = false;
	const APlayerController* PC = Cast<APlayerController>(Controller);
	UEnhancedInputLocalPlayerSubsystem* Subsystem = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
	if (Subsystem && InputSetup && InputSetup->LayerContext)
	{
		Subsystem->RemoveMappingContext(InputSetup->LayerContext);
	}
}

void AEwigfelsCharacter::InputPauseMenu()
{
	const APlayerController* PC = GetController<APlayerController>();
	UEwigfelsTitleMenuSubsystem* Menu = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr;
	if (Menu && bMenuFree) // sonst schließt Esc gerade etwas anderes
	{
		Menu->OpenPause();
	}
}

void AEwigfelsCharacter::InputSpellbook()
{
	InputSpellLayerEnd();
	Spellbook->Toggle();
}

void AEwigfelsCharacter::InputJournal()
{
	if (bShowHelp && bUsingGamepad) // View blendet zuerst die Steuerung wieder aus
	{
		bShowHelp = false;
		return;
	}
	const APlayerController* PC = GetController<APlayerController>();
	if (UEwigfelsJournalSubsystem* Journal = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsJournalSubsystem>() : nullptr)
	{
		Journal->Open(UEwigfelsJournalSubsystem::EPage::Quests);
	}
}

void AEwigfelsCharacter::InputMap()
{
	const APlayerController* PC = GetController<APlayerController>();
	if (UEwigfelsJournalSubsystem* Journal = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsJournalSubsystem>() : nullptr)
	{
		Journal->Open(UEwigfelsJournalSubsystem::EPage::Map);
	}
}

void AEwigfelsCharacter::InputBag()
{
	const APlayerController* PC = GetController<APlayerController>();
	if (UEwigfelsJournalSubsystem* Journal = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsJournalSubsystem>() : nullptr)
	{
		Journal->Open(UEwigfelsJournalSubsystem::EPage::Bag);
	}
}

void AEwigfelsCharacter::InputLookMouseExtra(const FInputActionValue& Value)
{
	const FVector2D Delta = Value.Get<FVector2D>();
	if (Delta.SizeSquared() > 4.f)
	{
		SetUsingGamepad(false);
	}
	if (!LockOn->GetTarget() || bInputBlocked)
	{
		TargetFlick = 0.f;
		return;
	}
	// Lock-On: schneller seitlicher Ruck wechselt das Ziel; langsames Wandern klingt ab
	const float Now = GetWorld()->GetRealTimeSeconds();
	TargetFlick = TargetFlick * FMath::Exp(-8.f * GetWorld()->GetDeltaSeconds()) + Delta.X;
	if (FMath::Abs(TargetFlick) > TargetFlickThreshold && Now - LastTargetFlickTime > 0.35f)
	{
		LockOn->Switch(TargetFlick > 0.f ? 1 : -1);
		LastTargetFlickTime = Now;
		TargetFlick = 0.f;
	}
}

void AEwigfelsCharacter::InputLookStickExtra(const FInputActionValue& Value)
{
	const FVector2D Stick = Value.Get<FVector2D>();
	LookStick = Stick;
	if (Stick.SizeSquared() > 0.09f)
	{
		SetUsingGamepad(true);
	}
	if (FMath::Abs(Stick.X) < 0.4f)
	{
		bStickFlickArmed = true;
	}
	if (LockOn->GetTarget() && !bInputBlocked && bStickFlickArmed && FMath::Abs(Stick.X) > 0.8f)
	{
		LockOn->Switch(Stick.X > 0.f ? 1 : -1);
		bStickFlickArmed = false;
	}
}

void AEwigfelsCharacter::InputAnyKey(FKey Key)
{
	if (Key.IsGamepadKey())
	{
		SetUsingGamepad(true);
	}
	else if (Key.IsMouseButton() || !Key.IsAnalog())
	{
		SetUsingGamepad(false);
	}
}

void AEwigfelsCharacter::SetUsingGamepad(bool bGamepad)
{
	if (bUsingGamepad == bGamepad)
	{
		return;
	}
	bUsingGamepad = bGamepad;
}

void AEwigfelsCharacter::UpdateInputDevice()
{
	// Linker Stick zählt auch (Laufen allein drückt keine Taste)
	if (const APlayerController* PC = Cast<APlayerController>(Controller))
	{
		const FVector2D Left(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX), PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY));
		if (Left.SizeSquared() > 0.16f)
		{
			SetUsingGamepad(true);
		}
	}
}

void AEwigfelsCharacter::InputShieldStart()
{
	if (!bInputBlocked)
	{
		Caster->RequestShield(true);
	}
}

void AEwigfelsCharacter::InputShieldEnd()
{
	Caster->RequestShield(false);
}

void AEwigfelsCharacter::InputLockOn()
{
	if (!bInputBlocked)
	{
		LockOn->Toggle();
	}
}

void AEwigfelsCharacter::InputSwitchTarget(const FInputActionValue& Value)
{
	const float Axis = Value.Get<float>();
	if (!FMath::IsNearlyZero(Axis))
	{
		LockOn->Switch(Axis > 0.f ? 1 : -1);
	}
}

void AEwigfelsCharacter::InputInteract()
{
	if (DialogueRunner->IsActive())
	{
		DialogueRunner->Advance();
		return;
	}
	if (DialogueCamera->IsDialogueActive())
	{
		DialogueCamera->Advance();
		return;
	}
	AActor* Focus = FocusedInteractable.Get();
	if (!bInputBlocked && Focus && Focus->Implements<UEwigfelsInteractable>())
	{
		IEwigfelsInteractable::Execute_Interact(Focus, this);
	}
}

void AEwigfelsCharacter::InputToggleHelp()
{
	bShowHelp = !bShowHelp;
}

void AEwigfelsCharacter::HandleLockOnChanged(AActor* NewTarget)
{
	Caster->SetAimTarget(NewTarget);
}

void AEwigfelsCharacter::Server_SetLockedOn_Implementation(bool bLocked)
{
	bLockedOnReplicated = bLocked;
}

FVector AEwigfelsCharacter::ComputeAimPoint() const
{
	if (const AActor* Target = LockOn->GetTarget())
	{
		return Target->GetActorLocation();
	}
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return GetActorLocation() + GetActorForwardVector() * 3000.f;
	}
	FVector ViewLoc;
	FRotator ViewRot;
	PC->GetPlayerViewPoint(ViewLoc, ViewRot);
	const FVector Dir = ViewRot.Vector();
	// Ab der Figur messen, damit nichts zwischen Kamera und Figur getroffen wird
	const float Skip = FVector::DotProduct(GetActorLocation() - ViewLoc, Dir);
	const FVector Start = ViewLoc + Dir * FMath::Max(0.f, Skip);
	const FVector End = ViewLoc + Dir * 12000.f;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsAim), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		return Hit.ImpactPoint;
	}
	return End;
}

// ---------------------------------------------------------------------------
// Tick

void AEwigfelsCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateRotationMode();
	UpdateBodyMontage();
	UpdateHitReact();
	bMenuFree = !bInputBlocked && !Spellbook->IsOpen() && !DialogueCamera->IsDialogueActive();
	if (IsLocallyControlled() && IsPlayerControlled())
	{
		UpdateLook(DeltaSeconds);
		UpdateCamera(DeltaSeconds);
		UpdateCameraFade();
		UpdateCameraPunch(DeltaSeconds);
		UpdateInteractFocus();
		UpdateInputDevice();
	}
	// Magische Landung: Beginn erkennen (Server + eigener Client rechnen sie in der Bewegung aus)
	if (const UEwigfelsCharacterMovementComponent* Move = GetEwigfelsMovement())
	{
		const bool bCatching = Move->IsFallCatching();
		if (bCatching && !bWasFallCatching)
		{
			PlayFallCatchFx(false);
			if (HasAuthority())
			{
				Multicast_FallCatchFx();
			}
		}
		bWasFallCatching = bCatching;
	}
	// Platzhalter: Hände zeigen, solange gezaubert wird
	if (PlaceholderBody->IsActiveBody())
	{
		const bool bCasting = Caster->IsCasting() || GetWorld()->GetTimeSeconds() < LocalCastPoseUntil;
		const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(Caster->GetCastState().SpellId);
		PlaceholderBody->SetCastPose(bCasting || Caster->IsShieldUp() ? 1.f : 0.f,
			Spell ? Spell->Visual.Color : FLinearColor(1.f, 0.85f, 0.5f), Caster->IsShieldUp() || (Spell && Spell->bTwoHanded));
		if (PlaceholderBody->IsPlayingDeath() && !Combat->IsDead())
		{
			PlaceholderBody->Revive();
		}
	}
}

void AEwigfelsCharacter::UpdateRotationMode()
{
	const UCharacterMovementComponent* Walk = GetCharacterMovement();
	// Im Kampf im Stand dem Gegner zugewandt, beim Laufen frei
	const bool bFaceFoe = IsLocallyControlled() && (LockOn->GetTarget() || (AimAssist->IsFighting() && Walk->GetCurrentAcceleration().IsNearlyZero() && GetVelocity().SizeSquared2D() < FMath::Square(40.0)));
	if (IsLocallyControlled() && bFaceFoe != bLockedOnReplicated)
	{
		bLockedOnReplicated = bFaceFoe;
		Server_SetLockedOn(bFaceFoe);
	}
	const bool bLocked = bLockedOnReplicated;
	const bool bCasting = Caster->IsCasting() || GetWorld()->GetTimeSeconds() < LocalCastPoseUntil;
	const bool bDodging = IsDodging() || IsHitReacting(); // Rolle und Wurf behalten ihre Richtung
	const bool bFacing = !bDodging && (bLocked || bCasting || Caster->IsShieldUp());
	bStrafing = bFacing || (bTurnWithCamera && !bDodging);
	GetCharacterMovement()->bOrientRotationToMovement = !bStrafing;
	GetCharacterMovement()->bUseControllerDesiredRotation = bStrafing;
	SetBlueprintStrafe(bStrafing, bFacing && GetVelocity().SizeSquared2D() < FMath::Square(40.0));
	if (UEwigfelsCharacterMovementComponent* Move = GetEwigfelsMovement())
	{
		Move->FacingYaw.Reset();
		if (bFacing)
		{
			// Zum Ziel hin, sonst dorthin, wohin die Kamera schaut
			const AActor* Target = bFaceFoe && !bCasting ? AimAssist->GetTarget() : Caster->GetAimTarget();
			const UEwigfelsCombatComponent* Other = UEwigfelsCombatComponent::Find(Target);
			const bool bAtTarget = (bLocked || bCasting) && Other && !Other->IsDead();
			Move->FacingYaw = bAtTarget ? (Target->GetActorLocation() - GetActorLocation()).Rotation().Yaw : GetControlRotation().Yaw;
		}
	}
}

void AEwigfelsCharacter::SetBlueprintStrafe(bool bStrafe, bool bTurnInPlace)
{
	// Der Blueprint des Beispielprojekts setzt Drehung und Schrittart jedes Bild aus seinem Eingabe-Zustand; ohne das hier drehte er die Figur immer mit der Kamera
	if (!bStrafeSearched)
	{
		bStrafeSearched = true;
		if (const FStructProperty* State = CastField<FStructProperty>(GetClass()->FindPropertyByName(TEXT("CharacterInputState"))))
		{
			for (TFieldIterator<FBoolProperty> It(State->Struct); It; ++It)
			{
				if (It->GetName().StartsWith(TEXT("WantsToStrafe")))
				{
					StrafeProperty = *It;
					StrafeContainer = State->ContainerPtrToValuePtr<void>(this);
				}
				else if (It->GetName().StartsWith(TEXT("WantsToAim")))
				{
					AimProperty = *It;
				}
			}
		}
	}
	if (StrafeProperty)
	{
		StrafeProperty->SetPropertyValue_InContainer(StrafeContainer, bStrafe);
	}
	if (AimProperty && StrafeContainer)
	{
		// Nur beim "Zielen" setzt der Animations-Blueprint im Stand die Füße nach, sonst bleibt der Körper verdreht stehen
		AimProperty->SetPropertyValue_InContainer(StrafeContainer, bTurnInPlace);
	}
}

void AEwigfelsCharacter::DetectExternalCamera()
{
	// Nach Klassenname suchen, damit das Modul nicht vom GameplayCameras-Plugin abhängt
	TInlineComponentArray<UActorComponent*> Components(this);
	for (const UActorComponent* Comp : Components)
	{
		if (Comp && Comp->GetClass()->GetName().Contains(TEXT("GameplayCameraComponent")))
		{
			if (!bUseBlueprintCamera)
			{
				// Eigene Schulterkamera statt der des Beispielprojekts
				const_cast<UActorComponent*>(Comp)->SetAutoActivate(false);
				const_cast<UActorComponent*>(Comp)->Deactivate();
				FollowCamera->Activate(true);
				UE_LOG(LogEwigfels, Log, TEXT("Figur: Kamera des Blueprints abgeschaltet, eigene Schulterkamera"));
				break;
			}
			bExternalCamera = true;
			break;
		}
	}
	if (bExternalCamera)
	{
		// FollowCamera bleibt bestehen (Probestart lief so), wird aber nicht mehr nachgeführt
		UE_LOG(LogEwigfels, Log, TEXT("Figur: Kamera kommt aus dem Blueprint (%s)"), *GetClass()->GetName());
	}
}

void AEwigfelsCharacter::UpdateLook(float DeltaSeconds)
{
	const bool bBlocked = bInputBlocked || LockOn->GetTarget() || DialogueCamera->IsDialogueActive() || Combat->IsDead();
	const UEwigfelsSettings* Settings = UEwigfelsSettings::Get();
	const float Deflection = FMath::Min(static_cast<float>(LookStick.Size()), 1.f);
	if (bBlocked || Deflection <= 0.f)
	{
		LookHeld = 0.f;
	}
	else
	{
		LookHeld += DeltaSeconds;
		NoLookTime = 0.f;
	}
	// Weiche Kurve: kleine Ausschläge fein, voller Ausschlag zügig; mit Beschleunigung läuft das Tempo an
	const float Accel = FMath::Clamp(Settings->CameraAcceleration, 0.f, 1.5f);
	const float Ramp = FMath::Lerp(1.f - 0.4f * Accel, 1.f, FMath::SmoothStep(0.f, 0.55f, LookHeld));
	const FVector2D Wish = bBlocked || Deflection <= 0.f ? FVector2D::ZeroVector
		: LookStick.GetSafeNormal() * (FMath::Pow(Deflection, 1.7f) * Ramp);
	LookSmooth = FMath::Vector2DInterpTo(LookSmooth, Wish, DeltaSeconds, 16.f);
	if (!LookSmooth.IsNearlyZero(0.001))
	{
		TGuardValue<bool> Guard(bOwnLook, true);
		const float Yaw = LookSmooth.X * GamepadLookRate * DeltaSeconds;
		const float Pitch = -LookSmooth.Y * GamepadLookRate * 0.6f * DeltaSeconds * (UEwigfelsSettings::Get()->bInvertLookY ? -1.f : 1.f);
		AddControllerYawInput(Yaw);
		AddControllerPitchInput(Pitch);
	}

	// Folgekamera: dreht beim Laufen langsam hinter die Figur (nur Controller, nicht im Kampf)
	NoLookTime += DeltaSeconds;
	const FVector Velocity = GetVelocity();
	if (!bBlocked && bUsingGamepad && Controller && NoLookTime > 0.9f && Velocity.SizeSquared2D() > FMath::Square(150.0)
		&& GetWorld()->GetTimeSeconds() > CombatViewUntil)
	{
		FRotator Control = Controller->GetControlRotation();
		const float Side = FMath::Sin(FMath::DegreesToRadians(FRotator::NormalizeAxis(Velocity.Rotation().Yaw - Control.Yaw)));
		const float Blend = FMath::Clamp((NoLookTime - 0.9f) / 0.8f, 0.f, 1.f);
		Control.Yaw += Side * 38.f * Blend * FMath::Clamp(Settings->FollowCameraSpeed, 0.f, 1.5f) * DeltaSeconds;
		Controller->SetControlRotation(Control);
	}
}

void AEwigfelsCharacter::UpdateCamera(float DeltaSeconds)
{
	if (bExternalCamera || DialogueCamera->IsDialogueActive())
	{
		return;
	}
	const UEwigfelsCharacterMovementComponent* Move = GetEwigfelsMovement();
	float TargetArm = DefaultArmLength;
	float TargetFov = DefaultFov;
	FVector TargetOffset = DefaultSocketOffset;
	if (Move && Move->IsSprinting())
	{
		TargetFov = DefaultFov + 5.f;
		TargetArm = DefaultArmLength + 25.f;
	}
	// Gegner in Sicht: ruhig etwas zurück, damit die Gruppe ins Bild passt
	if (AimAssist->IsFighting())
	{
		CombatViewUntil = GetWorld()->GetTimeSeconds() + 3.f;
	}
	if (GetWorld()->GetTimeSeconds() < CombatViewUntil)
	{
		TargetArm = DefaultArmLength + 95.f;
		TargetOffset = DefaultSocketOffset + FVector(0.f, 14.f, 10.f);
	}
	// Wer am Boden liegt, bleibt im Bild: Kamera sinkt mit und geht etwas zurück
	const bool bDown = bHitHeavy && IsHitReacting();
	if (bDown)
	{
		TargetArm = FMath::Max(TargetArm, 330.f) + 60.f;
	}
	CameraBoom->TargetOffset.Z = FMath::FInterpTo(CameraBoom->TargetOffset.Z, bDown ? -45.f : 58.f, DeltaSeconds, bDown ? 6.f : 3.5f);
	CameraBoom->TargetArmLength = FMath::FInterpTo(CameraBoom->TargetArmLength, TargetArm, DeltaSeconds, 3.f);
	CameraBoom->SocketOffset = FMath::VInterpTo(CameraBoom->SocketOffset, TargetOffset, DeltaSeconds, 3.f);
	FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView, TargetFov, DeltaSeconds, 6.f));
}

void AEwigfelsCharacter::UpdateCameraFade()
{
	// Schiebt eine Wand die Kamera in die Figur, wird die Figur für die eigene Sicht ausgeblendet statt von innen gezeigt
	FillLight->SetVisibility(true); // nur beim eigenen Spieler
	const APlayerController* PC = GetController<APlayerController>();
	const APlayerCameraManager* View = PC ? PC->PlayerCameraManager.Get() : nullptr;
	const FVector Off = View ? View->GetCameraLocation() - GetActorLocation() : FVector(1000.0);
	const bool bInside = View && View->GetViewTarget() == this && Off.Size2D() < (bBodyFaded ? 75.0 : 60.0) && FMath::Abs(Off.Z) < 120.0;
	if (bInside == bBodyFaded || !GetMesh())
	{
		return;
	}
	bBodyFaded = bInside;
	TArray<USceneComponent*> Parts;
	GetMesh()->GetChildrenComponents(true, Parts);
	Parts.Add(GetMesh());
	for (USceneComponent* Part : Parts)
	{
		if (UMeshComponent* Shape = Cast<UMeshComponent>(Part))
		{
			Shape->SetOwnerNoSee(bInside);
		}
	}
}

void AEwigfelsCharacter::UpdateInteractFocus()
{
	AActor* Best = nullptr;
	float BestScore = -FLT_MAX;
	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsInteract), false, this);
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	GetWorld()->OverlapMultiByObjectType(Overlaps, GetActorLocation(), FQuat::Identity, Objects, FCollisionShape::MakeSphere(280.f), Params);
	for (const FOverlapResult& O : Overlaps)
	{
		AActor* A = O.GetActor();
		if (!A || A == this || !A->Implements<UEwigfelsInteractable>())
		{
			continue;
		}
		const FVector To = (A->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (IEwigfelsInteractable::Execute_GetInteractPrompt(A).IsEmpty())
		{
			continue; // gerade nichts zu tun: soll anderes nicht verdecken
		}
		const AEwigfelsStoryNPC* Npc = Cast<AEwigfelsStoryNPC>(A);
		const float Score = FVector::DotProduct(GetActorForwardVector(), To) - FVector::Dist(A->GetActorLocation(), GetActorLocation()) / 280.f
			- (Npc && !Npc->CanTalk() ? 3.f : 0.f); // Plaudern kommt nach allem, was zur Aufgabe gehört
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = A;
		}
	}
	FocusedInteractable = Best;
}

void AEwigfelsCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	LandHitReact();
	if (const UEwigfelsCharacterMovementComponent* Move = GetEwigfelsMovement())
	{
		if (Move->IsFallCatching()) // wird erst nach Landed zurückgesetzt
		{
			PlayFallCatchFx(true);
		}
	}
	if (PlaceholderBody->IsActiveBody())
	{
		PlaceholderBody->PlayHit(); // kleiner Federeffekt beim Landen
	}
}

// ---------------------------------------------------------------------------
// Rückmeldungen

void AEwigfelsCharacter::PlayBodyMontage(UAnimMontage* UpperBody, float Rate)
{
	PlayAnimMontage(UpperBody, Rate);
	StandingMontage = nullptr;
	UAnimInstance* Anim = GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (Anim && GetVelocity().IsNearlyZero(20.f) && GetCharacterMovement()->IsMovingOnGround())
	{
		// Im Stehen läuft dieselbe Bewegung auch für Hüfte und Beine mit (DefaultSlot, eigene Slotgruppe)
		const FString Path = UpperBody->GetOutermost()->GetName() + TEXT("_Stand");
		StandingMontage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(Path + TEXT(".") + FPackageName::GetShortName(Path))));
		if (StandingMontage)
		{
			Anim->Montage_Play(StandingMontage, Rate);
		}
	}
}

void AEwigfelsCharacter::UpdateBodyMontage()
{
	if (StandingMontage && (!GetVelocity().IsNearlyZero(20.f) || !GetCharacterMovement()->IsMovingOnGround()))
	{
		StopAnimMontage(StandingMontage);
		StandingMontage = nullptr;
	}
}

void AEwigfelsCharacter::PlaySpellMontage(FName SpellId, uint8 ChainIndex, float CastTime)
{
	const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(SpellId);
	if (!Spell || !GetMesh() || !GetMesh()->GetAnimInstance())
	{
		return;
	}
	// Reihenfolge: eigene Montage der Weise, sonst Montage ihrer Fingergeste (Zweitwirkung = Geste "slam")
	const bool bRecast = Spell->RecastWindow > 0.f && ChainIndex == 1;
	UAnimMontage* Montage = bRecast ? nullptr : Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(Spell->Visual.Montage));
	if (!Montage)
	{
		const FName Gesture = bRecast ? FName(TEXT("slam")) : Spell->Visual.Gesture;
		if (!bRecast && EwigfelsSpells::CastHandFor(*Spell, ChainIndex) == EEwigfelsCastHand::Left)
		{
			// Gespiegelte Geste (create_left_gestures.py), fehlt sie: normale rechte Geste
			Montage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(EwigfelsSpells::GestureMontagePath(FName(*(Gesture.ToString() + TEXT("_L"))))));
		}
		if (!Montage)
		{
			Montage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(EwigfelsSpells::GestureMontagePath(Gesture)));
		}
	}
	if (Montage)
	{
		// Die Gesten lösen bei 0,30 s aus (Scripts/Blender/zauber_gesten.py): Tempo so wählen, dass das auf die Zauberzeit fällt
		constexpr float GestureRelease = 0.3f;
		const float Speed = CastTime > 0.05f ? GestureRelease / CastTime : Combat->GetActionSpeedMultiplier();
		PlayBodyMontage(Montage, FMath::Clamp(Speed, 0.6f, 2.f));
	}
}

void AEwigfelsCharacter::HandleCastStarted(FName SpellId, uint8 ChainIndex, float CastTime)
{
	LocalCastPoseUntil = GetWorld()->GetTimeSeconds() + CastTime + 0.3f;
	PlaySpellMontage(SpellId, ChainIndex, CastTime);
	if (IsLocallyControlled())
	{
		// Zauberwort kurz einblenden (nur beim ersten Kettenglied, sonst flackert es beim Funkenstoß)
		const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(SpellId);
		if (Spell && ChainIndex == 0 && !Spell->Incantation.IsEmpty())
		{
			ShowMessage(Spell->Incantation, Spell->Visual.GlowColor, 0.9f);
		}

		// Beim Zaubern sofort zur Kamera drehen (sonst fliegt der erste Schuss seitlich weg)
		if (const AController* C = GetController())
		{
			const FRotator Yaw(0.f, C->GetControlRotation().Yaw, 0.f);
			if (LockOn->GetTarget() == nullptr && FMath::Abs(FRotator::NormalizeAxis(Yaw.Yaw - GetActorRotation().Yaw)) > 60.f)
			{
				SetActorRotation(Yaw);
			}
		}
		NoteTutorialStep(TEXT("cast"));
	}
}

void AEwigfelsCharacter::HandleImpactFx(FName SpellId, FVector Location, FVector Normal, bool bBig)
{
	// Schwerer Aufprall in der Nähe: Kamera zittert (nur lokal)
	if (!IsLocallyControlled())
	{
		return;
	}
	if (FVector::DistSquared(Location, GetActorLocation()) < FMath::Square(2500.f))
	{
		AddCameraShake(bBig ? 1.1f : 0.5f, bBig ? 0.4f : 0.2f);
	}
}

void AEwigfelsCharacter::HandleSpellReleased(FName SpellId, FVector Origin, FVector Direction)
{
	if (const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(SpellId))
	{
		EwigfelsSpellVisuals::PlayRelease(GetWorld(), *Spell, Origin, Direction, this);
	}
}

void AEwigfelsCharacter::HandleCastFailed(FName SpellId, EEwigfelsCastFailReason Reason)
{
	LocalCastPoseUntil = 0.f;
	StopAnimMontage();
	if (!IsLocallyControlled())
	{
		return;
	}
	switch (Reason)
	{
	case EEwigfelsCastFailReason::NoAtem:
		ShowMessage(LOCTEXT("NoAtem", "Kein Atem"), FLinearColor(0.45f, 0.7f, 1.f));
		break;
	case EEwigfelsCastFailReason::Cooldown:
		ShowMessage(LOCTEXT("Cooldown", "Siegel lädt noch"), FLinearColor(0.8f, 0.8f, 0.85f), 0.8f);
		break;
	case EEwigfelsCastFailReason::CannotAct:
		ShowMessage(LOCTEXT("CannotAct", "Gerade nicht möglich"), FLinearColor(0.8f, 0.8f, 0.85f), 0.8f);
		break;
	default:
		break;
	}
}

void AEwigfelsCharacter::HandleShieldChanged(bool bUp)
{
	const FEwigfelsSpellDef* Shield = Caster->FindSpellDef(Caster->ShieldSpell);
	if (ShieldFx)
	{
		// Platten zerspringen (Release-Effekt) an der Stelle, an der der Schild gerade stand
		if (Shield)
		{
			if (UNiagaraComponent* Break = EwigfelsSpellVisuals::SpawnNiagaraAt(GetWorld(), Shield->Visual.ReleaseNiagara, ShieldFx->GetComponentLocation(), ShieldFx->GetComponentRotation(),
				Shield->Visual.Color, Shield->Visual.Scale, Shield->Visual.GlowColor, Shield->Visual.SparkColor))
			{
				Break->SetWorldScale3D(ShieldFx->GetComponentScale());
			}
		}
		ShieldFx->DestroyComponent();
		ShieldFx = nullptr;
	}
	// Gewölbter Schild aus Lichtplatten (NS_glockenschild) vor der Figur; fehlt er, das Mesh-Sechseck vor der Figur (Schutz = blau)
	if (bUp && Shield && GetNetMode() != NM_DedicatedServer)
	{
		// An der Wurzel statt an HandShield: dessen Ausblenden würde den Effekt mit verstecken
		ShieldFx = EwigfelsSpellVisuals::SpawnNiagaraAttached(RootComponent, Shield->Visual.Niagara,
			UEwigfelsHandShieldComponent::ProtectColor, Shield->Visual.Scale, Shield->Visual.GlowColor * 0.6f, Shield->Visual.SparkColor); // gedämpft: man soll hindurchsehen
		if (ShieldFx)
		{
			ShieldFx->SetRelativeLocation(FVector(60.0, 0.0, 6.0)); // die Platten wölben sich von hier aus nach vorn
			// Flacher als gebaut: sonst reicht der Rand bis hinter den Kopf und die Platten schneiden durchs Gesicht
			ShieldFx->SetRelativeScale3D(ShieldFx->GetRelativeScale3D() * FVector(0.75, 1.0, 1.0));
		}
	}
	HandShield->SetShieldUp(bUp && !ShieldFx);

	// Linke Hand nach vorn halten, solange der Schild steht (Montage bleibt auf ihrer letzten Pose stehen)
	UAnimInstance* Anim = GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (UAnimMontage* Hold = Anim ? Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(ShieldHoldMontage)) : nullptr)
	{
		if (bUp)
		{
			PlayBodyMontage(Hold, 1.f);
		}
		else
		{
			Anim->Montage_Stop(0.25f, Hold);
			if (StandingMontage)
			{
				Anim->Montage_Stop(0.25f, StandingMontage);
				StandingMontage = nullptr;
			}
		}
	}
}

void AEwigfelsCharacter::HandleParried(AActor* Attacker, FVector Location)
{
	const FEwigfelsSpellDef* Shield = Caster->FindSpellDef(Caster->ShieldSpell);
	const FLinearColor Color = UEwigfelsHandShieldComponent::ProtectColor;
	HandShield->Pulse(1.f);
	// Aufblitzen am Schild (vorne), nicht um den ganzen Körper
	const FVector At = HandShield->GetComponentLocation();
	if (!Shield || !EwigfelsSpellVisuals::SpawnNiagaraAt(GetWorld(), Shield->Visual.ImpactNiagara, At, GetActorRotation(), Color, 1.f))
	{
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), At, GetActorRotation(), FLinearColor(0.85f, 0.95f, 1.f),
			FVector(0.05f, 0.3f, 0.3f), FVector(0.1f, 1.8f, 1.8f), 0.25f, 20000.f, 900.f);
	}
	if (IsLocallyControlled())
	{
		ShowMessage(LOCTEXT("Parry", "Reinschein!"), FLinearColor(1.f, 0.95f, 0.7f), 1.f);
	}
}

void AEwigfelsCharacter::HandleHitFeedback(float Amount, FVector Location, EEwigfelsHitResult Result, AActor* InstigatorActor)
{
	if (IsLocallyControlled() && (Result == EEwigfelsHitResult::Hit || Result == EEwigfelsHitResult::Blocked) && Amount > 0.f)
	{
		AddCameraPunch(-FMath::Clamp(Amount * 0.08f, 0.4f, 2.2f), FMath::FRandRange(-0.6f, 0.6f));
	}
	if (Result == EEwigfelsHitResult::Hit && Amount > 0.f && InstigatorActor && InstigatorActor != this)
	{
		HurtTime = GetWorld()->GetTimeSeconds();
		HurtFrom = (InstigatorActor->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	}
	if (Result == EEwigfelsHitResult::Hit || Result == EEwigfelsHitResult::Blocked || Result == EEwigfelsHitResult::Killed)
	{
		PlaceholderBody->PlayHit();
	}
	if (Result == EEwigfelsHitResult::Hit)
	{
		ReactToDamage(Amount, InstigatorActor);
	}
	if (Result == EEwigfelsHitResult::Blocked)
	{
		HandShield->Pulse(0.45f);
	}
	if (IsLocallyControlled() && Result == EEwigfelsHitResult::Ignored && Amount <= 0.f && IsDodging())
	{
		ShowMessage(LOCTEXT("Dodged", "Ausgewichen"), FLinearColor(0.7f, 0.85f, 1.f), 0.6f);
	}
}

void AEwigfelsCharacter::HandleBeamFired(FName SpellId, FVector Start, FVector End, bool bHitTarget, uint8 ChainIndex)
{
	if (!IsLocallyControlled())
	{
		return;
	}
	const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(SpellId);
	const bool bStrong = Spell && Spell->Delivery.Chain > 1 && ChainIndex + 1 >= Spell->Delivery.Chain;
	// Rückstoß nach oben, abwechselnd leicht links/rechts; der dritte Schlag und Treffer knallen mehr
	const float Side = (ChainIndex % 2 == 0) ? 1.f : -1.f;
	AddCameraPunch((bStrong ? 1.6f : 0.7f) * (bHitTarget ? 1.25f : 1.f), Side * (bStrong ? 0.5f : 0.25f));
	AddCameraShake(bStrong ? 0.9f : 0.25f, bStrong ? 0.35f : 0.16f);
	EwigfelsSpellVisuals::FlashScreen(GetWorld(), bStrong ? 0.2f : 0.07f, bStrong ? 0.07f : 0.04f);
}

void AEwigfelsCharacter::AddCameraShake(float AmplitudeDeg, float Seconds)
{
	const float Strength = CameraPunchStrength * UEwigfelsSettings::Get()->CameraShake;
	if (Strength <= 0.f)
	{
		return;
	}
	const float Remaining = ShakeAge >= 0.f && ShakeDuration > 0.f ? ShakeAmp * FMath::Square(1.f - ShakeAge / ShakeDuration) : 0.f;
	ShakeAmp = FMath::Max(Remaining, AmplitudeDeg * Strength);
	ShakeDuration = FMath::Clamp(Seconds, 0.15f, 0.4f);
	ShakeAge = 0.f;
}

void AEwigfelsCharacter::AddCameraPunch(float PitchDeg, float YawDeg)
{
	const float Strength = CameraPunchStrength * UEwigfelsSettings::Get()->CameraShake;
	if (Strength <= 0.f)
	{
		return;
	}
	PunchPeak = FRotator(PitchDeg * Strength, YawDeg * Strength, 0.f);
	PunchAge = 0.f;
}

void AEwigfelsCharacter::UpdateCameraPunch(float DeltaSeconds)
{
	AController* C = GetController();
	if ((PunchAge < 0.f && ShakeAge < 0.f && PunchApplied.IsZero()) || !C)
	{
		return;
	}
	// 40 ms hoch, 180 ms zurück: wirkt wie ein Schlag, die Blickrichtung bleibt am Ende gleich
	constexpr float Attack = 0.04f;
	constexpr float Release = 0.18f;
	float Weight = 0.f;
	if (PunchAge >= 0.f)
	{
		PunchAge += DeltaSeconds;
	}
	if (PunchAge < 0.f)
	{
		Weight = 0.f;
	}
	else if (PunchAge < Attack)
	{
		Weight = PunchAge / Attack;
	}
	else if (PunchAge < Attack + Release)
	{
		const float T = (PunchAge - Attack) / Release;
		Weight = 1.f - T * T * (3.f - 2.f * T);
	}
	else
	{
		PunchAge = -1.f;
	}
	FRotator Wanted = PunchPeak * Weight;
	if (ShakeAge >= 0.f)
	{
		ShakeAge += DeltaSeconds;
		if (ShakeAge >= ShakeDuration)
		{
			ShakeAge = -1.f;
		}
		else
		{
			const float K = FMath::Square(1.f - ShakeAge / ShakeDuration) * ShakeAmp;
			Wanted += FRotator(FMath::FRandRange(-1.f, 1.f) * K, FMath::FRandRange(-1.f, 1.f) * K, 0.f);
		}
	}
	const FRotator Delta = Wanted - PunchApplied;
	PunchApplied = Wanted;
	C->SetControlRotation(C->GetControlRotation() + Delta);
}

void AEwigfelsCharacter::Multicast_FallCatchFx_Implementation()
{
	if (!HasAuthority() && !IsLocallyControlled())
	{
		PlayFallCatchFx(false);
	}
}

void AEwigfelsCharacter::PlayFallCatchFx(bool bLanding)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	if (!bLanding && World->GetTimeSeconds() - LastFallCatchFxTime < 0.5f)
	{
		return;
	}
	LastFallCatchFxTime = World->GetTimeSeconds();
	const FLinearColor Color(0.62f, 0.86f, 1.f);
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	if (bLanding)
	{
		// Aufsetzen: weicher Klangring am Boden
		EwigfelsSpellVisuals::SpawnFlash(World, TEXT("cylinder"), Feet + FVector(0.f, 0.f, 3.f), FRotator::ZeroRotator, Color,
			FVector(0.4f, 0.4f, 0.01f), FVector(3.2f, 3.2f, 0.015f), 0.45f, 9000.f, 700.f);
		return;
	}
	// Abfangen: Ring unter den Füßen, Funken an beiden Händen
	EwigfelsSpellVisuals::SpawnFlash(World, TEXT("cylinder"), Feet - FVector(0.f, 0.f, 20.f), FRotator::ZeroRotator, Color,
		FVector(0.3f, 0.3f, 0.01f), FVector(2.2f, 2.2f, 0.02f), 0.6f, 12000.f, 800.f);
	if (USkeletalMeshComponent* SkelMesh = GetMesh())
	{
		for (const TCHAR* Bone : { TEXT("hand_r"), TEXT("hand_l") })
		{
			if (SkelMesh->GetSkeletalMeshAsset() && SkelMesh->DoesSocketExist(Bone))
			{
				EwigfelsSpellVisuals::SpawnFlash(World, TEXT("sphere"), SkelMesh->GetSocketLocation(Bone), FRotator::ZeroRotator, Color,
					FVector(0.05f), FVector(0.4f), 0.35f, 3000.f, 300.f);
			}
		}
		if (UAnimMontage* Montage = Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(FallCatchMontage)))
		{
			PlayAnimMontage(Montage);
		}
	}
}

void AEwigfelsCharacter::HandleStaggered(float Seconds)
{
	// Schwerer Treffer unterbricht Ausholen und senkt den Schild
	LocalCastPoseUntil = 0.f;
	if (!IsHitReacting())
	{
		StopAnimMontage();
	}
	if (HasAuthority())
	{
		Caster->InterruptCast();
	}
}

void AEwigfelsCharacter::HandleDied(AActor* Killer)
{
	PlaceholderBody->PlayDeath();
	StopAnimMontage();
	if (IsLocallyControlled())
	{
		LockOn->Release();
		ShowMessage(LOCTEXT("Died", "Du sinkst zu Boden …"), FLinearColor(1.f, 0.5f, 0.45f), RespawnDelay);
	}
	if (HasAuthority())
	{
		GetWorldTimerManager().SetTimer(RespawnTimer, this, &AEwigfelsCharacter::Respawn, RespawnDelay, false);
	}
}

void AEwigfelsCharacter::Respawn()
{
	AGameModeBase* GM = GetWorld()->GetAuthGameMode();
	if (GM && GetController())
	{
		if (AActor* Start = GM->FindPlayerStart(GetController()))
		{
			TeleportTo(Start->GetActorLocation(), Start->GetActorRotation());
		}
	}
	Combat->ResetCombatState();
	Caster->RestoreAtem(Caster->GetMaxAtem());
}

void AEwigfelsCharacter::NoteTutorialStep(FName Step)
{
	if (bTutorialReported)
	{
		return;
	}
	TutorialSteps.Add(Step);
	if (TutorialSteps.Contains(StepMove) && TutorialSteps.Contains(StepJump) && TutorialSteps.Contains(StepDodge))
	{
		bTutorialReported = true;
		Server_ReportTutorial(TutorialMovement);
	}
}

void AEwigfelsCharacter::Server_ReportTutorial_Implementation(FName Step)
{
	// Nur bekannte Schritte annehmen (Schutz gegen beliebige Quest-Ereignisse vom Client)
	if (Step != TutorialMovement)
	{
		return;
	}
	if (UEwigfelsQuestSubsystem* Quests = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
	{
		Quests->ReportEvent(TEXT("custom"), Step.ToString());
	}
}

void AEwigfelsCharacter::ShowMessage(const FText& Text, const FLinearColor& Color, float Seconds)
{
	MessageText = Text;
	MessageColor = Color;
	MessageStart = GetWorld()->GetRealTimeSeconds();
	MessageLength = FMath::Max(0.2f, Seconds);
}

bool AEwigfelsCharacter::GetMessage(FText& OutText, FLinearColor& OutColor, float& OutAlpha) const
{
	const float Age = GetWorld()->GetRealTimeSeconds() - MessageStart;
	if (Age > MessageLength || MessageText.IsEmpty())
	{
		return false;
	}
	OutText = MessageText;
	OutColor = MessageColor;
	OutAlpha = FMath::Clamp((MessageLength - Age) / 0.3f, 0.f, 1.f);
	return true;
}

void AEwigfelsCharacter::ShowBark(const FText& Speaker, const FText& Text, float Seconds)
{
	BarkSpeaker = Speaker;
	BarkText = Text;
	BarkUntil = GetWorld()->GetRealTimeSeconds() + Seconds;
}

bool AEwigfelsCharacter::GetBark(FText& OutSpeaker, FText& OutText, float& OutAlpha) const
{
	const float Left = BarkUntil - GetWorld()->GetRealTimeSeconds();
	OutSpeaker = BarkSpeaker;
	OutText = BarkText;
	OutAlpha = FMath::Clamp(Left / 0.3f, 0.f, 1.f);
	return Left > 0.f;
}

#undef LOCTEXT_NAMESPACE

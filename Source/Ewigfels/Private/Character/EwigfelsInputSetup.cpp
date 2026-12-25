// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Character/EwigfelsInputSetup.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "InputCoreTypes.h"
#include "EnhancedInputLibrary.h"
#include "Settings/EwigfelsSettings.h"
#include "UObject/UObjectIterator.h"

namespace
{
	UInputAction* MakeAction(UObject* Outer, const TCHAR* Name, EInputActionValueType Type)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, Name);
		Action->ValueType = Type;
		return Action;
	}

	FKey OwnKey(FName Id)
	{
		return UEwigfelsSettings::Get()->KeyFor(Id);
	}

	/** W/S liegen auf der Y-Achse der 2D-Bewegung: Achsen tauschen (+ ggf. umdrehen). */
	void MapWasd(UInputMappingContext* Ctx, UInputAction* Move)
	{
		UObject* Outer = Ctx;
		FEnhancedActionKeyMapping& W = Ctx->MapKey(Move, OwnKey(TEXT("Forward")));
		W.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Outer));

		FEnhancedActionKeyMapping& S = Ctx->MapKey(Move, OwnKey(TEXT("Backward")));
		S.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Outer));
		S.Modifiers.Add(NewObject<UInputModifierNegate>(Outer));

		FEnhancedActionKeyMapping& A = Ctx->MapKey(Move, OwnKey(TEXT("Left")));
		A.Modifiers.Add(NewObject<UInputModifierNegate>(Outer));

		Ctx->MapKey(Move, OwnKey(TEXT("Right")));
	}

	void MapStick(UInputMappingContext* Ctx, UInputAction* Action, const FKey& Key, float DeadZone)
	{
		FEnhancedActionKeyMapping& M = Ctx->MapKey(Action, Key);
		UInputModifierDeadZone* Dz = NewObject<UInputModifierDeadZone>(Ctx);
		Dz->LowerThreshold = DeadZone;
		M.Modifiers.Add(Dz);
	}
}

UEwigfelsInputSetup* UEwigfelsInputSetup::Create(UObject* Outer)
{
	UEwigfelsInputSetup* S = NewObject<UEwigfelsInputSetup>(Outer);
	S->Context = NewObject<UInputMappingContext>(S, TEXT("IMC_Ewigfels_Erkundung"));
	UInputMappingContext* C = S->Context;

	S->Move         = MakeAction(S, TEXT("IA_Move"), EInputActionValueType::Axis2D);
	S->Look         = MakeAction(S, TEXT("IA_Look"), EInputActionValueType::Axis2D);
	S->LookStick    = MakeAction(S, TEXT("IA_LookStick"), EInputActionValueType::Axis2D);
	S->Jump         = MakeAction(S, TEXT("IA_Jump"), EInputActionValueType::Boolean);
	S->Sprint       = MakeAction(S, TEXT("IA_Sprint"), EInputActionValueType::Boolean);
	S->Dodge        = MakeAction(S, TEXT("IA_Dodge"), EInputActionValueType::Boolean);
	S->CastBasic    = MakeAction(S, TEXT("IA_CastBasic"), EInputActionValueType::Boolean);
	S->Shield       = MakeAction(S, TEXT("IA_Shield"), EInputActionValueType::Boolean);
	S->Spell1       = MakeAction(S, TEXT("IA_Spell1"), EInputActionValueType::Boolean);
	S->Spell2       = MakeAction(S, TEXT("IA_Spell2"), EInputActionValueType::Boolean);
	S->Spell3       = MakeAction(S, TEXT("IA_Spell3"), EInputActionValueType::Boolean);
	S->Spell4       = MakeAction(S, TEXT("IA_Spell4"), EInputActionValueType::Boolean);
	S->Spell5       = MakeAction(S, TEXT("IA_Spell5"), EInputActionValueType::Boolean);
	S->Spell6       = MakeAction(S, TEXT("IA_Spell6"), EInputActionValueType::Boolean);
	S->Set1         = MakeAction(S, TEXT("IA_Set1"), EInputActionValueType::Boolean);
	S->Set2         = MakeAction(S, TEXT("IA_Set2"), EInputActionValueType::Boolean);
	S->Set3         = MakeAction(S, TEXT("IA_Set3"), EInputActionValueType::Boolean);
	S->Set4         = MakeAction(S, TEXT("IA_Set4"), EInputActionValueType::Boolean);
	S->SetCycle     = MakeAction(S, TEXT("IA_SetCycle"), EInputActionValueType::Axis1D);
	S->SpellLayer   = MakeAction(S, TEXT("IA_SpellLayer"), EInputActionValueType::Boolean);
	S->Spellbook    = MakeAction(S, TEXT("IA_Spellbook"), EInputActionValueType::Boolean);
	S->LockOn       = MakeAction(S, TEXT("IA_LockOn"), EInputActionValueType::Boolean);
	S->SwitchTarget = MakeAction(S, TEXT("IA_SwitchTarget"), EInputActionValueType::Axis1D);
	S->Interact     = MakeAction(S, TEXT("IA_Interact"), EInputActionValueType::Boolean);
	S->ToggleHelp   = MakeAction(S, TEXT("IA_ToggleHelp"), EInputActionValueType::Boolean);
	S->Journal      = MakeAction(S, TEXT("IA_Journal"), EInputActionValueType::Boolean);
	S->Map          = MakeAction(S, TEXT("IA_Map"), EInputActionValueType::Boolean);
	S->Bag          = MakeAction(S, TEXT("IA_Bag"), EInputActionValueType::Boolean);
	S->Finisher     = MakeAction(S, TEXT("IA_Finisher"), EInputActionValueType::Boolean);
	S->Swallow      = MakeAction(S, TEXT("IA_Swallow"), EInputActionValueType::Boolean);
	S->LayerContext = NewObject<UInputMappingContext>(S, TEXT("IMC_Ewigfels_Zauberebene"));
	S->MapKeys();
	return S;
}

void UEwigfelsInputSetup::ReloadKeys()
{
	for (TObjectIterator<UEwigfelsInputSetup> It; It; ++It)
	{
		if (It->Context)
		{
			It->MapKeys();
			UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(It->Context);
		}
	}
}

void UEwigfelsInputSetup::MapKeys()
{
	UEwigfelsInputSetup* S = this;
	UInputMappingContext* C = Context;
	C->UnmapAll();
	LayerContext->UnmapAll();

	// Bewegen / Kamera
	MapWasd(C, S->Move);
	MapStick(C, S->Move, EKeys::Gamepad_Left2D, 0.2f);
	C->MapKey(S->Look, EKeys::Mouse2D);
	MapStick(C, S->LookStick, EKeys::Gamepad_Right2D, 0.15f);

	// Springen, Sprinten, Ausweichen
	C->MapKey(S->Jump, OwnKey(TEXT("Jump")));
	C->MapKey(S->Jump, EKeys::Gamepad_FaceButton_Bottom);
	C->MapKey(S->Sprint, OwnKey(TEXT("Sprint")));
	C->MapKey(S->Sprint, EKeys::Gamepad_LeftThumbstick);
	C->MapKey(S->Dodge, EKeys::LeftAlt);
	C->MapKey(S->Dodge, OwnKey(TEXT("Dodge"))); // Alt kollidiert gern mit Windows/Editor, C als Zweitbelegung
	C->MapKey(S->Dodge, EKeys::Gamepad_FaceButton_Right);

	// Weisen
	C->MapKey(S->CastBasic, OwnKey(TEXT("Cast")));
	C->MapKey(S->CastBasic, EKeys::Gamepad_RightTrigger);
	C->MapKey(S->Shield, OwnKey(TEXT("Shield")));
	C->MapKey(S->Shield, EKeys::Gamepad_LeftTrigger);
	C->MapKey(S->Spell1, EKeys::One);
	C->MapKey(S->Spell2, EKeys::Two);
	C->MapKey(S->Spell3, EKeys::Three);
	C->MapKey(S->Spell4, EKeys::Four);
	C->MapKey(S->Spell5, EKeys::Five);
	C->MapKey(S->Spell6, EKeys::Six);
	// Sets: F1–F4, Mausrad, Steuerkreuz im Uhrzeigersinn (oben = Set 1)
	C->MapKey(S->Set1, EKeys::F1);
	C->MapKey(S->Set2, EKeys::F2);
	C->MapKey(S->Set3, EKeys::F3);
	C->MapKey(S->Set4, EKeys::F4);
	C->MapKey(S->Set1, EKeys::Gamepad_DPad_Up);
	C->MapKey(S->Set2, EKeys::Gamepad_DPad_Right);
	C->MapKey(S->Set3, EKeys::Gamepad_DPad_Down);
	C->MapKey(S->Set4, EKeys::Gamepad_DPad_Left);
	C->MapKey(S->SetCycle, EKeys::MouseWheelAxis);
	C->MapKey(S->SpellLayer, EKeys::Gamepad_RightShoulder);
	// Zauber-Ebene (RB gehalten): Face-Buttons im Uhrzeigersinn wie das Steuerkreuz, oben = Platz 1
	S->LayerContext->MapKey(S->Spell1, EKeys::Gamepad_FaceButton_Top);
	S->LayerContext->MapKey(S->Spell2, EKeys::Gamepad_FaceButton_Right);
	S->LayerContext->MapKey(S->Spell3, EKeys::Gamepad_FaceButton_Bottom);
	S->LayerContext->MapKey(S->Spell4, EKeys::Gamepad_FaceButton_Left);
	S->LayerContext->MapKey(S->Spell5, EKeys::Gamepad_RightTrigger);
	S->LayerContext->MapKey(S->Spell6, EKeys::Gamepad_LeftTrigger);
	C->MapKey(S->Spellbook, OwnKey(TEXT("Book")));
	C->MapKey(S->Spellbook, EKeys::Gamepad_Special_Right);

	// Ziel, Interaktion
	C->MapKey(S->LockOn, EKeys::MiddleMouseButton);
	C->MapKey(S->LockOn, OwnKey(TEXT("LockOn")));
	C->MapKey(S->LockOn, EKeys::Gamepad_RightThumbstick);
	// Maus: bei Lock-On per kurzem Ruck zur Seite (Figur), Mausrad gehört den Sets
	C->MapKey(S->SwitchTarget, EKeys::Gamepad_LeftShoulder); // RB gehört der Zauber-Ebene
	C->MapKey(S->Interact, OwnKey(TEXT("Interact")));
	C->MapKey(S->Interact, EKeys::Gamepad_FaceButton_Left);
	C->MapKey(S->ToggleHelp, OwnKey(TEXT("Help"))); // F1–F4 = Sets
	C->MapKey(S->Journal, OwnKey(TEXT("Journal")));
	C->MapKey(S->Map, OwnKey(TEXT("Map")));
	C->MapKey(S->Bag, OwnKey(TEXT("Bag")));
	C->MapKey(S->Finisher, OwnKey(TEXT("Finisher")));
	C->MapKey(S->Finisher, EKeys::Gamepad_FaceButton_Top); // RB+Y = Weise 1 (Ebene hat Vorrang)

	// Zusammenspiel mit dem Game Animation Sample (IMC_Sandbox, niedrigere Priorität):
	// Bewegung/Kamera/Springen/Sprinten durchreichen, damit dessen Blueprint die Figur weiter bewegt.
	// Alle übrigen Tasten verschlucken unsere Aktionen (Standard bConsumeInput), so lösen RB „Gehen“,
	// Y „Interagieren“, LMB/RT „Takedown“, C/B „Ducken“, X/R „Ragdoll“ usw. dort nichts mehr aus.
	for (UInputAction* PassThrough : { S->Move.Get(), S->Look.Get(), S->LookStick.Get(), S->Jump.Get(), S->Sprint.Get() })
	{
		PassThrough->bConsumeInput = false;
	}
	// R = Ragdoll im Sample, Q/F = frühere Rad-Tasten; dazu Standardtasten, die der Spieler frei gemacht hat
	TArray<FKey> Unused = { EKeys::R, EKeys::Q, EKeys::F };
	const TArray<FEwigfelsKeySlot> Slots = UEwigfelsSettings::KeySlots();
	for (const FEwigfelsKeySlot& Slot : Slots)
	{
		Unused.AddUnique(Slot.Default);
	}
	for (const FEwigfelsKeySlot& Slot : Slots)
	{
		Unused.Remove(OwnKey(Slot.Id));
	}
	for (const FKey& Key : Unused)
	{
		C->MapKey(S->Swallow, Key);
	}
	C->MapKey(S->Journal, EKeys::Gamepad_Special_Left); // dort Y = Steuerung anzeigen

	// Das Sample sprintet am Controller nur mit LB (bei uns: Ziel wechseln, wird geschluckt). Damit L3 dort weiter
	// sprintet, legen wir dessen eigene Sprint-Aktion zusätzlich auf L3 (fehlt das Sample, passiert nichts).
	if (UInputAction* SampleSprint = LoadObject<UInputAction>(nullptr, TEXT("/Game/Input/IA_Sprint.IA_Sprint"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		C->MapKey(SampleSprint, EKeys::Gamepad_LeftThumbstick);
	}
}

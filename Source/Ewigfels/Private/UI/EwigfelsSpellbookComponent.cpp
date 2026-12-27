// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "UI/EwigfelsSpellbookComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"

#define LOCTEXT_NAMESPACE "EwigfelsSpellbook"

namespace
{
	UInputAction* MakeMenuAction(UObject* Outer, const TCHAR* Name)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, Name);
		Action->ValueType = EInputActionValueType::Boolean;
		Action->bConsumeInput = true; // Tasten nicht an die Spielsteuerung weiterreichen
		return Action;
	}

	void MapAll(UInputMappingContext* Ctx, UInputAction* Action, std::initializer_list<FKey> Keys)
	{
		for (const FKey& Key : Keys)
		{
			Ctx->MapKey(Action, Key);
		}
	}
}

UEwigfelsSpellbookComponent::UEwigfelsSpellbookComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UEwigfelsSpellbookComponent::BeginPlay()
{
	Super::BeginPlay();
	CreateActions();
}

void UEwigfelsSpellbookComponent::CreateActions()
{
	if (MenuContext)
	{
		return;
	}
	MenuContext = NewObject<UInputMappingContext>(this, TEXT("IMC_Ewigfels_Zauberbuch"));
	ActLeft    = MakeMenuAction(this, TEXT("IA_Book_Left"));
	ActRight   = MakeMenuAction(this, TEXT("IA_Book_Right"));
	ActUp      = MakeMenuAction(this, TEXT("IA_Book_Up"));
	ActDown    = MakeMenuAction(this, TEXT("IA_Book_Down"));
	ActPrev    = MakeMenuAction(this, TEXT("IA_Book_Prev"));
	ActNext    = MakeMenuAction(this, TEXT("IA_Book_Next"));
	ActConfirm = MakeMenuAction(this, TEXT("IA_Book_Confirm"));
	ActBack    = MakeMenuAction(this, TEXT("IA_Book_Back"));
	ActClick   = MakeMenuAction(this, TEXT("IA_Book_Click"));
	ActSwallow = MakeMenuAction(this, TEXT("IA_Book_Swallow"));
	ActCardPrev = MakeMenuAction(this, TEXT("IA_Book_CardPrev"));
	ActCardNext = MakeMenuAction(this, TEXT("IA_Book_CardNext"));

	UInputMappingContext* C = MenuContext;
	MapAll(C, ActLeft,  { EKeys::Gamepad_DPad_Left,  EKeys::Gamepad_LeftStick_Left,  EKeys::Left,  EKeys::A });
	MapAll(C, ActRight, { EKeys::Gamepad_DPad_Right, EKeys::Gamepad_LeftStick_Right, EKeys::Right, EKeys::D });
	MapAll(C, ActUp,    { EKeys::Gamepad_DPad_Up,    EKeys::Gamepad_LeftStick_Up,    EKeys::Up,    EKeys::W });
	MapAll(C, ActDown,  { EKeys::Gamepad_DPad_Down,  EKeys::Gamepad_LeftStick_Down,  EKeys::Down,  EKeys::S });
	MapAll(C, ActPrev,  { EKeys::Gamepad_LeftShoulder,  EKeys::Q });
	MapAll(C, ActNext,  { EKeys::Gamepad_RightShoulder, EKeys::E });
	MapAll(C, ActCardPrev, { EKeys::MouseScrollUp });
	MapAll(C, ActCardNext, { EKeys::MouseScrollDown });
	MapAll(C, ActConfirm, { EKeys::Gamepad_FaceButton_Bottom, EKeys::Enter, EKeys::SpaceBar });
	MapAll(C, ActBack,    { EKeys::Gamepad_FaceButton_Right, EKeys::Escape, EKeys::BackSpace, EKeys::RightMouseButton });
	MapAll(C, ActClick,   { EKeys::LeftMouseButton });
	// Alles andere, was im Spiel etwas tut, schlucken (Zaubern, Ausweichen, Laufen …)
	MapAll(C, ActSwallow, { EKeys::Gamepad_RightTrigger, EKeys::Gamepad_LeftTrigger, EKeys::Gamepad_FaceButton_Left,
		EKeys::Gamepad_FaceButton_Top, EKeys::Gamepad_LeftThumbstick, EKeys::Gamepad_RightThumbstick, EKeys::Gamepad_Left2D,
		EKeys::Gamepad_Right2D, EKeys::Mouse2D, EKeys::MiddleMouseButton, EKeys::MouseWheelAxis, EKeys::C,
		EKeys::F, EKeys::Tab, EKeys::LeftShift, EKeys::LeftAlt, EKeys::H });
	const FKey Numbers[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six };
	static_assert(static_cast<int32>(UE_ARRAY_COUNT(Numbers)) == UEwigfelsSpellCasterComponent::SlotsPerSet, "eine Zahl pro Platz");
	for (int32 i = 0; i < UEwigfelsSpellCasterComponent::SlotsPerSet; ++i)
	{
		UInputAction* Slot = MakeMenuAction(this, *FString::Printf(TEXT("IA_Book_Slot%d"), i + 1));
		C->MapKey(Slot, Numbers[i]);
		ActSlots.Add(Slot);
	}
	const FKey SetKeys[] = { EKeys::F1, EKeys::F2, EKeys::F3, EKeys::F4 };
	static_assert(static_cast<int32>(UE_ARRAY_COUNT(SetKeys)) == UEwigfelsSpellCasterComponent::SetCount, "eine F-Taste pro Set");
	for (int32 i = 0; i < UEwigfelsSpellCasterComponent::SetCount; ++i)
	{
		UInputAction* Set = MakeMenuAction(this, *FString::Printf(TEXT("IA_Book_Set%d"), i + 1));
		C->MapKey(Set, SetKeys[i]);
		ActSets.Add(Set);
	}
}

void UEwigfelsSpellbookComponent::BindInput(UEnhancedInputComponent* Input)
{
	if (!Input)
	{
		return;
	}
	CreateActions(); // Eingabe wird oft vor BeginPlay gebunden
	Input->BindAction(ActLeft, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputLeft);
	Input->BindAction(ActRight, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputRight);
	Input->BindAction(ActUp, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputUp);
	Input->BindAction(ActDown, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputDown);
	Input->BindAction(ActPrev, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputPrev);
	Input->BindAction(ActNext, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputNext);
	Input->BindAction(ActConfirm, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputConfirm);
	Input->BindAction(ActBack, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputBack);
	Input->BindAction(ActClick, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputClick);
	Input->BindAction(ActCardPrev, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputCardPrev);
	Input->BindAction(ActCardNext, ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputCardNext);
	for (int32 i = 0; i < ActSlots.Num(); ++i)
	{
		Input->BindAction(ActSlots[i], ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputSlotKey, i + 1);
	}
	for (int32 i = 0; i < ActSets.Num(); ++i)
	{
		Input->BindAction(ActSets[i], ETriggerEvent::Started, this, &UEwigfelsSpellbookComponent::InputSetKey, i);
	}
}

AEwigfelsCharacter* UEwigfelsSpellbookComponent::GetCharacter() const
{
	return Cast<AEwigfelsCharacter>(GetOwner());
}

UEwigfelsSpellCasterComponent* UEwigfelsSpellbookComponent::GetCaster() const
{
	const AEwigfelsCharacter* Character = GetCharacter();
	return Character ? Character->GetCaster() : nullptr;
}

APlayerController* UEwigfelsSpellbookComponent::GetPC() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
}

TArray<FName> UEwigfelsSpellbookComponent::GetCards() const
{
	TArray<FName> Cards;
	if (const UEwigfelsSpellCasterComponent* Caster = GetCaster())
	{
		for (const FName Id : Caster->GetKnownSpells())
		{
			if (Id != Caster->BasicSpell && Id != Caster->ShieldSpell && Caster->FindSpellDef(Id))
			{
				Cards.Add(Id);
			}
		}
		// Nach Art geordnet wie im Buch: Kontrolle, Kraft, Schaden, Weitere
		auto Rank = [Caster](FName Id)
		{
			switch (Caster->FindSpellDef(Id)->Category)
			{
			case EEwigfelsSpellCategory::Control: return 0;
			case EEwigfelsSpellCategory::Force:   return 1;
			case EEwigfelsSpellCategory::Damage:  return 2;
			default:                              return 3;
			}
		};
		Cards.StableSort([&Rank](FName A, FName B) { return Rank(A) < Rank(B); });
	}
	return Cards;
}

void UEwigfelsSpellbookComponent::Toggle()
{
	bOpen ? Close() : Open();
}

void UEwigfelsSpellbookComponent::Open()
{
	AEwigfelsCharacter* Character = GetCharacter();
	if (bOpen || !Character || !Character->IsLocallyControlled() || Character->IsGameplayInputBlocked())
	{
		return; // nicht über Dialog oder Charakter-Editor
	}
	bOpen = true;
	bSlotPicked = false;
	FocusRow = 0;
	FocusSlot = 1;
	EditSet = Character->GetCaster() ? Character->GetCaster()->GetActiveSet() : 0;
	FocusCard = 0;
	Character->SetGameplayInputBlocked(true);
	SetMenuMode(true);
	SetComponentTickEnabled(true);
}

void UEwigfelsSpellbookComponent::Close()
{
	if (!bOpen)
	{
		return;
	}
	bOpen = false;
	SetMenuMode(false);
	if (AEwigfelsCharacter* Character = GetCharacter())
	{
		Character->SetGameplayInputBlocked(false);
	}
	SetComponentTickEnabled(false);
}

void UEwigfelsSpellbookComponent::SetMenuMode(bool bMenu)
{
	APlayerController* PC = GetPC();
	if (!PC)
	{
		return;
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		if (bMenu)
		{
			Subsystem->AddMappingContext(MenuContext, 100);
		}
		else
		{
			Subsystem->RemoveMappingContext(MenuContext);
		}
	}
	PC->SetIgnoreMoveInput(bMenu);
	PC->SetIgnoreLookInput(bMenu);
	const AEwigfelsCharacter* Character = GetCharacter();
	PC->SetShowMouseCursor(bMenu && !(Character && Character->IsUsingGamepad()));
	if (bMenu)
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PC->SetInputMode(Mode);
	}
	else
	{
		PC->SetInputMode(FInputModeGameOnly());
	}
	LastMouse = FVector2D(-1.f, -1.f);
}

void UEwigfelsSpellbookComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bOpen)
	{
		return;
	}
	const AEwigfelsCharacter* Character = GetCharacter();
	if (APlayerController* PC = GetPC())
	{
		// Mauszeiger nur zeigen, wenn mit Maus gespielt wird
		const bool bWantCursor = !(Character && Character->IsUsingGamepad());
		if (PC->ShouldShowMouseCursor() != bWantCursor)
		{
			PC->SetShowMouseCursor(bWantCursor);
		}
	}
	UpdateHoverFromMouse();
	const int32 NumCards = GetCards().Num();
	FocusCard = NumCards > 0 ? FMath::Clamp(FocusCard, 0, NumCards - 1) : 0;
}

void UEwigfelsSpellbookComponent::SetHitRects(const TArray<FBox2D>& InSetRects, const TArray<FBox2D>& InSlotRects, const TArray<FBox2D>& InCardRects)
{
	SetRects = InSetRects;
	SlotRects = InSlotRects;
	CardRects = InCardRects;
}

void UEwigfelsSpellbookComponent::UpdateHoverFromMouse()
{
	APlayerController* PC = GetPC();
	float MX = 0.f, MY = 0.f;
	if (!PC || !PC->GetMousePosition(MX, MY))
	{
		return;
	}
	const FVector2D Mouse(MX, MY);
	if (FVector2D::DistSquared(Mouse, LastMouse) < 1.f)
	{
		return; // Maus ruht: Controller-/Tastenwahl nicht überschreiben
	}
	const bool bFirst = LastMouse.X < 0.f;
	LastMouse = Mouse;
	if (bFirst)
	{
		return;
	}
	for (int32 i = 0; i < SlotRects.Num(); ++i)
	{
		if (SlotRects[i].IsInside(Mouse))
		{
			if (!bSlotPicked) // auf dem Weg zu den Siegeln bleibt der angeklickte Platz gewählt
			{
				FocusRow = 0;
				FocusSlot = i + 1;
			}
			return;
		}
	}
	for (int32 i = 0; i < CardRects.Num(); ++i)
	{
		if (CardRects[i].IsInside(Mouse))
		{
			// Karten-Rechtecke kommen in Kartenreihenfolge vom HUD (unsichtbare als leere Box)
			FocusRow = 1;
			FocusCard = i;
			return;
		}
	}
}

void UEwigfelsSpellbookComponent::Move(int32 DX, int32 DY)
{
	if (!bOpen)
	{
		return;
	}
	// Zum nächsten Stein in dieser Richtung, egal ob Siegel links oder Fassung im Runenkreis
	const TArray<FBox2D>& Here = FocusRow == 0 ? SlotRects : CardRects;
	const int32 Current = FocusRow == 0 ? FocusSlot - 1 : FocusCard;
	if (!Here.IsValidIndex(Current) || !Here[Current].bIsValid)
	{
		return;
	}
	const FVector2D From = Here[Current].GetCenter(), Dir(DX, DY);
	double Best = TNumericLimits<double>::Max();
	auto Try = [&](const TArray<FBox2D>& Rects, int32 Row)
	{
		for (int32 i = 0; i < Rects.Num(); ++i)
		{
			const FVector2D To = Rects[i].bIsValid ? Rects[i].GetCenter() - From : FVector2D::ZeroVector;
			const double Along = To | Dir, Across = FMath::Abs(To ^ Dir);
			if (Along > 8. && Along + 2.5 * Across < Best)
			{
				Best = Along + 2.5 * Across;
				FocusRow = Row;
				(Row == 0 ? FocusSlot : FocusCard) = Row == 0 ? i + 1 : i;
			}
		}
	};
	const int32 StartRow = FocusRow;
	if (StartRow == 1 || !bSlotPicked)
	{
		Try(CardRects, 1);
	}
	if (!bSlotPicked)
	{
		Try(SlotRects, 0);
	}
}

void UEwigfelsSpellbookComponent::MoveCard(int32 Delta)
{
	const int32 NumCards = GetCards().Num();
	if (bOpen && NumCards > 0)
	{
		FocusRow = 1;
		FocusCard = ((FocusCard + Delta) % NumCards + NumCards) % NumCards;
	}
}

void UEwigfelsSpellbookComponent::SelectEditSet(int32 SetIndex)
{
	if (!bOpen)
	{
		return;
	}
	const int32 N = UEwigfelsSpellCasterComponent::SetCount;
	EditSet = (SetIndex % N + N) % N;
	FocusRow = 0;
	bSlotPicked = false;
}

void UEwigfelsSpellbookComponent::InputConfirm()
{
	if (!bOpen)
	{
		return;
	}
	if (FocusRow == 0)
	{
		// Platz gewählt: zur Karte springen, die dort liegt
		FocusRow = 1;
		bSlotPicked = true;
		if (const UEwigfelsSpellCasterComponent* Caster = GetCaster())
		{
			const int32 Index = GetCards().IndexOfByKey(Caster->GetSetSpell(EditSet, FocusSlot));
			if (Index != INDEX_NONE)
			{
				FocusCard = Index;
			}
		}
		return;
	}
	Assign(FocusSlot, FocusCard);
	FocusRow = 0;
}

void UEwigfelsSpellbookComponent::InputBack()
{
	if (!bOpen)
	{
		return;
	}
	if (FocusRow == 1)
	{
		FocusRow = 0;
		bSlotPicked = false;
		return;
	}
	Close();
}

void UEwigfelsSpellbookComponent::InputClick()
{
	APlayerController* PC = GetPC();
	float MX = 0.f, MY = 0.f;
	if (!bOpen || !PC || !PC->GetMousePosition(MX, MY))
	{
		return;
	}
	const FVector2D Mouse(MX, MY);
	for (int32 i = 0; i < SetRects.Num(); ++i)
	{
		if (SetRects[i].IsInside(Mouse))
		{
			SelectEditSet(i);
			return;
		}
	}
	for (int32 i = 0; i < SlotRects.Num(); ++i)
	{
		if (SlotRects[i].IsInside(Mouse))
		{
			FocusSlot = i + 1;
			FocusRow = 0;
			InputConfirm();
			return;
		}
	}
	for (int32 i = 0; i < CardRects.Num(); ++i)
	{
		if (CardRects[i].IsInside(Mouse))
		{
			// Das HUD legt die Karten-Rechtecke in Kartenreihenfolge ab (alle Karten, unsichtbare als leere Box)
			FocusCard = i;
			Assign(FocusSlot, i);
			FocusRow = 0;
			return;
		}
	}
}

void UEwigfelsSpellbookComponent::InputSlotKey(int32 Slot)
{
	if (!bOpen)
	{
		return;
	}
	if (FocusRow == 1)
	{
		Assign(Slot, FocusCard);
		FocusSlot = Slot;
		return;
	}
	FocusSlot = Slot;
	InputConfirm();
}

void UEwigfelsSpellbookComponent::Assign(int32 Slot, int32 CardIndex)
{
	const TArray<FName> Cards = GetCards();
	UEwigfelsSpellCasterComponent* Caster = GetCaster();
	if (!Caster || !Cards.IsValidIndex(CardIndex))
	{
		return;
	}
	Caster->RequestSetSlot(EditSet, Slot, Cards[CardIndex]);
	bSlotPicked = false;
}

#undef LOCTEXT_NAMESPACE

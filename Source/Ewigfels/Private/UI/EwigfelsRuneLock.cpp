// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "UI/EwigfelsRuneLock.h"
#include "Character/EwigfelsCharacter.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "World/EwigfelsSpellTargetComponent.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"

#define LOCTEXT_NAMESPACE "EwigfelsRuneLock"

// ---------------------------------------------------------------------------
// Logik

void FEwigfelsRunePuzzle::Make(int32 Seed, int32 Strokes)
{
	static const FIntPoint Steps[] = { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1) };
	Strokes = FMath::Clamp(Strokes, 2, 9);
	Reached = 0;
	Mistakes = 0;
	FRandomStream Random(Seed);
	TArray<FIntPoint> Best;
	// Läuft der Weg in eine Sackgasse, neu würfeln
	for (int32 Try = 0; Try < 50 && Best.Num() <= Strokes; ++Try)
	{
		TArray<FIntPoint> Walk;
		Walk.Add(FIntPoint(Random.RandRange(0, GridSize - 1), Random.RandRange(0, GridSize - 1)));
		while (Walk.Num() <= Strokes)
		{
			TArray<FIntPoint> Free;
			for (const FIntPoint& Step : Steps)
			{
				const FIntPoint Next = Walk.Last() + Step;
				if (Next.X >= 0 && Next.Y >= 0 && Next.X < GridSize && Next.Y < GridSize && !Walk.Contains(Next))
				{
					Free.Add(Next);
				}
			}
			if (Free.IsEmpty())
			{
				break;
			}
			Walk.Add(Free[Random.RandRange(0, Free.Num() - 1)]);
		}
		if (Walk.Num() > Best.Num())
		{
			Best = MoveTemp(Walk);
		}
	}
	Path = MoveTemp(Best);
}

bool FEwigfelsRunePuzzle::Stroke(const FIntPoint& Direction)
{
	if (IsSolved() || IsFailed() || !Path.IsValidIndex(Reached + 1))
	{
		return false;
	}
	if (Path[Reached] + Direction == Path[Reached + 1])
	{
		++Reached;
		return true;
	}
	++Mistakes;
	Reached = 0;
	return false;
}

// ---------------------------------------------------------------------------
// Fenster

class SEwigfelsRuneLockWidget : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SEwigfelsRuneLockWidget) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, UEwigfelsRuneLockSubsystem* InRunes)
	{
		Runes = InRunes;
		ForceVolatile(true); // Leuchten läuft ständig
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(600.0, 600.0); }
	virtual bool SupportsKeyboardFocus() const override { return true; }

	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override
	{
		UEwigfelsRuneLockSubsystem* R = Runes.Get();
		const FKey Key = Event.GetKey();
		if (!R || Event.IsRepeat())
		{
			return FReply::Handled();
		}
		if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
		{
			R->Close();
		}
		else if (Key == EKeys::D || Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftStick_Right) { R->Stroke(FIntPoint(1, 0)); }
		else if (Key == EKeys::A || Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_LeftStick_Left)    { R->Stroke(FIntPoint(-1, 0)); }
		else if (Key == EKeys::S || Key == EKeys::Down || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down)    { R->Stroke(FIntPoint(0, 1)); }
		else if (Key == EKeys::W || Key == EKeys::Up || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up)          { R->Stroke(FIntPoint(0, -1)); }
		return FReply::Handled();
	}

	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override
	{
		return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
	}

	virtual FReply OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event) override
	{
		UEwigfelsRuneLockSubsystem* R = Runes.Get();
		if (!R || !Event.IsMouseButtonDown(EKeys::LeftMouseButton) || R->GetPuzzle().Path.IsEmpty())
		{
			return FReply::Unhandled();
		}
		const FVector2D Mouse = FVector2D(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()));
		const FVector2D Size = FVector2D(Geometry.GetLocalSize());
		const FIntPoint Hand = R->GetPuzzle().Path[R->GetPuzzle().Reached];
		// Erst zählen, wenn der Zeiger wirklich auf einem Nachbarpunkt liegt
		for (const FIntPoint& Step : { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1) })
		{
			const FIntPoint Next = Hand + Step;
			const bool bInside = Next.X >= 0 && Next.Y >= 0 && Next.X < FEwigfelsRunePuzzle::GridSize && Next.Y < FEwigfelsRunePuzzle::GridSize;
			const bool bBack = R->GetPuzzle().Reached > 0 && R->GetPuzzle().Path[R->GetPuzzle().Reached - 1] == Next;
			if (bInside && !bBack && FVector2D::Distance(Mouse, Dot(Next, Size)) < Cell * 0.3)
			{
				R->Stroke(Step);
				break;
			}
		}
		return FReply::Handled();
	}

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Culling, FSlateWindowElementList& Out, int32 Layer,
		const FWidgetStyle& Style, bool bParentEnabled) const override
	{
		const UEwigfelsRuneLockSubsystem* R = Runes.Get();
		if (!R)
		{
			return Layer;
		}
		static const FSlateRoundedBoxBrush Round(FLinearColor::White, 14.f);
		static const FSlateRoundedBoxBrush Panel(FLinearColor::White, 28.f);
		const FEwigfelsRunePuzzle& Puzzle = R->GetPuzzle();
		const FVector2D Size = FVector2D(Geometry.GetLocalSize());
		const double Time = FPlatformTime::Seconds();
		const FLinearColor Gold(1.f, 0.82f, 0.42f);
		const FLinearColor Violet(0.72f, 0.5f, 1.f);

		auto Box = [&](const FSlateBrush& Brush, const FVector2D& Center, const FVector2D& Extent, const FLinearColor& Color, int32 L)
		{
			FSlateDrawElement::MakeBox(Out, L, Geometry.ToPaintGeometry(Extent, FSlateLayoutTransform(Center - Extent * 0.5)), &Brush, ESlateDrawEffect::None, Color);
		};
		auto Line = [&](const FIntPoint& A, const FIntPoint& B, const FLinearColor& Color, float Thickness, int32 L)
		{
			TArray<FVector2D> Points = { Dot(A, Size), Dot(B, Size) };
			FSlateDrawElement::MakeLines(Out, L, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, Color, true, Thickness);
		};
		auto Label = [&](const FText& Text, int32 FontSize, float Y, const FLinearColor& Color)
		{
			const FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle("Bold", FontSize);
			const FVector2D Measure = FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Font));
			FSlateDrawElement::MakeText(Out, Layer + 4, Geometry.ToPaintGeometry(Measure, FSlateLayoutTransform(FVector2D((Size.X - Measure.X) * 0.5, Y))), Text, Font,
				ESlateDrawEffect::None, Color);
		};

		const FVector2D Middle = Size * 0.5;
		Box(Panel, Middle, FVector2D(Cell * 4.6, Cell * 6.0), FLinearColor(0.05f, 0.03f, 0.13f, 0.93f), Layer);
		Label(LOCTEXT("Title", "Zeichne die Rune nach"), 22, Middle.Y - Cell * 2.75, Gold);

		// Vorschau: ganze Rune, danach nur noch das Gezeichnete
		const float Preview = FMath::Clamp(static_cast<float>(R->GetPreviewEnd() - Time) * 2.f, 0.f, 1.f);
		for (int32 i = 0; i + 1 < Puzzle.Path.Num(); ++i)
		{
			if (Preview > 0.f)
			{
				Line(Puzzle.Path[i], Puzzle.Path[i + 1], Violet.CopyWithNewOpacity(Preview * 0.9f), 9.f, Layer + 1);
			}
			if (i < Puzzle.Reached)
			{
				Line(Puzzle.Path[i], Puzzle.Path[i + 1], Gold.CopyWithNewOpacity(0.35f), 18.f, Layer + 1);
				Line(Puzzle.Path[i], Puzzle.Path[i + 1], Gold, 7.f, Layer + 2);
			}
		}
		for (int32 Y = 0; Y < FEwigfelsRunePuzzle::GridSize; ++Y)
		{
			for (int32 X = 0; X < FEwigfelsRunePuzzle::GridSize; ++X)
			{
				const bool bHand = Puzzle.Path.IsValidIndex(Puzzle.Reached) && Puzzle.Path[Puzzle.Reached] == FIntPoint(X, Y);
				const double S = bHand ? 24.0 + 5.0 * FMath::Sin(Time * 6.0) : 12.0;
				Box(Round, Dot(FIntPoint(X, Y), Size), FVector2D(S, S), bHand ? Gold : FLinearColor(0.75f, 0.7f, 0.95f, 0.7f), Layer + 3);
			}
		}
		for (int32 i = 0; i < FEwigfelsRunePuzzle::MaxMistakes; ++i)
		{
			const bool bLeft = i < FEwigfelsRunePuzzle::MaxMistakes - Puzzle.Mistakes;
			Box(Round, FVector2D(Middle.X + (i - 1) * 34.0, Middle.Y + Cell * 2.1), FVector2D(18.0, 18.0), bLeft ? Violet : FLinearColor(0.2f, 0.18f, 0.3f), Layer + 3);
		}
		Label(LOCTEXT("Hint", "Maus ziehen, WASD oder linker Stick"), 13, Middle.Y + Cell * 2.4, FLinearColor(0.8f, 0.78f, 0.95f));
		return Layer + 4;
	}

private:
	static constexpr double Cell = 92.0;

	static FVector2D Dot(const FIntPoint& P, const FVector2D& Size)
	{
		const double Half = (FEwigfelsRunePuzzle::GridSize - 1) * 0.5;
		return Size * 0.5 + FVector2D((P.X - Half) * Cell, (P.Y - Half) * Cell);
	}

	TWeakObjectPtr<UEwigfelsRuneLockSubsystem> Runes;
};

// ---------------------------------------------------------------------------
// Ablauf

void UEwigfelsRuneLockSubsystem::Deinitialize()
{
	Close();
	Super::Deinitialize();
}

void UEwigfelsRuneLockSubsystem::ShowPreview()
{
	PreviewEnd = FPlatformTime::Seconds() + 1.2 + Puzzle.Path.Num() * 0.2;
}

void UEwigfelsRuneLockSubsystem::Open(UEwigfelsSpellCasterComponent* InHands, UEwigfelsSpellTargetComponent* InLock)
{
	if (!InHands || !InLock)
	{
		return;
	}
	// Jedes Schloss hat seine eigene Rune
	OpenRune(static_cast<int32>(GetTypeHash(InLock->ObjectId.IsNone() ? InLock->GetOwner()->GetName() : InLock->ObjectId.ToString())), InLock->LockStrokes,
		[Hands = TWeakObjectPtr<UEwigfelsSpellCasterComponent>(InHands), Lock = TWeakObjectPtr<UEwigfelsSpellTargetComponent>(InLock)]()
		{
			if (Hands.IsValid() && Lock.IsValid())
			{
				Hands->Server_LockSolved(Lock.Get());
			}
		});
}

void UEwigfelsRuneLockSubsystem::OpenRune(int32 Seed, int32 Strokes, TFunction<void()> InOnSolved)
{
	ULocalPlayer* LP = GetLocalPlayer();
	APlayerController* PC = LP ? LP->GetPlayerController(LP->GetWorld()) : nullptr;
	if (Widget.IsValid() || !PC || !LP->ViewportClient)
	{
		return;
	}
	OnSolved = MoveTemp(InOnSolved);
	Puzzle.Make(Seed, Strokes);
	ShowPreview();

	if (AEwigfelsCharacter* Character = Cast<AEwigfelsCharacter>(PC->GetPawn()))
	{
		Character->SetGameplayInputBlocked(true);
	}
	Widget = SNew(SEwigfelsRuneLockWidget, this);
	LP->ViewportClient->AddViewportWidgetForPlayer(LP, Widget.ToSharedRef(), 60);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Widget);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
}

void UEwigfelsRuneLockSubsystem::Close()
{
	if (!Widget.IsValid())
	{
		return;
	}
	ULocalPlayer* LP = GetLocalPlayer();
	if (LP && LP->ViewportClient)
	{
		LP->ViewportClient->RemoveViewportWidgetForPlayer(LP, Widget.ToSharedRef());
	}
	Widget.Reset();
	if (APlayerController* PC = LP ? LP->GetPlayerController(LP->GetWorld()) : nullptr)
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
		if (AEwigfelsCharacter* Character = Cast<AEwigfelsCharacter>(PC->GetPawn()))
		{
			Character->SetGameplayInputBlocked(false);
		}
	}
}

void UEwigfelsRuneLockSubsystem::Stroke(const FIntPoint& Direction)
{
	const bool bRight = Puzzle.Stroke(Direction);
	if (Puzzle.IsSolved())
	{
		const TFunction<void()> Solved = MoveTemp(OnSolved);
		Close();
		if (Solved)
		{
			Solved();
		}
	}
	else if (Puzzle.IsFailed())
	{
		Close();
	}
	else if (!bRight)
	{
		ShowPreview();
	}
}

#undef LOCTEXT_NAMESPACE

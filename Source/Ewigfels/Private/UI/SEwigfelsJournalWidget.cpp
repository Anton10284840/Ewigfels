// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "SEwigfelsJournalWidget.h"
#include "Settings/EwigfelsSettings.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "World/EwigfelsMissionDirector.h"
#include "World/EwigfelsSound.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "EwigfelsJournal"

using EJournalPage = UEwigfelsJournalSubsystem::EPage;

namespace
{
	const FLinearColor JoNight(0.022f, 0.014f, 0.06f, 0.94f);
	const FLinearColor JoPanel(0.035f, 0.022f, 0.085f, 0.85f);
	const FLinearColor JoGold(1.f, 0.8f, 0.42f);
	const FLinearColor JoText(0.94f, 0.94f, 1.f);
	const FLinearColor JoMuted(0.62f, 0.6f, 0.78f);
	const FLinearColor JoDone(0.55f, 1.f, 0.65f);
	const FLinearColor JoAqua(0.3f, 0.85f, 1.f);
	const FLinearColor JoInk(0.16f, 0.07f, 0.03f);

	FSlateFontInfo JoFont(const char* Face, int32 Size) { return FCoreStyle::GetDefaultFontStyle(Face, Size); }

	const FSlateBrush* JoRound()
	{
		static const FSlateRoundedBoxBrush Brush(FLinearColor::White, 16.f);
		return &Brush;
	}

	const FSlateBrush* JoDot()
	{
		static const FSlateRoundedBoxBrush Brush(FLinearColor::White, UE::Slate::FDeprecateVector2DParameter(16.f, 16.f)) /* halbe Höhe = immer rund */;
		return &Brush;
	}

	FText TypeName(EEwigfelsQuestType Type)
	{
		switch (Type)
		{
		case EEwigfelsQuestType::Main:    return LOCTEXT("Main", "Hauptgeschichte");
		case EEwigfelsQuestType::Series:  return LOCTEXT("Series", "Auftragsreihe");
		case EEwigfelsQuestType::Faction: return LOCTEXT("Faction", "Gruppenauftrag");
		default:                          return LOCTEXT("Side", "Nebenauftrag");
		}
	}
}

namespace
{
	FText KindName(FName Kind)
	{
		static const TMap<FName, FText> Names = {
			{ TEXT("essen"), LOCTEXT("KindFood", "Essen und Trinken") }, { TEXT("kleidung"), LOCTEXT("KindClothes", "Kleidung") }, { TEXT("ring"), LOCTEXT("KindRing", "Runenring") },
			{ TEXT("siegel"), LOCTEXT("KindSigil", "Siegel") }, { TEXT("rezept"), LOCTEXT("KindRecipe", "Rezept") }, { TEXT("kodex"), LOCTEXT("KindCodex", "Kodexseite") },
			{ TEXT("reise"), LOCTEXT("KindTravel", "Reisen") }, { TEXT("tier"), LOCTEXT("KindAnimal", "Tiere") }, { TEXT("andenken"), LOCTEXT("KindKeepsake", "Andenken") } };
		const FText* Name = Names.Find(Kind);
		return Name ? *Name : Names[TEXT("andenken")];
	}

	FLinearColor KindColor(FName Kind)
	{
		return Kind == TEXT("essen") ? JoDone : Kind == TEXT("siegel") || Kind == TEXT("kodex") ? FLinearColor(0.72f, 0.55f, 1.f)
			: Kind == TEXT("ring") ? JoGold : Kind == TEXT("reise") || Kind == TEXT("tier") ? FLinearColor(1.f, 0.6f, 0.45f) : JoAqua;
	}
}

// ---------------------------------------------------------------------------
// Kartenblatt

/** Karte mit Rad-Zoom und Ziehen. Klick setzt die eigene Markierung, Rechtsklick nimmt sie weg. */
class SEwigfelsMapView : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SEwigfelsMapView) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, UEwigfelsJournalSubsystem* InJournal)
	{
		Journal = InJournal;
		SetClipping(EWidgetClipping::ClipToBounds);
		if (InJournal && InJournal->GetMap())
		{
			Brush.SetResourceObject(InJournal->GetMap());
			Brush.ImageSize = FVector2D(1024.0, 1024.0);
		}
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(900.0, 900.0); }

	void ZoomBy(float Steps) { Zoom = FMath::Clamp(Zoom * FMath::Pow(1.2f, Steps), 1.f, 5.f); Clamp(); }
	void Pan(const FVector2D& Delta) { Center += Delta / Zoom; Clamp(); }
	void PinAtCenter() { SetPin(Center); }

	/** Auf einem bekannten Ort rastet die Markierung ein, ein zweites Mal reist hin. */
	void SetPin(const FVector2D& OnMap)
	{
		if (UEwigfelsJournalSubsystem* J = Journal.Get())
		{
			const FVector2D Point = FEwigfelsMapMath::ToWorld(OnMap, J->GetMapCenter(), UEwigfelsJournalSubsystem::MapExtent);
			const double Reach = 30.0 * UEwigfelsJournalSubsystem::MapExtent / (LastSide * Zoom);
			const TArray<UEwigfelsJournalSubsystem::FStop> Stops = J->GetStops();
			const UEwigfelsJournalSubsystem::FStop* Near = nullptr;
			double Best = Reach;
			for (const UEwigfelsJournalSubsystem::FStop& S : Stops)
			{
				const double Far = FVector2D::Distance(FVector2D(S.Location), Point);
				if (Far < Best) { Best = Far; Near = &S; }
			}
			if (Near)
			{
				if (IsPinned(*J, *Near)) { J->Travel(*Near); }
				else { J->SetPinAt(*Near); }
				return;
			}
			J->SetPin(FEwigfelsMapMath::ToWorld(OnMap, J->GetMapCenter(), UEwigfelsJournalSubsystem::MapExtent));
		}
	}

	bool bCross = false;

	virtual FReply OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event) override
	{
		// Punkt unter dem Zeiger bleibt stehen
		const FVector2D Mouse = FVector2D(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()));
		const FVector2D Before = ToMap(Mouse, Geometry);
		ZoomBy(Event.GetWheelDelta());
		Center += Before - ToMap(Mouse, Geometry);
		Clamp();
		return FReply::Handled();
	}

	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override
	{
		if (Event.GetEffectingButton() == EKeys::RightMouseButton)
		{
			if (Journal.IsValid()) { Journal->ClearPin(); }
			return FReply::Handled();
		}
		Dragged = 0.f;
		return FReply::Handled().CaptureMouse(AsShared());
	}

	virtual FReply OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event) override
	{
		if (!HasMouseCapture())
		{
			return FReply::Unhandled();
		}
		const FVector2D Delta = FVector2D(Event.GetCursorDelta()) / Geometry.Scale;
		Dragged += Delta.Size();
		Center -= Delta / (Side(Geometry) * Zoom);
		Clamp();
		return FReply::Handled();
	}

	virtual FReply OnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event) override
	{
		if (!HasMouseCapture())
		{
			return FReply::Unhandled();
		}
		if (Dragged < 6.f)
		{
			SetPin(ToMap(FVector2D(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition())), Geometry));
		}
		return FReply::Handled().ReleaseMouseCapture();
	}

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Culling, FSlateWindowElementList& Out, int32 Layer,
		const FWidgetStyle& Style, bool bParentEnabled) const override
	{
		const UEwigfelsJournalSubsystem* J = Journal.Get();
		if (!J)
		{
			return Layer;
		}
		const FVector2D Size = FVector2D(Geometry.GetLocalSize());
		LastSide = Side(Geometry);
		auto Box = [&](const FSlateBrush* B, const FVector2D& Mid, const FVector2D& Extent, const FLinearColor& Color, int32 L)
		{
			FSlateDrawElement::MakeBox(Out, L, Geometry.ToPaintGeometry(Extent, FSlateLayoutTransform(Mid - Extent * 0.5)), B, ESlateDrawEffect::None, Color);
		};
		auto Lines = [&](const TArray<FVector2D>& Points, const FLinearColor& Color, float Width, int32 L)
		{
			FSlateDrawElement::MakeLines(Out, L, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, Color, true, Width);
		};
		auto Label = [&](const FString& Str, const FVector2D& Mid, int32 FontSize, const FLinearColor& Color, int32 L)
		{
			const FSlateFontInfo Font = JoFont("Bold", FontSize);
			const FVector2D M = FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Str, Font));
			FSlateDrawElement::MakeText(Out, L, Geometry.ToPaintGeometry(M, FSlateLayoutTransform(Mid - M * 0.5)), Str, Font, ESlateDrawEffect::None, Color);
		};

		Box(FCoreStyle::Get().GetBrush("GenericWhiteBox"), Size * 0.5, Size, FEwigfelsMapMath::Paper, Layer);
		if (Brush.GetResourceObject())
		{
			const double Full = Side(Geometry) * Zoom;
			Box(&Brush, Size * 0.5 + (FVector2D(0.5, 0.5) - Center) * Full, FVector2D(Full, Full), FLinearColor::White, Layer + 1);
		}

		const APlayerController* PC = J->GetLocalPlayer() ? J->GetLocalPlayer()->GetPlayerController(J->GetLocalPlayer()->GetWorld()) : nullptr;
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		auto OnSheet = [&](const FVector& World, bool& bInside)
		{
			const FVector2D P = ToLocal(FEwigfelsMapMath::ToMap(World, J->GetMapCenter(), UEwigfelsJournalSubsystem::MapExtent), Geometry);
			const FVector2D Held(FMath::Clamp(P.X, 26.0, Size.X - 26.0), FMath::Clamp(P.Y, 26.0, Size.Y - 26.0));
			bInside = Held.Equals(P, 0.5);
			return Held;
		};
		auto Marker = [&](const FVector& World, const FLinearColor& Color)
		{
			bool bInside = false;
			const FVector2D P = OnSheet(World, bInside);
			Box(JoDot(), P, FVector2D(28.0, 28.0), JoInk, Layer + 3);
			Box(JoDot(), P, FVector2D(21.0, 21.0), Color, Layer + 4);
			Box(JoDot(), P, FVector2D(8.0, 8.0), JoInk, Layer + 5);
			if (!bInside && Pawn) // liegt außerhalb des Blatts: Entfernung dazuschreiben
			{
				Label(FString::Printf(TEXT("%.0f m"), FVector::Dist2D(World, Pawn->GetActorLocation()) / 100.0),
					FVector2D(FMath::Clamp(P.X, 60.0, Size.X - 60.0), P.Y + (P.Y > Size.Y * 0.5 ? -28.0 : 28.0)), 13, JoInk, Layer + 5);
			}
		};

		const UGameInstance* GI = Pawn ? Pawn->GetGameInstance() : nullptr;
		const UEwigfelsQuestSubsystem* Quests = GI ? GI->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
		const AEwigfelsMissionDirector* Director = Pawn ? AEwigfelsMissionDirector::Find(Pawn->GetWorld()) : nullptr;
		if (Quests && Director && Director->IsMissionActive())
		{
			for (const FName& Name : Quests->GetTrackedMarkers())
			{
				FVector Spot;
				if (Director->GetMarkerLocation(Name, Spot)) { Marker(Spot, JoGold); }
			}
		}
		if (J->GetPin().IsSet())
		{
			Marker(J->GetPin().GetValue(), JoAqua);
		}
		for (const UEwigfelsJournalSubsystem::FStop& S : J->GetStops())
		{
			bool bInside = false;
			const FVector2D P = OnSheet(S.Location, bInside);
			if (!bInside) { continue; }
			const bool bPinned = IsPinned(*J, S);
			// Raute auf Pergament, wie ein Ortszeichen auf alten Karten
			const double R = 11.0;
			if (!bPinned)
			{
				Box(JoDot(), P, FVector2D(30.0, 30.0), FLinearColor(1.f, 0.95f, 0.8f, 0.8f), Layer + 3);
				Lines({ P + FVector2D(0.0, -R), P + FVector2D(R, 0.0), P + FVector2D(0.0, R), P + FVector2D(-R, 0.0), P + FVector2D(0.0, -R) }, FLinearColor(0.5f, 0.06f, 0.03f), 3.5f, Layer + 4);
			}
			auto Plate = [&](const FString& Str, double Y, int32 FontSize)
			{
				const FVector2D M = FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Str, JoFont("Bold", FontSize)));
				const FVector2D Mid(FMath::Clamp(P.X, M.X * 0.5 + 12.0, FMath::Max(M.X * 0.5 + 12.0, Size.X - M.X * 0.5 - 12.0)), P.Y + Y);
				Box(JoRound(), Mid, M + FVector2D(18.0, 6.0), FLinearColor(0.93f, 0.82f, 0.6f, 0.92f), Layer + 6);
				Label(Str, Mid, FontSize, JoInk, Layer + 7);
			};
			Plate(S.Name.ToString(), 30.0, 13);
			if (bPinned)
			{
				Plate((!J->CanTravel() ? LOCTEXT("TravelBlocked", "Reisen geht gerade nicht") : bCross ? LOCTEXT("TravelPad", "Noch einmal A: hinreisen") : LOCTEXT("TravelKey", "Noch einmal klicken: hinreisen")).ToString(), 58.0, 13);
			}
		}
		if (Pawn)
		{
			// Pfeil in Blickrichtung der Figur
			bool bInside = false;
			const FVector2D P = OnSheet(Pawn->GetActorLocation(), bInside);
			const FVector Face = Pawn->GetActorForwardVector();
			const FVector2D F = FVector2D(Face.X, Face.Y).GetSafeNormal();
			const FVector2D R(-F.Y, F.X);
			const TArray<FVector2D> Arrow = { P + F * 19.0, P - F * 12.0 + R * 12.0, P - F * 5.0, P - F * 12.0 - R * 12.0, P + F * 19.0 };
			Box(JoDot(), P, FVector2D(46.0, 46.0), FLinearColor(1.f, 0.95f, 0.8f, 0.55f), Layer + 5);
			Lines(Arrow, JoInk, 8.f, Layer + 6);
			Lines(Arrow, FLinearColor(0.75f, 0.08f, 0.05f), 4.f, Layer + 7);
		}

		// Windrose oben rechts, Maßstab unten links
		const FVector2D Rose(Size.X - 64.0, 74.0);
		Lines({ Rose + FVector2D(0.0, 30.0), Rose + FVector2D(0.0, -26.0) }, JoInk, 2.5f, Layer + 6);
		Lines({ Rose + FVector2D(-22.0, 0.0), Rose + FVector2D(22.0, 0.0) }, JoInk, 1.5f, Layer + 6);
		Lines({ Rose + FVector2D(-7.0, -12.0), Rose + FVector2D(0.0, -27.0), Rose + FVector2D(7.0, -12.0) }, JoInk, 2.5f, Layer + 6);
		Label(LOCTEXT("North", "N").ToString(), Rose + FVector2D(0.0, -42.0), 16, JoInk, Layer + 6);
		const double PerMeter = Side(Geometry) * Zoom / (UEwigfelsJournalSubsystem::MapExtent / 100.0);
		const int32 Meters = PerMeter * 50.0 < 260.0 ? 50 : (PerMeter * 20.0 < 260.0 ? 20 : 10);
		const FVector2D Foot(36.0, Size.Y - 34.0);
		Lines({ Foot + FVector2D(0.0, -7.0), Foot, Foot + FVector2D(Meters * PerMeter, 0.0), Foot + FVector2D(Meters * PerMeter, -7.0) }, JoInk, 2.5f, Layer + 6);
		Label(FString::Printf(TEXT("%d m"), Meters), Foot + FVector2D(Meters * PerMeter * 0.5, -14.0), 12, JoInk, Layer + 6);
		if (bCross)
		{
			for (const FVector2D& D : { FVector2D(1.0, 0.0), FVector2D(-1.0, 0.0), FVector2D(0.0, 1.0), FVector2D(0.0, -1.0) })
			{
				Lines({ Size * 0.5 + D * 7.0, Size * 0.5 + D * 20.0 }, FLinearColor(0.02f, 0.25f, 0.4f), 3.f, Layer + 8);
			}
		}
		return Layer + 8;
	}

private:
	static bool IsPinned(const UEwigfelsJournalSubsystem& J, const UEwigfelsJournalSubsystem::FStop& S) { return J.GetPin().IsSet() && FVector::Dist2D(J.GetPin().GetValue(), S.Location) < 1.0; }

	/** Das Blatt füllt die breitere Seite. */
	static double Side(const FGeometry& G) { return FMath::Max(G.GetLocalSize().X, G.GetLocalSize().Y); }
	FVector2D ToLocal(const FVector2D& M, const FGeometry& G) const { return FVector2D(G.GetLocalSize()) * 0.5 + (M - Center) * Side(G) * Zoom; }
	FVector2D ToMap(const FVector2D& L, const FGeometry& G) const { return (L - FVector2D(G.GetLocalSize()) * 0.5) / (Side(G) * Zoom) + Center; }
	void Clamp()
	{
		const double Half = 0.5 / Zoom;
		Center.X = FMath::Clamp(Center.X, Half, 1.0 - Half);
		Center.Y = FMath::Clamp(Center.Y, Half * 0.5, 1.0 - Half * 0.5); // das Blatt ist breiter als hoch
	}

	TWeakObjectPtr<UEwigfelsJournalSubsystem> Journal;
	FSlateBrush Brush;
	FVector2D Center = FVector2D(0.5, 0.5);
	float Zoom = 1.8f;
	float Dragged = 0.f;
	mutable double LastSide = 900.0;
};

// ---------------------------------------------------------------------------
// Buch

void SEwigfelsJournalWidget::Construct(const FArguments& InArgs)
{
	Journal = InArgs._Journal;
	const UEwigfelsInventorySubsystem* Bag = GetBag();
	const FEwigfelsShopDef* Shop = Bag && Journal.IsValid() ? Bag->FindShop(Journal->GetShop()) : nullptr;
	Tabs = Shop ? TArray<EJournalPage>{ EJournalPage::Buy, EJournalPage::Sell } : TArray<EJournalPage>{ EJournalPage::Quests, EJournalPage::Map, EJournalPage::Bag };
	TSharedRef<SHorizontalBox> TabRow = SNew(SHorizontalBox);
	for (const EJournalPage Tab : Tabs)
	{
		const FText Label = Tab == EJournalPage::Quests ? LOCTEXT("Quests", "Aufträge") : Tab == EJournalPage::Map ? LOCTEXT("Map", "Karte")
			: Tab == EJournalPage::Bag ? LOCTEXT("Bag", "Tasche") : Tab == EJournalPage::Buy ? LOCTEXT("TabBuy", "Kaufen") : LOCTEXT("TabSell", "Verkaufen");
		TabRow->AddSlot().AutoWidth()[BuildTab(Label, Tab)];
	}
	ChildSlot
	[
		SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox")).BorderBackgroundColor(JoNight).Padding(FMargin(90.f, 40.f, 90.f, 30.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 0.f, 0.f, 22.f)
			[
				TabRow
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, -48.f, 8.f, 22.f).HAlign(HAlign_Right)
			[
				SNew(STextBlock).Font(JoFont("Bold", 18)).ColorAndOpacity(JoGold).Visibility(EVisibility::HitTestInvisible)
				.Text_Lambda([this]() { const UEwigfelsInventorySubsystem* Bag = GetBag(); return FText::Format(LOCTEXT("Purse", "{0} Kronen"), Bag ? Bag->GetGold() : 0); })
			]
			+ SVerticalBox::Slot().FillHeight(1.f)[SAssignNew(Body, SBox)]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 18.f, 0.f, 0.f)[SAssignNew(Hint, SBox)]
		]
	];
	ShowPage(InArgs._Page);
}

const UEwigfelsQuestSubsystem* SEwigfelsJournalWidget::GetQuests() const
{
	const ULocalPlayer* LP = Journal.IsValid() ? Journal->GetLocalPlayer() : nullptr;
	const UGameInstance* GI = LP ? LP->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
}

void SEwigfelsJournalWidget::PlayUi(FName Id) const
{
	const ULocalPlayer* LP = Journal.IsValid() ? Journal->GetLocalPlayer() : nullptr;
	UEwigfelsSoundSubsystem::Play(LP ? LP->GetWorld() : nullptr, Id);
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildTab(const FText& Label, EJournalPage Target)
{
	return SNew(SButton).ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder")).IsFocusable(false).ContentPadding(FMargin(28.f, 4.f))
		.OnClicked_Lambda([this, Target]() { ShowPage(Target); return FReply::Handled(); })
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(STextBlock).Text(Label).Font(JoFont("Light", 28)).ColorAndOpacity_Lambda([this, Target]() { return FSlateColor(Page == Target ? JoGold : JoMuted); })
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 6.f, 0.f, 0.f)
			[
				SNew(SBox).HeightOverride(3.f)
				[SNew(SImage).Image(JoDot()).ColorAndOpacity_Lambda([this, Target]() { return FSlateColor(Page == Target ? JoGold : FLinearColor::Transparent); })]
			]
		];
}

void SEwigfelsJournalWidget::ShowPage(EJournalPage NewPage)
{
	if (Page != NewPage)
	{
		PlayUi(TEXT("UiWechsel"));
	}
	Page = NewPage;
	Selected = 0;
	Message = FText::GetEmpty();
	MapView.Reset();
	if (Page == EJournalPage::Quests)
	{
		Body->SetContent(BuildQuests());
	}
	else if (Page != EJournalPage::Map)
	{
		Body->SetContent(BuildItems());
	}
	else
	{
		SAssignNew(MapView, SEwigfelsMapView, Journal.Get());
		MapView->bCross = bPad;
		Body->SetContent(SNew(SBorder).BorderImage(JoRound()).BorderBackgroundColor(JoGold).Padding(3.f)[MapView.ToSharedRef()]);
	}
	Hint->SetContent(BuildHint());
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildHint()
{
	FText Line;
	if (Page == EJournalPage::Quests)
	{
		Line = bPad ? LOCTEXT("HintQuestPad", "Steuerkreuz: auswählen     A: verfolgen     LB / RB: Seite     Y: Steuerung anzeigen     Menü: Pausenmenü     B: zurück")
			: LOCTEXT("HintQuestKey", "Klick oder Pfeiltasten: auswählen     Enter: verfolgen     Q / E: Seite     Esc: zurück");
	}
	else if (Page != EJournalPage::Map)
	{
		const FText Verb = Page == EJournalPage::Buy ? LOCTEXT("VerbBuy", "kaufen") : Page == EJournalPage::Sell ? LOCTEXT("VerbSell", "verkaufen") : LOCTEXT("VerbUse", "benutzen");
		Line = FText::Format(bPad ? LOCTEXT("HintItemPad", "Steuerkreuz: auswählen     A: {0}     LB / RB: Seite     B: zurück")
			: LOCTEXT("HintItemKey", "Klick oder Pfeiltasten: auswählen     Enter: {0}     Q / E: Seite     Esc: zurück"), Verb);
	}
	else
	{
		Line = bPad ? LOCTEXT("HintMapPad", "Linker Stick: verschieben     LT / RT: Zoom     A: Markierung setzen, auf Orten zweimal: hinreisen     X: Markierung löschen     B: zurück")
			: LOCTEXT("HintMapKey", "Ziehen: verschieben     Mausrad: Zoom     Klick: Markierung setzen, auf Orten zweimal: hinreisen     Rechtsklick: Markierung löschen     Esc: zurück");
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 0.f, 0.f, 8.f)
		[
			SNew(STextBlock).Text_Lambda([this]() { return Message; }).Font(JoFont("Bold", 16)).ColorAndOpacity(JoGold)
			.Visibility_Lambda([this]() { return Message.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible; })
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
		[SNew(STextBlock).Text(Line).Font(JoFont("Regular", 14)).ColorAndOpacity(JoMuted)];
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildQuests()
{
	const UEwigfelsQuestSubsystem* Quests = GetQuests();
	Rows.Reset();
	RowWidgets.Reset();
	int32 ActiveCount = 0;
	if (Quests)
	{
		Rows = Quests->GetQuestsWithStatus(EEwigfelsQuestStatus::Active);
		ActiveCount = Rows.Num();
		Rows.Append(Quests->GetQuestsWithStatus(EEwigfelsQuestStatus::Completed));
	}
	if (Rows.IsEmpty())
	{
		return SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Text(LOCTEXT("None", "Noch keine Aufträge. Im Übungshof darfst du einfach zaubern."))
				.Font(JoFont("Light", 24)).ColorAndOpacity(JoMuted)
			];
	}
	SAssignNew(Scroll, SScrollBox).ScrollBarVisibility(EVisibility::Collapsed);
	auto Heading = [this](const FText& Label)
	{
		Scroll->AddSlot().Padding(8.f, 10.f, 0.f, 8.f)[SNew(STextBlock).Text(Label).Font(JoFont("Bold", 14)).ColorAndOpacity(JoMuted)];
	};
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		if (i == 0 && ActiveCount > 0) { Heading(LOCTEXT("Active", "AKTIV")); }
		if (i == ActiveCount)          { Heading(LOCTEXT("Done", "ERLEDIGT")); }
		FEwigfelsQuestDef Def;
		Quests->GetQuestDefinition(Rows[i], Def);
		const bool bActive = i < ActiveCount;
		Scroll->AddSlot().Padding(0.f, 3.f)[BuildRow(i, Def.Title, TypeName(Def.Type), FText::GetEmpty(), [this, i, bActive]()
		{
			const UEwigfelsQuestSubsystem* Q = GetQuests();
			const bool bTracked = Q && Rows.IsValidIndex(i) && Q->GetTrackedQuest() == Rows[i];
			return !bActive ? JoDone.CopyWithNewOpacity(0.5f) : (bTracked ? JoGold : JoMuted.CopyWithNewOpacity(0.35f));
		}, !bActive)];
	}
	const int32 Tracked = Rows.IndexOfByKey(Quests->GetTrackedQuest());
	Selected = FMath::Max(Tracked, 0);
	return WithDetails();
}

TSharedRef<SWidget> SEwigfelsJournalWidget::WithDetails()
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(0.36f).Padding(0.f, 0.f, 28.f, 0.f)[Scroll.ToSharedRef()]
		+ SHorizontalBox::Slot().FillWidth(0.64f)
		[
			SNew(SBorder).BorderImage(JoRound()).BorderBackgroundColor(JoPanel).Padding(FMargin(38.f, 30.f))
			[SAssignNew(Details, SBox)[BuildDetails(Rows[Selected])]]
		];
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildRow(int32 Index, const FText& Name, const FText& Note, const TAttribute<FText>& Right, TFunction<FLinearColor()> Dot, bool bDim)
{
	TSharedPtr<SWidget> Row;
	SAssignNew(Row, SButton).ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder")).IsFocusable(false).ContentPadding(0.f)
	.OnClicked_Lambda([this, Index]()
	{
		// Zweiter Klick auf dieselbe Zeile löst den Knopf aus
		if (Selected == Index) { Act(); } else { Select(Index); }
		return FReply::Handled();
	})
	[
		SNew(SBorder).BorderImage(JoRound()).Padding(FMargin(16.f, 11.f))
		.BorderBackgroundColor_Lambda([this, Index]() { return FSlateColor(Selected == Index ? FLinearColor(0.11f, 0.055f, 0.24f, 1.f) : JoPanel); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 13.f, 0.f)
			[SNew(SBox).WidthOverride(11.f).HeightOverride(11.f)[SNew(SImage).Image(JoDot()).ColorAndOpacity_Lambda([Dot]() { return FSlateColor(Dot()); })]]
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[SNew(STextBlock).Text(Name).Font(JoFont("Regular", 18)).AutoWrapText(true).ColorAndOpacity(bDim ? JoMuted : JoText)]
				+ SVerticalBox::Slot().AutoHeight()
				[SNew(STextBlock).Text(Note).Font(JoFont("Regular", 12)).ColorAndOpacity(JoMuted)]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12.f, 0.f, 0.f, 0.f)
			[SNew(STextBlock).Text(Right).Font(JoFont("Bold", 15)).ColorAndOpacity(JoGold)]
		]
	];
	RowWidgets.Add(Row);
	return Row.ToSharedRef();
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildButton(TFunction<FText()> Label, TFunction<bool()> Bright)
{
	return SNew(SButton).ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder")).IsFocusable(false).ContentPadding(0.f)
		.OnClicked_Lambda([this]() { Act(); return FReply::Handled(); })
		[
			SNew(SBorder).BorderImage(JoRound()).Padding(FMargin(24.f, 10.f))
			.BorderBackgroundColor_Lambda([Bright]() { return FSlateColor(Bright() ? JoGold : FLinearColor(0.2f, 0.16f, 0.3f)); })
			[
				SNew(STextBlock).Font(JoFont("Bold", 16)).Text_Lambda([Label]() { return Label(); })
				.ColorAndOpacity_Lambda([Bright]() { return FSlateColor(Bright() ? FLinearColor(0.08f, 0.04f, 0.15f) : JoGold); })
			]
		];
}

// ---------------------------------------------------------------------------
// Tasche und Laden

UEwigfelsInventorySubsystem* SEwigfelsJournalWidget::GetBag() const
{
	const ULocalPlayer* LP = Journal.IsValid() ? Journal->GetLocalPlayer() : nullptr;
	const UGameInstance* GI = LP ? LP->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr;
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildItems()
{
	const UEwigfelsInventorySubsystem* Bag = GetBag();
	const FEwigfelsShopDef* Shop = Bag && Journal.IsValid() ? Bag->FindShop(Journal->GetShop()) : nullptr;
	Rows.Reset();
	RowWidgets.Reset();
	if (Bag && Page == EJournalPage::Buy && Shop)
	{
		Rows = Shop->Wares.FilterByPredicate([Bag](FName Id) { return Bag->FindItem(Id) != nullptr; });
	}
	else if (Bag)
	{
		Rows = Bag->GetOwned();
		if (Page == EJournalPage::Sell)
		{
			Rows.RemoveAll([Bag](FName Id) { return Bag->FindItem(Id)->GetSellPrice() <= 0; });
		}
	}
	if (Rows.IsEmpty())
	{
		return SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Font(JoFont("Light", 24)).ColorAndOpacity(JoMuted)
				.Text(Page == EJournalPage::Sell ? LOCTEXT("NothingToSell", "Du hast nichts, was man hier kaufen möchte.") : LOCTEXT("BagEmpty", "Deine Tasche ist noch leer."))
			];
	}
	Selected = FMath::Clamp(Selected, 0, Rows.Num() - 1);
	SAssignNew(Scroll, SScrollBox).ScrollBarVisibility(EVisibility::Collapsed);
	if (Shop && !Shop->Greeting.IsEmpty() && Page == EJournalPage::Buy)
	{
		Scroll->AddSlot().Padding(8.f, 6.f, 0.f, 12.f)[SNew(STextBlock).Text(Shop->Greeting).Font(JoFont("Italic", 16)).ColorAndOpacity(JoMuted).AutoWrapText(true)];
	}
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		const FEwigfelsItemDef& Def = *Bag->FindItem(Rows[i]);
		const FText Right = Page == EJournalPage::Bag ? FText::Format(LOCTEXT("Times", "× {0}"), Bag->GetCount(Rows[i]))
			: FText::AsNumber(Page == EJournalPage::Buy ? Def.Price : Def.GetSellPrice());
		Scroll->AddSlot().Padding(0.f, 3.f)[BuildRow(i, Def.Name, KindName(Def.Kind), Right, [Color = KindColor(Def.Kind)]() { return Color; }, false)];
	}
	return WithDetails();
}

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildItemDetails(FName Item)
{
	const UEwigfelsInventorySubsystem* Bag = GetBag();
	const FEwigfelsItemDef* Def = Bag ? Bag->FindItem(Item) : nullptr;
	if (!Def)
	{
		return SNullWidget::NullWidget;
	}
	TSharedRef<SVerticalBox> Sheet = SNew(SVerticalBox);
	auto Add = [&Sheet](const FText& Label, const char* Face, int32 Size, const FLinearColor& Color, float Space)
	{
		Sheet->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, Space)[SNew(STextBlock).Text(Label).Font(JoFont(Face, Size)).ColorAndOpacity(Color).AutoWrapText(true)];
	};
	Add(KindName(Def->Kind), "Bold", 13, KindColor(Def->Kind), 4.f);
	Add(Def->Name, "Light", 34, JoGold, 14.f);
	Add(Def->Description, "Regular", 18, JoText, 22.f);
	if (Def->Heal > 0.f) { Add(FText::Format(LOCTEXT("Heals", "Gibt {0} Leben zurück"), FMath::RoundToInt(Def->Heal)), "Regular", 18, JoDone, 4.f); }
	if (Def->Atem > 0.f) { Add(FText::Format(LOCTEXT("Breath", "Gibt {0} Atem zurück"), FMath::RoundToInt(Def->Atem)), "Regular", 18, JoAqua, 4.f); }
	if (Page != EJournalPage::Bag) { Add(FText::Format(LOCTEXT("Owned", "In deiner Tasche: {0}"), Bag->GetCount(Item)), "Regular", 16, JoMuted, 4.f); }
	Sheet->AddSlot().FillHeight(1.f)[SNullWidget::NullWidget];
	if (Page != EJournalPage::Bag || Def->IsUsable())
	{
		const int32 Price = Page == EJournalPage::Buy ? Def->Price : Def->GetSellPrice();
		const FText Label = Page == EJournalPage::Buy ? FText::Format(LOCTEXT("Buy", "Kaufen für {0} Kronen"), Price)
			: Page == EJournalPage::Sell ? FText::Format(LOCTEXT("Sell", "Verkaufen für {0} Kronen"), Price) : LOCTEXT("Use", "Benutzen");
		const bool bBuy = Page == EJournalPage::Buy;
		Sheet->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0.f, 18.f, 0.f, 0.f)
		[
			BuildButton([Label]() { return Label; }, [this, bBuy, Price]() { const UEwigfelsInventorySubsystem* B = GetBag(); return !bBuy || (B && B->GetGold() >= Price); })
		];
	}
	return Sheet;
}

void SEwigfelsJournalWidget::RefreshItems()
{
	const float Offset = Scroll.IsValid() ? Scroll->GetScrollOffset() : 0.f;
	Body->SetContent(BuildItems());
	if (Scroll.IsValid()) { Scroll->SetScrollOffset(Offset); }
}

void SEwigfelsJournalWidget::Act()
{
	if (Page == EJournalPage::Quests)
	{
		Track();
		return;
	}
	UEwigfelsInventorySubsystem* Bag = GetBag();
	const APlayerController* PC = Journal.IsValid() && Journal->GetLocalPlayer() ? Journal->GetLocalPlayer()->GetPlayerController(nullptr) : nullptr;
	if (!Bag || !Rows.IsValidIndex(Selected))
	{
		return;
	}
	const FName Item = Rows[Selected];
	const bool bDone = Page == EJournalPage::Buy ? Bag->Buy(Item) : Page == EJournalPage::Sell ? Bag->Sell(Item) : Bag->Use(Item, PC ? PC->GetPawn() : nullptr);
	if (bDone)
	{
		Message = FText::GetEmpty();
		PlayUi(TEXT("UiOk"));
		RefreshItems();
	}
	else if (Page == EJournalPage::Buy)
	{
		Message = LOCTEXT("TooExpensive", "Dafür reichen deine Kronen noch nicht.");
	}
	else if (Page == EJournalPage::Bag && Bag->FindItem(Item) && Bag->FindItem(Item)->IsUsable())
	{
		Message = LOCTEXT("NoNeed", "Das brauchst du gerade nicht.");
	}
}

void SEwigfelsJournalWidget::SwitchPage(int32 Step)
{
	const int32 At = Tabs.IndexOfByKey(Page);
	ShowPage(Tabs[(FMath::Max(At, 0) + Step + Tabs.Num()) % Tabs.Num()]);
}

// ---------------------------------------------------------------------------
// Aufträge, rechte Seite

TSharedRef<SWidget> SEwigfelsJournalWidget::BuildDetails(FName QuestId)
{
	if (Page != EJournalPage::Quests)
	{
		return BuildItemDetails(QuestId);
	}
	const UEwigfelsQuestSubsystem* Quests = GetQuests();
	FEwigfelsQuestDef Def;
	if (!Quests || !Quests->GetQuestDefinition(QuestId, Def))
	{
		return SNullWidget::NullWidget;
	}
	const bool bActive = Quests->GetQuestStatus(QuestId) == EEwigfelsQuestStatus::Active;
	TSharedRef<SScrollBox> Page1 = SNew(SScrollBox).ScrollBarVisibility(EVisibility::Collapsed);
	auto Add = [&Page1](const FText& Label, const char* Face, int32 Size, const FLinearColor& Color, float Space)
	{
		Page1->AddSlot().Padding(0.f, 0.f, 0.f, Space)[SNew(STextBlock).Text(Label).Font(JoFont(Face, Size)).ColorAndOpacity(Color).AutoWrapText(true).LineHeightPercentage(1.15f)];
	};
	Add(TypeName(Def.Type), "Bold", 13, JoAqua, 4.f);
	Add(Def.Title, "Light", 34, JoGold, 14.f);
	Add(Def.Summary, "Regular", 18, JoText, 22.f);
	if (bActive)
	{
		const FText Stage = Quests->GetCurrentStageText(QuestId);
		if (!Stage.IsEmpty())
		{
			Add(LOCTEXT("Now", "JETZT"), "Bold", 13, JoMuted, 6.f);
			Add(Stage, "Italic", 17, JoText, 16.f);
		}
		for (const FEwigfelsObjectiveView& O : Quests->GetCurrentObjectives(QuestId))
		{
			FText Label = O.Text;
			if (O.Required > 1) { Label = FText::Format(LOCTEXT("Count", "{0}  ({1} von {2})"), O.Text, O.Current, O.Required); }
			if (O.bOptional)    { Label = FText::Format(LOCTEXT("Optional", "{0}  (freiwillig)"), Label); }
			Page1->AddSlot().Padding(0.f, 0.f, 0.f, 9.f)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(2.f, 8.f, 14.f, 0.f)
				[SNew(SBox).WidthOverride(11.f).HeightOverride(11.f)[SNew(SImage).Image(JoDot()).ColorAndOpacity(O.bDone ? JoDone : JoGold)]]
				+ SHorizontalBox::Slot().FillWidth(1.f)
				[SNew(STextBlock).Text(Label).Font(JoFont("Regular", 18)).AutoWrapText(true).ColorAndOpacity(O.bDone ? JoDone.CopyWithNewOpacity(0.75f) : JoText)]
			];
		}
	}
	if (Def.Rewards.Xp > 0 || Def.Rewards.Gold > 0)
	{
		Page1->AddSlot()[SNew(SBox).HeightOverride(14.f)];
		Add(LOCTEXT("Reward", "BELOHNUNG"), "Bold", 13, JoMuted, 6.f);
		if (Def.Rewards.Xp > 0)   { Add(FText::Format(LOCTEXT("Xp", "{0} Erfahrung"), Def.Rewards.Xp), "Regular", 18, JoText, 2.f); }
		if (Def.Rewards.Gold > 0) { Add(FText::Format(LOCTEXT("Gold", "{0} Kronen"), Def.Rewards.Gold), "Regular", 18, JoText, 2.f); }
	}
	TSharedRef<SVerticalBox> Sheet = SNew(SVerticalBox) + SVerticalBox::Slot().FillHeight(1.f)[Page1];
	if (bActive)
	{
		Sheet->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0.f, 18.f, 0.f, 0.f)
		[
			BuildButton([this, QuestId]() { const UEwigfelsQuestSubsystem* Q = GetQuests(); return Q && Q->GetTrackedQuest() == QuestId ? LOCTEXT("Tracked", "Wird verfolgt") : LOCTEXT("Track", "Verfolgen"); },
				[this, QuestId]() { const UEwigfelsQuestSubsystem* Q = GetQuests(); return !Q || Q->GetTrackedQuest() != QuestId; })
		];
	}
	return Sheet;
}

void SEwigfelsJournalWidget::Select(int32 Index)
{
	if (!Rows.IsValidIndex(Index) || Index == Selected)
	{
		return;
	}
	Selected = Index;
	Message = FText::GetEmpty();
	Details->SetContent(BuildDetails(Rows[Index]));
	Scroll->ScrollDescendantIntoView(RowWidgets[Index]);
	PlayUi(TEXT("UiWechsel"));
}

void SEwigfelsJournalWidget::Track()
{
	UEwigfelsQuestSubsystem* Quests = const_cast<UEwigfelsQuestSubsystem*>(GetQuests());
	if (Quests && Rows.IsValidIndex(Selected) && Quests->GetQuestStatus(Rows[Selected]) == EEwigfelsQuestStatus::Active)
	{
		Quests->SetTrackedQuest(Rows[Selected]);
		PlayUi(TEXT("UiOk"));
	}
}

FReply SEwigfelsJournalWidget::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	UEwigfelsJournalSubsystem* J = Journal.Get();
	if (!J)
	{
		return FReply::Unhandled();
	}
	const FKey Key = Event.GetKey();
	if (Key.IsGamepadKey() != bPad)
	{
		bPad = Key.IsGamepadKey();
		Hint->SetContent(BuildHint());
		if (MapView.IsValid()) { MapView->bCross = bPad; }
	}
	const bool bShop = !Tabs.Contains(EJournalPage::Quests);
	const UEwigfelsSettings* Own = UEwigfelsSettings::Get();
	const FKey QuestKey = Own->KeyFor(TEXT("Journal")), MapKey = Own->KeyFor(TEXT("Map")), BagKey = Own->KeyFor(TEXT("Bag"));
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right || Key == EKeys::Gamepad_Special_Left || (Key == QuestKey && Page == EJournalPage::Quests) || (Key == MapKey && Page == EJournalPage::Map)
		|| (Key == BagKey && Page == EJournalPage::Bag))
	{
		PlayUi(TEXT("UiWechsel"));
		J->Close();
	}
	else if (Key == EKeys::Gamepad_FaceButton_Top || Key == Own->KeyFor(TEXT("Help")))
	{
		J->CloseAndShowHelp();
	}
	else if (Key == EKeys::Gamepad_Special_Right)
	{
		J->CloseAndOpenPause(); // im Spiel gehört die Menü-Taste dem Zauberbuch
	}
	else if (Key == QuestKey && !bShop) { ShowPage(EJournalPage::Quests); }
	else if (Key == MapKey && !bShop) { ShowPage(EJournalPage::Map); }
	else if (Key == BagKey && !bShop) { ShowPage(EJournalPage::Bag); }
	else if (Key == EKeys::Q || Key == EKeys::Gamepad_LeftShoulder)  { SwitchPage(-1); }
	else if (Key == EKeys::E || Key == EKeys::Gamepad_RightShoulder) { SwitchPage(1); }
	else if (HasList())
	{
		if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up)               { Select(Selected - 1); }
		else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down)     { Select(Selected + 1); }
		else if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom)                              { Act(); }
	}
	else if (MapView.IsValid())
	{
		constexpr double Step = 0.06;
		if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up)              { MapView->Pan(FVector2D(0.0, -Step)); }
		else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down)     { MapView->Pan(FVector2D(0.0, Step)); }
		else if (Key == EKeys::Left || Key == EKeys::A || Key == EKeys::Gamepad_DPad_Left)     { MapView->Pan(FVector2D(-Step, 0.0)); }
		else if (Key == EKeys::Right || Key == EKeys::D || Key == EKeys::Gamepad_DPad_Right)   { MapView->Pan(FVector2D(Step, 0.0)); }
		else if (Key == EKeys::Gamepad_LeftTrigger || Key == EKeys::Hyphen || Key == EKeys::Subtract) { MapView->ZoomBy(-1.f); }
		else if (Key == EKeys::Gamepad_RightTrigger || Key == EKeys::Equals || Key == EKeys::Add)     { MapView->ZoomBy(1.f); }
		else if (Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom)               { MapView->PinAtCenter(); PlayUi(TEXT("UiOk")); }
		else if (Key == EKeys::Delete || Key == EKeys::Gamepad_FaceButton_Left)                { J->ClearPin(); PlayUi(TEXT("UiWechsel")); }
	}
	return FReply::Handled();
}

FReply SEwigfelsJournalWidget::OnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event)
{
	if (Event.GetKey() == EKeys::Gamepad_LeftX)      { Stick.X = Event.GetAnalogValue(); }
	else if (Event.GetKey() == EKeys::Gamepad_LeftY) { Stick.Y = -Event.GetAnalogValue(); }
	return FReply::Handled();
}

void SEwigfelsJournalWidget::Tick(const FGeometry& Geometry, const double Time, const float Dt)
{
	SCompoundWidget::Tick(Geometry, Time, Dt);
	if (MapView.IsValid() && Stick.SizeSquared() > 0.04)
	{
		MapView->Pan(Stick * Dt * 0.8);
	}
}

#undef LOCTEXT_NAMESPACE

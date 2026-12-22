// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Quest/EwigfelsQuestTypes.h"
#include "Styling/SlateBrush.h"
#include "UI/EwigfelsJournal.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SEwigfelsMapView;
class SScrollBox;
class UEwigfelsInventorySubsystem;
class UEwigfelsQuestSubsystem;

/** Reisebuch: oben die Reiter Aufträge und Karte, darunter die Seite. Maus, Tastatur und Controller gleichwertig. */
class SEwigfelsJournalWidget : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SEwigfelsJournalWidget) : _Page(UEwigfelsJournalSubsystem::EPage::Quests) {}
		SLATE_ARGUMENT(UEwigfelsJournalSubsystem*, Journal)
		SLATE_ARGUMENT(UEwigfelsJournalSubsystem::EPage, Page)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	void ShowPage(UEwigfelsJournalSubsystem::EPage NewPage);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event) override;
	virtual void Tick(const FGeometry& Geometry, const double Time, const float Dt) override;

private:
	TSharedRef<SWidget> BuildTab(const FText& Label, UEwigfelsJournalSubsystem::EPage Target);
	TSharedRef<SWidget> BuildQuests();
	TSharedRef<SWidget> BuildDetails(FName QuestId);
	/** Tasche, Kaufen und Verkaufen: gleiche Liste, anderer Knopf. */
	TSharedRef<SWidget> BuildItems();
	TSharedRef<SWidget> BuildItemDetails(FName Item);
	TSharedRef<SWidget> BuildRow(int32 Index, const FText& Name, const FText& Note, const TAttribute<FText>& Right, TFunction<FLinearColor()> Dot, bool bDim);
	TSharedRef<SWidget> BuildButton(TFunction<FText()> Label, TFunction<bool()> Bright);
	TSharedRef<SWidget> WithDetails();
	void RefreshItems();
	/** Enter, A oder der Knopf: verfolgen, benutzen, kaufen, verkaufen. */
	void Act();
	void SwitchPage(int32 Step);
	bool HasList() const { return Page != UEwigfelsJournalSubsystem::EPage::Map; }
	UEwigfelsInventorySubsystem* GetBag() const;
	TSharedRef<SWidget> BuildHint();
	void Select(int32 Index);
	void Track();
	void PlayUi(FName Id) const;
	const UEwigfelsQuestSubsystem* GetQuests() const;

	TWeakObjectPtr<UEwigfelsJournalSubsystem> Journal;
	UEwigfelsJournalSubsystem::EPage Page = UEwigfelsJournalSubsystem::EPage::Quests;
	/** Aktive zuerst, dann erledigte. */
	TArray<FName> Rows;
	TArray<TSharedPtr<SWidget>> RowWidgets;
	int32 Selected = 0;
	/** Reiter von links nach rechts. */
	TArray<UEwigfelsJournalSubsystem::EPage> Tabs;
	bool bPad = false;
	/** Kurzer Hinweis über der Fußzeile, z. B. zu wenig Geld. */
	FText Message;
	FVector2D Stick = FVector2D::ZeroVector;

	TSharedPtr<SBox> Body;
	TSharedPtr<SBox> Details;
	TSharedPtr<SBox> Hint;
	TSharedPtr<SScrollBox> Scroll;
	TSharedPtr<SEwigfelsMapView> MapView;
};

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
	bool bPad = false;
	FVector2D Stick = FVector2D::ZeroVector;

	TSharedPtr<SBox> Body;
	TSharedPtr<SBox> Details;
	TSharedPtr<SBox> Hint;
	TSharedPtr<SScrollBox> Scroll;
	TSharedPtr<SEwigfelsMapView> MapView;
};

// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "UI/EwigfelsTitleMenu.h"

class SBox;
class SButton;
class SVerticalBox;

/** Startbildschirm und Pausenmenü: Titel, wenige große Einträge, eine Seite Einstellungen. Maus, Tastatur und Controller gleichwertig. */
class SEwigfelsTitleWidget : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SEwigfelsTitleWidget) {}
		SLATE_ARGUMENT(UEwigfelsTitleMenuSubsystem*, Menu)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	void ShowSettings(bool bShow);

	/** Unterseiten der Einstellungen. */
	enum class EPage : uint8 { Overview, Controls, Sound, Graphics, Comfort, Difficulty, Keys };
	void ShowPage(EPage NewPage);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnFocusReceived(const FGeometry& MyGeometry, const FFocusEvent& InFocusEvent) override;
	virtual FReply OnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnPreviewMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& CullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	void Rebuild();
	TSharedRef<SButton> AddEntry(const TAttribute<FText>& Label, const FText& Note, TFunction<void()> OnClick, int32 Size = 26);
	void AddSlider(const FText& Label, float& Value, float Min, float Max);
	void AddToggle(const FText& Label, bool& Value);
	void AddChoice(const FText& Label, TFunction<FText()> Current, TFunction<void()> Next);
	void BuildSettings();
	/** Wartet eine Zeile auf ihre neue Taste, geht der Druck dorthin. */
	bool CaptureKey(const FKey& Key);
	void PlayUi(FName Id) const;

	TWeakObjectPtr<UEwigfelsTitleMenuSubsystem> Menu;
	TSharedPtr<SVerticalBox> List;
	TSharedPtr<SWidget> FirstFocus;
	bool bSettings = false;
	EPage Page = EPage::Overview;
	bool bConfirmNew = false;
	FName WaitingFor;
	bool bKeyRefused = false;
};

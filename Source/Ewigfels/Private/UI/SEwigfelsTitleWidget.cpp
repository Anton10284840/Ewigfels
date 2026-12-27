// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "SEwigfelsTitleWidget.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Character/EwigfelsInputSetup.h"
#include "EwigfelsLanguage.h"
#include "Framework/Application/SlateApplication.h"
#include "Settings/EwigfelsSettings.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#include "World/EwigfelsSound.h"

#define LOCTEXT_NAMESPACE "EwigfelsTitle"

namespace
{
	const FLinearColor TiText(0.95f, 0.94f, 1.f);
	const FLinearColor TiMuted(0.72f, 0.74f, 0.88f);
	const FLinearColor TiGold(1.f, 0.8f, 0.42f);
	const FLinearColor TiNight(0.012f, 0.018f, 0.06f);

	FSlateFontInfo TiFont(const char* Face, int32 Size, int32 Spacing = 0)
	{
		FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle(Face, Size);
		Font.LetterSpacing = Spacing;
		return Font;
	}

	const FSlateBrush* TiDot()
	{
		static const FSlateRoundedBoxBrush Brush(FLinearColor::White, 8.f);
		return &Brush;
	}

	const FSliderStyle* TiSlider()
	{
		static const FSlateRoundedBoxBrush Bar(FLinearColor(1.f, 1.f, 1.f, 0.22f), 3.f);
		static const FSlateRoundedBoxBrush BarLit(FLinearColor(1.f, 0.8f, 0.42f, 0.75f), 3.f);
		static const FSlateRoundedBoxBrush Thumb(FLinearColor(1.f, 0.86f, 0.55f), 10.f, FVector2f(20.f, 20.f));
		static const FSliderStyle Style = FSliderStyle().SetNormalBarImage(Bar).SetHoveredBarImage(BarLit).SetDisabledBarImage(Bar)
			.SetNormalThumbImage(Thumb).SetHoveredThumbImage(Thumb).SetDisabledThumbImage(Thumb).SetBarThickness(6.f);
		return &Style;
	}
}

void SEwigfelsTitleWidget::Construct(const FArguments& InArgs)
{
	if (!GIsEditor)
	{
		// Der blaue Standard-Rahmen der Engine stört, der goldene Strich zeigt die Auswahl schon
		// (FCoreStyle::SetFocusBrush stürzt mit der UnrealEditor.exe ab: dort ist nur der App-Stil gesetzt.) Der Stil löscht den Pinsel am Ende selbst.
		static const bool bFrameOff = [] { static_cast<FSlateStyleSet&>(const_cast<ISlateStyle&>(FCoreStyle::Get())).Set("FocusRectangle", static_cast<FSlateBrush*>(new FSlateNoResource())); return true; }();
	}
	Menu = InArgs._Menu;
	const bool bPause = Menu.IsValid() && Menu->IsPauseMenu();
	ForceVolatile(true);

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(120.f, 0.f, 0.f, 40.f)
		[
			SNew(SBox).WidthOverride(620.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(STextBlock)
					.Text(bPause ? LOCTEXT("Paused", "PAUSE") : LOCTEXT("GameName", "NOCTURNA"))
					.Font(TiFont("Light", bPause ? 48 : 68, 240))
					.ColorAndOpacity(TiText)
					.ShadowOffset(FVector2D(0.f, 3.f)).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.05f, 0.6f))
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(6.f, 14.f, 0.f, 40.f)
				[
					SNew(SBox).WidthOverride(96.f).HeightOverride(3.f)
					[
						SNew(SImage).Image(TiDot()).ColorAndOpacity(TiGold)
					]
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SAssignNew(List, SVerticalBox)
				]
			]
		]
		// Unten links: Ladebalken, verschwindet von selbst
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(126.f, 0.f, 0.f, 54.f)
		[
			SNew(SVerticalBox)
			.Visibility_Lambda([this]() { return Menu.IsValid() && !Menu->IsPauseMenu() && Menu->GetLoadProgress() < 1.f ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 8.f)
			[
				SNew(STextBlock).Text(LOCTEXT("Loading", "Zauber und Figuren werden geladen")).Font(TiFont("Regular", 12)).ColorAndOpacity(TiMuted)
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SOverlay)
				+ SOverlay::Slot().HAlign(HAlign_Left)[SNew(SBox).WidthOverride(260.f).HeightOverride(4.f)[SNew(SImage).Image(TiDot()).ColorAndOpacity(FLinearColor(1.f, 1.f, 1.f, 0.18f))]]
				+ SOverlay::Slot().HAlign(HAlign_Left)
				[
					SNew(SBox).HeightOverride(4.f)
					.WidthOverride_Lambda([this]() { return FOptionalSize(260.f * (Menu.IsValid() ? Menu->GetLoadProgress() : 1.f)); })
					[SNew(SImage).Image(TiDot()).ColorAndOpacity(TiGold)]
				]
			]
		]
	];
	Rebuild();
}

void SEwigfelsTitleWidget::ShowSettings(bool bShow)
{
	if (bSettings && !bShow)
	{
		UEwigfelsSettings::Get()->SaveConfig();
	}
	bSettings = bShow;
	ShowPage(EPage::Overview);
}

void SEwigfelsTitleWidget::ShowPage(EPage NewPage)
{
	if (bSettings)
	{
		UEwigfelsSettings::Get()->SaveConfig();
	}
	Page = NewPage;
	bConfirmNew = false;
	WaitingFor = NAME_None;
	bKeyRefused = false;
	Rebuild();
	if (FirstFocus.IsValid())
	{
		FSlateApplication::Get().SetAllUserFocus(FirstFocus, EFocusCause::Navigation);
	}
}

void SEwigfelsTitleWidget::Rebuild()
{
	UEwigfelsTitleMenuSubsystem* M = Menu.Get();
	List->ClearChildren();
	FirstFocus.Reset();
	if (!M)
	{
		return;
	}
	const TWeakObjectPtr<UEwigfelsTitleMenuSubsystem> W = Menu;
	if (bSettings)
	{
		BuildSettings();
		return;
	}
	if (M->IsPauseMenu())
	{
		AddEntry(LOCTEXT("Resume", "Weiterspielen"), FText::GetEmpty(), [W]() { if (W.IsValid()) { W->Resume(); } });
		AddEntry(LOCTEXT("Settings", "Einstellungen"), FText::GetEmpty(), [this]() { ShowSettings(true); });
		AddEntry(LOCTEXT("ToTitle", "Zum Startbildschirm"), FText::GetEmpty(), [W]() { if (W.IsValid()) { W->BackToTitle(); } });
		AddEntry(LOCTEXT("Quit", "Beenden"), FText::GetEmpty(), [W]() { if (W.IsValid()) { W->QuitGame(); } });
		return;
	}
	const FText Info = M->GetContinueInfo();
	const bool bHasSave = !Info.IsEmpty();
	if (bHasSave)
	{
		AddEntry(LOCTEXT("Continue", "Fortsetzen"), Info, [W]() { if (W.IsValid()) { W->ContinueGame(); } });
	}
	AddEntry(TAttribute<FText>::CreateLambda([this]()
	{
		return bConfirmNew ? LOCTEXT("NewSure", "Wirklich neu beginnen?") : LOCTEXT("New", "Neues Spiel");
	}), FText::GetEmpty(), [this, W, bHasSave]()
	{
		// Der automatische Spielstand wird überschrieben, darum zweimal drücken
		if (bHasSave && !bConfirmNew)
		{
			bConfirmNew = true;
			return;
		}
		if (W.IsValid())
		{
			W->NewGame();
		}
	});
	AddEntry(LOCTEXT("Practice", "Übungshof"), LOCTEXT("PracticeNote", "Frei zaubern und kämpfen, ohne Geschichte"), [W]() { if (W.IsValid()) { W->Practice(); } });
	AddEntry(LOCTEXT("Settings", "Einstellungen"), FText::GetEmpty(), [this]() { ShowSettings(true); });
	AddEntry(LOCTEXT("Quit", "Beenden"), FText::GetEmpty(), [W]() { if (W.IsValid()) { W->QuitGame(); } });
}

void SEwigfelsTitleWidget::AddToggle(const FText& Label, bool& Value)
{
	bool* Ptr = &Value; // gehört dem Einstellungs-CDO
	AddChoice(Label, [Ptr]() { return *Ptr ? LOCTEXT("Yes", "ja") : LOCTEXT("No", "nein"); }, [Ptr]() { *Ptr = !*Ptr; });
}

void SEwigfelsTitleWidget::AddChoice(const FText& Label, TFunction<FText()> Current, TFunction<void()> Next)
{
	AddEntry(TAttribute<FText>::CreateLambda([Label, Current]()
	{
		return FText::Format(LOCTEXT("Choice", "{0}: {1}"), Label, Current());
	}), FText::GetEmpty(), Next);
}

void SEwigfelsTitleWidget::BuildSettings()
{
	UEwigfelsSettings* S = UEwigfelsSettings::Get();
	switch (Page)
	{
	case EPage::Keys:
		for (const FEwigfelsKeySlot& Slot : UEwigfelsSettings::KeySlots())
		{
			AddEntry(TAttribute<FText>::CreateLambda([this, S, Slot]()
			{
				const FText Key = WaitingFor != Slot.Id ? UEwigfelsSettings::KeyLabel(S->KeyFor(Slot.Id))
					: bKeyRefused ? LOCTEXT("KeyRefused", "diese Taste ist fest vergeben") : LOCTEXT("KeyWait", "neue Taste drücken");
				return FText::Format(LOCTEXT("Choice", "{0}: {1}"), Slot.Name, Key);
			}), FText::GetEmpty(), [this, Id = Slot.Id]() { WaitingFor = Id; bKeyRefused = false; }, 17);
		}
		AddEntry(LOCTEXT("KeysReset", "Alle Tasten zurücksetzen"), FText::GetEmpty(), [S]() { S->Keys.Reset(); UEwigfelsInputSetup::ReloadKeys(); }, 17);
		AddEntry(LOCTEXT("Back", "Zurück"), FText::GetEmpty(), [this]() { ShowPage(EPage::Controls); }, 17);
		return;
	case EPage::Controls:
		AddEntry(LOCTEXT("PageKeys", "Tasten belegen"), FText::GetEmpty(), [this]() { ShowPage(EPage::Keys); });
		AddSlider(LOCTEXT("AimPad", "Zielhilfe mit Controller"), S->AimAssistGamepad, 0.f, 1.f);
		AddSlider(LOCTEXT("AimMouse", "Zielhilfe mit Maus"), S->AimAssistMouse, 0.f, 1.f);
		AddSlider(LOCTEXT("LookPad", "Umsehen mit Controller"), S->LookSpeedGamepad, 0.5f, 2.f);
		AddSlider(LOCTEXT("LookMouse", "Umsehen mit Maus"), S->LookSpeedMouse, 0.5f, 2.f);
		AddSlider(LOCTEXT("Accel", "Kamera-Beschleunigung"), S->CameraAcceleration, 0.f, 1.5f);
		AddSlider(LOCTEXT("CombatCam", "Kamera folgt im Kampf dem Gegner"), S->CombatCamera, 0.f, 1.5f);
		AddSlider(LOCTEXT("Follow", "Folgekamera"), S->FollowCameraSpeed, 0.f, 1.5f);
		AddToggle(LOCTEXT("InvertY", "Hoch und runter vertauschen"), S->bInvertLookY);
		break;
	case EPage::Sound:
		AddSlider(LOCTEXT("VolMaster", "Gesamtlautstärke"), S->VolumeMaster, 0.f, 1.f);
		AddSlider(LOCTEXT("VolMusic", "Musik"), S->VolumeMusic, 0.f, 1.f);
		AddSlider(LOCTEXT("VolEffects", "Zauber, Kampf und Schritte"), S->VolumeEffects, 0.f, 1.f);
		AddSlider(LOCTEXT("VolAmbience", "Wetter und Natur"), S->VolumeAmbience, 0.f, 1.f);
		AddSlider(LOCTEXT("VolInterface", "Menü und Aufträge"), S->VolumeInterface, 0.f, 1.f);
		break;
	case EPage::Graphics:
		AddChoice(LOCTEXT("Quality", "Grafik"), []()
		{
			switch (UEwigfelsSettings::GetQuality())
			{
			case 1: return LOCTEXT("QualityMedium", "mittel");
			case 2: return LOCTEXT("QualityHigh", "hoch");
			case 3: return LOCTEXT("QualityEpic", "sehr hoch");
			default: return LOCTEXT("QualityLow", "niedrig");
			}
		}, []() { const int32 Q = UEwigfelsSettings::GetQuality(); UEwigfelsSettings::SetQuality((Q + 1) % 4); });
		AddChoice(LOCTEXT("FrameLimit", "Bilder pro Sekunde"), []()
		{
			const int32 Limit = UEwigfelsSettings::GetFrameLimit();
			return Limit > 0 ? FText::Format(LOCTEXT("FrameLimitN", "höchstens {0}"), Limit) : LOCTEXT("FrameLimitOff", "ohne Grenze");
		}, []()
		{
			const int32 Limit = UEwigfelsSettings::GetFrameLimit();
			UEwigfelsSettings::SetFrameLimit(Limit <= 0 ? 60 : Limit < 120 ? 120 : Limit < 144 ? 144 : 0);
		});
		AddChoice(LOCTEXT("VSync", "Bild mit dem Monitor abgleichen"), []() { return UEwigfelsSettings::IsVSync() ? LOCTEXT("Yes", "ja") : LOCTEXT("No", "nein"); },
			[]() { UEwigfelsSettings::SetVSync(!UEwigfelsSettings::IsVSync()); });
		AddChoice(LOCTEXT("MotionBlur", "Bewegungsunschärfe"), [S]() { return S->bMotionBlur ? LOCTEXT("Yes", "ja") : LOCTEXT("No", "nein"); },
			[S]() { S->bMotionBlur = !S->bMotionBlur; S->ApplyMotionBlur(); });
		break;
	case EPage::Comfort:
		AddSlider(LOCTEXT("SubtitleSize", "Größe der Untertitel"), S->SubtitleScale, 0.8f, 2.f);
		AddToggle(LOCTEXT("SubtitleBox", "Untertitel mit dunklem Hintergrund"), S->bSubtitleBackground);
		AddToggle(LOCTEXT("Compass", "Kompass"), S->bCompass);
		AddSlider(LOCTEXT("Shake", "Kamera-Wackeln"), S->CameraShake, 0.f, 1.f);
		AddToggle(LOCTEXT("Flashes", "Helle Blitze"), S->bScreenFlashes);
		AddChoice(LOCTEXT("ColorVision", "Farben anpassen bei"), [S]()
		{
			switch (S->ColorVision)
			{
			case 1: return LOCTEXT("ColorGreen", "Grünschwäche");
			case 2: return LOCTEXT("ColorRed", "Rotschwäche");
			case 3: return LOCTEXT("ColorBlue", "Blauschwäche");
			default: return LOCTEXT("ColorNone", "keiner Farbschwäche");
			}
		}, [S]() { S->ColorVision = (S->ColorVision + 1) % 4; S->ApplyColorVision(); });
		AddSlider(LOCTEXT("ColorStrength", "Stärke der Farbanpassung"), S->ColorVisionStrength, 0.f, 1.f);
		break;
	case EPage::Difficulty:
	{
		const TPair<FText, FText> Levels[] = {
			{ LOCTEXT("LevelStory", "Geschichte"), LOCTEXT("LevelStoryNote", "Schwache Gegner, viel Zeit zum Kontern") },
			{ LOCTEXT("LevelNormal", "Normal"), LOCTEXT("LevelNormalNote", "Ausgewogen, so ist das Spiel gedacht") },
			{ LOCTEXT("LevelHard", "Schwer"), LOCTEXT("LevelHardNote", "Gegner treffen härter und greifen öfter an") },
			{ LOCTEXT("LevelMaster", "Meister"), LOCTEXT("LevelMasterNote", "Fast doppelter Schaden, knappe Konter") },
		};
		for (int32 i = 0; i < UE_ARRAY_COUNT(Levels); ++i)
		{
			AddEntry(TAttribute<FText>::CreateLambda([S, i, Name = Levels[i].Key]()
			{
				return S->Difficulty == i ? FText::Format(LOCTEXT("LevelChosen", "{0} (gewählt)"), Name) : Name;
			}), Levels[i].Value, [S, i]() { S->Difficulty = i; });
		}
		AddSlider(LOCTEXT("EnemyDamage", "Schaden der Gegner"), S->EnemyDamageScale, 0.25f, 2.f);
		AddSlider(LOCTEXT("ParryTime", "Zeit zum Kontern"), S->ParryTimeScale, 0.5f, 2.f);
		break;
	}
	default:
		AddEntry(LOCTEXT("PageDifficulty", "Schwierigkeit"), FText::GetEmpty(), [this]() { ShowPage(EPage::Difficulty); });
		AddEntry(LOCTEXT("PageControls", "Steuerung"), FText::GetEmpty(), [this]() { ShowPage(EPage::Controls); });
		AddEntry(LOCTEXT("PageSound", "Ton"), FText::GetEmpty(), [this]() { ShowPage(EPage::Sound); });
		AddEntry(LOCTEXT("PageGraphics", "Grafik"), FText::GetEmpty(), [this]() { ShowPage(EPage::Graphics); });
		AddEntry(LOCTEXT("PageComfort", "Lesen und Sehen"), FText::GetEmpty(), [this]() { ShowPage(EPage::Comfort); });
		AddToggle(LOCTEXT("Companion", "Lio kämpft im Übungshof mit"), S->bCompanion);
		AddToggle(LOCTEXT("DayCycle", "Tag, Nacht und Wetter im Übungshof"), S->bDayCycle);
		AddEntry(TAttribute<FText>::CreateLambda([]()
		{
			return EwigfelsLanguage::Get() == TEXT("en") ? FText::AsCultureInvariant(TEXT("Language: English")) : FText::AsCultureInvariant(TEXT("Sprache: Deutsch"));
		}), FText::GetEmpty(), []() { EwigfelsLanguage::Set(EwigfelsLanguage::Get() == TEXT("en") ? TEXT("de") : TEXT("en")); });
		AddEntry(LOCTEXT("Back", "Zurück"), FText::GetEmpty(), [this]() { ShowSettings(false); });
		return;
	}
	AddEntry(LOCTEXT("Back", "Zurück"), FText::GetEmpty(), [this]() { ShowPage(EPage::Overview); });
}

void SEwigfelsTitleWidget::PlayUi(FName Id) const
{
	const ULocalPlayer* Player = Menu.IsValid() ? Menu->GetLocalPlayer() : nullptr;
	UEwigfelsSoundSubsystem::Play(Player ? Player->GetWorld() : nullptr, Id);
}

TSharedRef<SButton> SEwigfelsTitleWidget::AddEntry(const TAttribute<FText>& Label, const FText& Note, TFunction<void()> OnClick, int32 Size)
{
	TSharedRef<TWeakPtr<SButton>> Self = MakeShared<TWeakPtr<SButton>>();
	auto IsLit = [Self]()
	{
		const TSharedPtr<SButton> B = Self->Pin();
		return B.IsValid() && (B->IsHovered() || B->HasAnyUserFocus().IsSet());
	};
	TSharedPtr<SButton> Button;
	List->AddSlot().AutoHeight().Padding(0.f, Size / 9.f)
	[
		SAssignNew(Button, SButton)
		.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
		.ContentPadding(FMargin(6.f, Size / 4.f))
		.HAlign(HAlign_Left)
		.OnHovered_Lambda([this]() { PlayUi(TEXT("UiWechsel")); })
		.OnClicked_Lambda([this, OnClick]() { PlayUi(TEXT("UiOk")); OnClick(); return FReply::Handled(); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				// Goldener Strich wächst beim gewählten Eintrag heraus
				SNew(SBox).HeightOverride(3.f).WidthOverride_Lambda([IsLit]() { return FOptionalSize(IsLit() ? 28.f : 0.f); })
				[SNew(SImage).Image(TiDot()).ColorAndOpacity(TiGold)]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			.Padding(TAttribute<FMargin>::CreateLambda([IsLit]() { return FMargin(IsLit() ? 14.f : 0.f, 0.f, 0.f, 0.f); }))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(STextBlock).Text(Label).Font(TiFont("Regular", Size, 20))
					.ColorAndOpacity_Lambda([IsLit]() { return FSlateColor(IsLit() ? TiGold : TiText); })
					.ShadowOffset(FVector2D(0.f, 2.f)).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.05f, 0.5f))
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(STextBlock).Text(Note).Font(TiFont("Regular", 13)).ColorAndOpacity(TiMuted)
					.Visibility(Note.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible)
				]
			]
		]
	];
	*Self = Button;
	if (!FirstFocus.IsValid())
	{
		FirstFocus = Button;
	}
	return Button.ToSharedRef();
}

void SEwigfelsTitleWidget::AddSlider(const FText& Label, float& Value, float Min, float Max)
{
	float* Ptr = &Value; // gehört dem Einstellungs-CDO, lebt bis Programmende
	TSharedPtr<SSlider> Slider;
	TSharedRef<TWeakPtr<SSlider>> Self = MakeShared<TWeakPtr<SSlider>>();
	List->AddSlot().AutoHeight().Padding(6.f, 4.f, 60.f, 12.f)
	[
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(STextBlock).Text(Label).Font(TiFont("Regular", 18))
				.ColorAndOpacity_Lambda([Self]()
				{
					const TSharedPtr<SSlider> S = Self->Pin();
					return FSlateColor(S.IsValid() && (S->IsHovered() || S->HasAnyUserFocus().IsSet()) ? TiGold : TiText);
				})
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(STextBlock).Font(TiFont("Regular", 18)).ColorAndOpacity(TiMuted)
				.Text_Lambda([Ptr]() { return *Ptr <= 0.f ? LOCTEXT("Off", "aus") : FText::AsPercent(*Ptr); })
			]
		]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SAssignNew(Slider, SSlider).Style(TiSlider())
			.MinValue(Min).MaxValue(Max).StepSize(0.05f)
			.RequiresControllerLock(false)
			.Value_Lambda([Ptr]() { return *Ptr; })
			.OnValueChanged_Lambda([Ptr](float New) { *Ptr = FMath::RoundToFloat(New * 20.f) / 20.f; if (Ptr == &UEwigfelsSettings::Get()->ColorVisionStrength) { UEwigfelsSettings::Get()->ApplyColorVision(); } })
		]
	];
	*Self = Slider;
	if (!FirstFocus.IsValid())
	{
		FirstFocus = Slider;
	}
}

FReply SEwigfelsTitleWidget::OnFocusReceived(const FGeometry& MyGeometry, const FFocusEvent& InFocusEvent)
{
	return FirstFocus.IsValid() ? FReply::Handled().SetUserFocus(FirstFocus.ToSharedRef(), EFocusCause::SetDirectly) : FReply::Handled();
}

bool SEwigfelsTitleWidget::CaptureKey(const FKey& Key)
{
	if (WaitingFor.IsNone())
	{
		return false;
	}
	if (Key == EKeys::Escape || Key.IsGamepadKey())
	{
		WaitingFor = NAME_None; // abgebrochen
	}
	else if (UEwigfelsSettings::Get()->SetKey(WaitingFor, Key))
	{
		UEwigfelsInputSetup::ReloadKeys();
		WaitingFor = NAME_None;
		PlayUi(TEXT("UiOk"));
	}
	else
	{
		bKeyRefused = true;
	}
	return true;
}

FReply SEwigfelsTitleWidget::OnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	return CaptureKey(InKeyEvent.GetKey()) ? FReply::Handled() : FReply::Unhandled();
}

FReply SEwigfelsTitleWidget::OnPreviewMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return CaptureKey(MouseEvent.GetEffectingButton()) ? FReply::Handled() : FReply::Unhandled();
}

FReply SEwigfelsTitleWidget::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		if (bSettings && Page != EPage::Overview)
		{
			ShowPage(Page == EPage::Keys ? EPage::Controls : EPage::Overview);
		}
		else if (bSettings)
		{
			ShowSettings(false);
		}
		else if (Menu.IsValid() && Menu->IsPauseMenu())
		{
			Menu->Resume();
		}
		bConfirmNew = false;
		return FReply::Handled();
	}
	return SCompoundWidget::OnKeyDown(MyGeometry, InKeyEvent);
}

int32 SEwigfelsTitleWidget::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& CullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const
{
	// Links weich abdunkeln, rechts bleibt das Schloss frei
	const FVector2D Size = Geometry.GetLocalSize();
	const bool bPause = Menu.IsValid() && Menu->IsPauseMenu();
	auto Night = [](float A) { return FLinearColor(TiNight.R, TiNight.G, TiNight.B, A); };
	TArray<FSlateGradientStop> Stops;
	Stops.Add(FSlateGradientStop(FVector2D(0.f, 0.f), Night(0.88f)));
	Stops.Add(FSlateGradientStop(FVector2D(Size.X * 0.28f, 0.f), Night(0.68f)));
	Stops.Add(FSlateGradientStop(FVector2D(Size.X * 0.62f, 0.f), Night(bPause ? 0.45f : 0.f)));
	Stops.Add(FSlateGradientStop(FVector2D(Size.X, 0.f), Night(bPause ? 0.45f : 0.f)));
	FSlateDrawElement::MakeGradient(OutDrawElements, LayerId, Geometry.ToPaintGeometry(), Stops, Orient_Vertical);

	// Wenige bunte Funken steigen langsam auf
	const float Time = static_cast<float>(FSlateApplication::Get().GetCurrentTime());
	const FLinearColor Colors[] = { TiGold, FLinearColor(0.42f, 1.f, 0.92f), FLinearColor(1.f, 0.55f, 0.85f), FLinearColor(0.7f, 0.6f, 1.f) };
	for (int32 i = 0; i < 34; ++i)
	{
		const float Seed = static_cast<float>(i) * 12.9898f;
		const float Fx = FMath::Frac(FMath::Sin(Seed) * 43758.5453f);
		const float Fy = FMath::Frac(FMath::Sin(Seed * 1.7f) * 24634.6345f);
		const float Y = FMath::Frac(Fy - Time * (0.008f + 0.014f * Fx));
		const float Dot = 2.f + 3.f * FMath::Frac(Fy * 5.1f);
		FLinearColor Color = Colors[i % UE_ARRAY_COUNT(Colors)];
		Color.A = 0.7f * FMath::Square(0.5f + 0.5f * FMath::Sin(Time * (0.8f + Fy) + Seed)) * FMath::Sin(Y * PI);
		FSlateDrawElement::MakeBox(OutDrawElements, LayerId + 1,
			Geometry.ToPaintGeometry(FVector2D(Dot, Dot), FSlateLayoutTransform(FVector2D(Fx * Size.X + FMath::Sin(Time * 0.4f + Seed) * 14.f, Y * Size.Y))),
			TiDot(), ESlateDrawEffect::None, Color);
	}
	return SCompoundWidget::OnPaint(Args, Geometry, CullingRect, OutDrawElements, LayerId + 2, Style, bParentEnabled);
}

#undef LOCTEXT_NAMESPACE

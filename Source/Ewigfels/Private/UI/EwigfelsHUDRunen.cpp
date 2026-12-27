// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Runen-Anzeige des HUD: gemeißelte Runensteine für jedes Siegel, Lebensrunen, Atem, Finisher und das Zauberbuch mit dem
// großen Runenkreis. Bilder: Scripts/Tools/hud_runen.py, Scripts/Blender/hud_steine.py, Scripts/Python/build_hud.py.

#include "UI/EwigfelsHUD.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsComboComponent.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "UI/EwigfelsSpellbookComponent.h"
#include "World/EwigfelsSound.h"
#include "CanvasItem.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#define LOCTEXT_NAMESPACE "EwigfelsHUD"

namespace
{
	const FLinearColor RuneGold(1.f, 0.72f, 0.36f);
	const FLinearColor RuneSoft(0.88f, 0.88f, 0.92f);
	const FLinearColor RuneLife(0.16f, 0.85f, 0.4f);
	const FLinearColor RuneAmber(1.f, 0.42f, 0.08f);
	const FLinearColor RuneRed(1.f, 0.06f, 0.05f);
	const FLinearColor RuneAtem(0.1f, 0.5f, 1.f);
	constexpr int32 AtlasColumns = 8, AtlasRows = 16;
	constexpr int32 LifeRunes = 10;
	/** Einsetzen im Zauberbuch: Flug bis zum Einrasten, danach Lichtlauf von Fassung zu Fassung (Sekunden). */
	constexpr float FlightTime = 0.46f, WaveStep = 0.09f, WaveFade = 0.45f;

	UFont* RuneSmall()  { return GEngine->GetSmallFont(); }
	UFont* RuneMedium() { return GEngine->GetMediumFont(); }
	UFont* RuneLarge()  { return GEngine->GetLargeFont(); }

	FLinearColor Fade(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, A); }
	FLinearColor Dim(const FLinearColor& C, float K) { return FLinearColor(C.R * K, C.G * K, C.B * K, 1.f); }
	/** Farbe für additives Licht: quadriert, sonst wird sie auf dem Stein milchig. */
	FLinearColor Lit(const FLinearColor& C, float K) { return FLinearColor(C.R * C.R * K, C.G * C.G * K, C.B * C.B * K, 1.f); }

	bool HasCategory(const FEwigfelsSpellDef& Spell)
	{
		return Spell.Category != EEwigfelsSpellCategory::None && Spell.Category != EEwigfelsSpellCategory::Any;
	}

	FLinearColor StoneColor(const FEwigfelsSpellDef& Spell)
	{
		if (HasCategory(Spell))
		{
			return EwigfelsSpells::CategoryColor(Spell.Category);
		}
		// Ohne Art: Schild blau, alte mächtige Zeichen grün, alles andere türkis
		return Spell.Delivery.Type == EEwigfelsSpellDelivery::Shield ? RuneAtem
			: Spell.Category == EEwigfelsSpellCategory::Any ? FLinearColor(0.1f, 0.8f, 0.2f) : FLinearColor(0.06f, 0.6f, 0.62f);
	}

	/** Platz 1 oben, 2 rechts, 3 unten, 4 links (wie Y/B/A/X), 5 und 6 oben außen (RT/LT): sechs Rauten als Flügel. */
	const FVector2D WingDirs[] = { FVector2D(0.f, -1.f), FVector2D(1.f, 0.f), FVector2D(0.f, 1.f), FVector2D(-1.f, 0.f), FVector2D(2.f, -1.f), FVector2D(-2.f, -1.f) };
	/** Dieselbe Reihenfolge auf dem Runenkreis, im Uhrzeigersinn: 1, 5, 2, 3, 4, 6. */
	const float CircleTurn[] = { 0.f, 2.f / 6.f, 3.f / 6.f, 4.f / 6.f, 1.f / 6.f, 5.f / 6.f };
	static_assert(static_cast<int32>(UE_ARRAY_COUNT(WingDirs)) == UEwigfelsSpellCasterComponent::SlotsPerSet, "ein Stein pro Platz");
	static_assert(static_cast<int32>(UE_ARRAY_COUNT(CircleTurn)) == UEwigfelsSpellCasterComponent::SlotsPerSet, "eine Fassung pro Platz");
}

void AEwigfelsHUD::LoadRunes()
{
	auto Load = [](const TCHAR* Name) { return LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/UI/HUD/%s.%s"), Name, Name)); };
	StoneAtlas = Load(TEXT("T_HUD_Steine"));
	RuneAtlas = Load(TEXT("T_HUD_Rune"));
	HaloAtlas = Load(TEXT("T_HUD_Schein"));
	CircleStone = Load(TEXT("T_HUD_Kreis"));
	CircleLight = Load(TEXT("T_HUD_KreisLicht"));
	HitTear = Load(TEXT("T_HUD_Riss"));

	FString Raw;
	TSharedPtr<FJsonObject> Json;
	const TArray<TSharedPtr<FJsonValue>>* Names = nullptr;
	if (FFileHelper::LoadFileToString(Raw, *(FPaths::ProjectContentDir() / TEXT("Data/Art/HudRunen.json")))
		&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Json) && Json->TryGetArrayField(TEXT("zellen"), Names))
	{
		for (int32 i = 0; i < Names->Num(); ++i)
		{
			RuneCells.Add(FName(*(*Names)[i]->AsString()), i);
		}
	}
	UE_CLOG(!StoneAtlas || RuneCells.IsEmpty(), LogTemp, Warning, TEXT("[HUD] Runensteine fehlen: Scripts/Python/build_hud.py ausführen"));
}

void AEwigfelsHUD::DrawHitTear(const AEwigfelsCharacter* Player)
{
	const float Age = GetWorld()->GetTimeSeconds() - Player->GetHurtTime();
	const float Alpha = FMath::Min(Age / 0.05f, 1.f) * FMath::Clamp((1.5f - Age) / 0.9f, 0.f, 1.f);
	if (Alpha <= 0.f || !HitTear || !HitTear->GetResource() || !PlayerOwner)
	{
		return;
	}
	// Richtung zum Angreifer auf dem Bild: vor mir = oben, rechts = rechts
	const float Turn = FMath::DegreesToRadians(Player->GetHurtFrom().Rotation().Yaw - PlayerOwner->GetControlRotation().Yaw);
	const FVector2D Dir(FMath::Sin(Turn), -FMath::Cos(Turn));
	const FVector2D Half(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	const float Reach = FMath::Min(Half.X / FMath::Max(FMath::Abs(Dir.X), 0.001f), Half.Y / FMath::Max(FMath::Abs(Dir.Y), 0.001f));
	const FVector2D Size(S(860.f), S(400.f));
	const FVector2D Mid = Half + Dir * (Reach - Size.Y * 0.42f);
	FCanvasTileItem Item(Mid - Size * 0.5f, HitTear->GetResource(), Size, FLinearColor(1.f, 1.f, 1.f, 0.9f * Alpha));
	Item.BlendMode = SE_BLEND_Translucent;
	Item.Rotation = FRotator(0.f, FMath::RadiansToDegrees(Turn), 0.f);
	Item.PivotPoint = FVector2D(0.5f, 0.5f);
	Canvas->DrawItem(Item);
}

int32 AEwigfelsHUD::RuneCell(FName Id) const
{
	const int32* Found = RuneCells.Find(Id);
	return Found ? *Found : RuneCells.FindRef(TEXT("unbekannt"));
}

void AEwigfelsHUD::Cell(UTexture2D* Atlas, int32 Index, const FVector2D& C, float R, const FLinearColor& Color, bool bAdditive, float From)
{
	if (!Atlas || !Atlas->GetResource() || From >= 1.f)
	{
		return;
	}
	const FVector2D Step(1.f / AtlasColumns, 1.f / AtlasRows);
	const FVector2D UV((Index % AtlasColumns) * Step.X, (Index / AtlasColumns) * Step.Y);
	FCanvasTileItem Item(FVector2D(C.X - R, C.Y - R + 2.f * R * From), Atlas->GetResource(), FVector2D(2.f * R, 2.f * R * (1.f - From)),
		UV + FVector2D(0.f, Step.Y * From), UV + Step, Color);
	Item.BlendMode = bAdditive ? SE_BLEND_Additive : SE_BLEND_Translucent;
	Item.Rotation = FRotator(0.f, StoneTurn, 0.f);
	Item.PivotPoint = FVector2D(0.5f, 0.5f);
	Canvas->DrawItem(Item);
}

void AEwigfelsHUD::LitStone(int32 Index, const FVector2D& C, float R, const FLinearColor& Color, float Fill, float Light, float Alpha, bool bBody)
{
	Cell(StoneAtlas, Index, C, R, FLinearColor(0.62f, 0.62f, 0.62f, Alpha), false);
	if (Fill <= 0.f || Light <= 0.f)
	{
		return;
	}
	const float From = Fill >= 1.f ? 0.f : FMath::Lerp(0.9f, 0.1f, Fill);
	const float K = Light * Alpha;
	if (bBody)
	{
		Cell(HaloAtlas, RuneCell(TEXT("fuellung")), C, R, Lit(Color, 0.42f * K), true, From);
	}
	Cell(HaloAtlas, Index, C, R, Lit(Color, 0.9f * K), true, From);
	Cell(RuneAtlas, Index, C, R, Fade(FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.82f), FMath::Min(1.f, K)), false, From);
	if (Fill < 1.f && Fill > 0.03f && bBody)
	{
		// Lichtkante des Füllstands, genau so breit wie die Raute an dieser Stelle
		const float Y = C.Y - R + 2.f * R * From;
		const float Half = FMath::Max(0.f, R * 0.84f - FMath::Abs(Y - C.Y));
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.9f * Alpha), C.X - Half, Y - S(1.f), 2.f * Half, S(2.f));
	}
}

void AEwigfelsHUD::SpellStone(AEwigfelsCharacter* Player, const FEwigfelsSpellDef* Spell, const FVector2D& C, float R, bool bShine, float Alpha)
{
	if (!Spell)
	{
		Cell(StoneAtlas, RuneCell(TEXT("leer")), C, R, FLinearColor(1.f, 1.f, 1.f, 0.6f * Alpha), false);
		return;
	}
	const UEwigfelsSpellCasterComponent* Caster = Player->GetCaster();
	const float T = Now();
	const float Cd = Caster->GetCooldownRemaining(Spell->Id);
	const bool bRecast = Caster->IsRecastReady(Spell->Id);
	const bool bActive = (Caster->IsCasting() && Caster->GetCastState().SpellId == Spell->Id)
		|| (Spell->Delivery.Type == EEwigfelsSpellDelivery::Shield && Caster->IsShieldUp());
	const FLinearColor Color = StoneColor(*Spell);
	const int32 Index = RuneCell(Spell->Id);

	const bool bCooling = Cd > 0.f && Spell->Cooldown > 0.f && !bRecast;
	if (bCooling)
	{
		CooldownSeen.Add(Spell->Id, T);
	}
	const float* Seen = CooldownSeen.Find(Spell->Id);
	const float Ready = Seen && !bCooling ? FMath::Clamp(1.f - (T - *Seen) / 0.5f, 0.f, 1.f) : 0.f; // Aufblitzen, sobald bereit
	const bool bNoAtem = Caster->CanCast(Spell->Id) == EEwigfelsCastFailReason::NoAtem;
	const float Light = bNoAtem ? 0.25f : bRecast ? 1.1f + 0.5f * FMath::Sin(T * 9.f) : (bActive || bShine) ? 1.35f : 0.95f;

	LitStone(Index, C, R, Color, bCooling ? 1.f - FMath::Clamp(Cd / Spell->Cooldown, 0.f, 1.f) : 1.f, bCooling ? 0.6f : Light, Alpha);
	if (bShine || bActive || bRecast || Ready > 0.f)
	{
		Cell(HaloAtlas, Index, C, R * (1.f + 0.25f * Ready), Lit(Color, Alpha * FMath::Max(0.6f, 1.6f * Ready)), true);
	}
}

void AEwigfelsHUD::Hof(const FVector2D& C, float R, const FLinearColor& Color, float Strength)
{
	Cell(HaloAtlas, RuneCell(TEXT("hof")), C, R * 2.f, Dim(Color, Strength), true);
}

void AEwigfelsHUD::KeyCap(const FString& Label, const FVector2D& C, float H, const FLinearColor& Color, bool bRound)
{
	const float W = FMath::Max(H, TextW(Label, RuneSmall(), 0.8f) + H * 0.6f);
	const float Rad = bRound ? H * 0.5f : S(4.f);
	RoundRect(C.X - W * 0.5f, C.Y - H * 0.5f, W, H, Rad, Fade(Color, 0.85f * Color.A));
	RoundRect(C.X - W * 0.5f + S(1.3f), C.Y - H * 0.5f + S(1.3f), W - S(2.6f), H - S(2.6f), Rad - S(1.f), FLinearColor(0.012f, 0.013f, 0.02f, 0.97f));
	TextC(Label, C.X, C.Y, FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.4f), RuneSmall(), 0.8f);
}

void AEwigfelsHUD::Bar(float X, float Y, float W, float H, float Frac, const FLinearColor& Color)
{
	RoundRect(X - S(2.f), Y - S(2.f), W + S(4.f), H + S(4.f), H * 0.5f + S(2.f), Fade(RuneGold, 0.55f));
	RoundRect(X - S(1.f), Y - S(1.f), W + S(2.f), H + S(2.f), H * 0.5f + S(1.f), FLinearColor(0.01f, 0.011f, 0.017f, 0.96f));
	if (Frac <= 0.f)
	{
		return;
	}
	const float Lit = FMath::Max(H, W * FMath::Min(Frac, 1.f));
	RoundRect(X, Y, Lit, H, H * 0.5f, Dim(Color, 0.75f));
	RoundRect(X + H * 0.3f, Y + H * 0.15f, FMath::Max(0.f, Lit - H * 0.6f), H * 0.35f, H * 0.17f, Fade(FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.5f), 0.6f));
	if (Frac < 1.f)
	{
		Glow(FVector2D(X + Lit - H * 0.5f, Y + H * 0.5f), 0.f, H * 1.6f, Color, 0.7f);
	}
}

// --- Kampf-Anzeige -------------------------------------------------------

FVector2D AEwigfelsHUD::WingCenter() const
{
	return FVector2D(Canvas->ClipX - S(204.f), Canvas->ClipY - S(152.f));
}

void AEwigfelsHUD::DrawVitals(AEwigfelsCharacter* Player)
{
	const UEwigfelsCombatComponent* Combat = Player->GetCombat();
	const UEwigfelsSpellCasterComponent* Caster = Player->GetCaster();
	const float T = Now();
	const float Health = Combat->GetMaxHealth() > 0.f ? FMath::Clamp(Combat->GetHealth() / Combat->GetMaxHealth(), 0.f, 1.f) : 0.f;
	GhostHealth = FMath::FInterpTo(FMath::Max(GhostHealth, Health), Health, GetWorld()->GetDeltaSeconds(), 1.8f);
	const float Atem = Caster->GetMaxAtem() > 0.f ? FMath::Clamp(Caster->GetAtem() / Caster->GetMaxAtem(), 0.f, 1.f) : 0.f;

	// Leben: Kette aus zehn Runen, die von rechts nach links erlischt
	const FVector2D Wing = WingCenter();
	const float Step = S(34.f), R = S(29.f);
	const float Right = Wing.X - S(186.f), Left = Right - LifeRunes * Step;
	const float Y = Wing.Y + S(52.f);
	const bool bLow = Health < 0.3f && Health > 0.f;
	const FLinearColor Color = bLow ? RuneRed : Health < 0.55f ? RuneAmber : RuneLife;
	const float Pulse = bLow ? 1.1f + 0.45f * FMath::Sin(T * 7.f) : 1.f;
	for (int32 i = 0; i < LifeRunes; ++i)
	{
		const FVector2D P(Left + (i + 0.5f) * Step, Y);
		const int32 Index = RuneCell(FName(*FString::Printf(TEXT("leben%d"), i)));
		const float Fill = FMath::Clamp(Health * LifeRunes - i, 0.f, 1.f);
		LitStone(Index, P, R, Color, Fill, Pulse, 1.f, false);
		if (const float Lost = FMath::Clamp(GhostHealth * LifeRunes - i, 0.f, 1.f) - Fill; Lost > 0.02f)
		{
			Cell(HaloAtlas, Index, P, R, Dim(FLinearColor::White, Lost), true);
		}
	}
	const FString Number = FString::Printf(TEXT("%.0f"), Combat->GetHealth());
	Text(Number, Left - S(12.f) - TextW(Number, RuneLarge(), 1.f), Y - S(15.f), bLow ? FLinearColor(1.f, 0.5f, 0.45f) : RuneSoft, RuneLarge(), 1.f);

	// Atem: schmales Lichtband unter den Runen
	Bar(Left + S(3.f), Y + S(38.f), LifeRunes * Step - S(6.f), S(7.f), Atem, RuneAtem);

	DrawStatuses(Player, Left, Y - S(82.f));

	if (const UEwigfelsInventorySubsystem* Bag = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr)
	{
		const float Age = static_cast<float>(FPlatformTime::Seconds() - Bag->GetRecentGainTime());
		if (Age < 3.f)
		{
			TextC(FText::Format(LOCTEXT("Gain", "+{0} Kronen"), Bag->GetRecentGain()).ToString(), (Left + Right) * 0.5f, Y - S(104.f) - S(6.f) * FMath::Min(Age, 1.f),
				Fade(RuneGold, FMath::Clamp(3.f - Age, 0.f, 1.f)), RuneMedium(), 1.f);
		}
	}
}

void AEwigfelsHUD::DrawFinisherMeter(AEwigfelsCharacter* Player)
{
	const UEwigfelsComboComponent* Combo = Player->GetCombo();
	if (!Combo)
	{
		return;
	}
	// Drei kleine Steine über den Lebensrunen, rechtsbündig
	const int32 N = UEwigfelsComboComponent::SegmentCount;
	const FVector2D Wing = WingCenter();
	const float Y = Wing.Y + S(2.f), Right = Wing.X - S(186.f);
	const int32 Index = RuneCell(TEXT("grundrune"));
	const bool bReady = Combo->GetFullSegments() >= N;
	for (int32 i = 0; i < N; ++i)
	{
		const float Fill = FMath::Clamp(Combo->GetFinisherEnergy() / UEwigfelsComboComponent::SegmentSize - i, 0.f, 1.f);
		LitStone(Index, FVector2D(Right - S(17.f) - (N - 1 - i) * S(33.f), Y), S(17.f), RuneGold, Fill, Fill < 1.f ? 0.6f : bReady ? 1.2f + 0.3f * FMath::Sin(Now() * 5.f + i) : 1.f, 1.f);
	}
	if (bReady)
	{
		const FString Label = LOCTEXT("FinisherReady", "Finisher bereit").ToString();
		const float GH = S(24.f), GW = GlyphWidth(EAction::Finisher, Player->IsUsingGamepad(), GH);
		const float X = Right - S(17.f) - N * S(33.f) - S(6.f) - TextW(Label, RuneSmall(), 1.f);
		Text(Label, X, Y - S(9.f), RuneGold, RuneSmall(), 1.f);
		Glyph(EAction::Finisher, Player->IsUsingGamepad(), X - GW - S(8.f), Y, GH);
	}
}

void AEwigfelsHUD::DrawSpellCluster(AEwigfelsCharacter* Player)
{
	const UEwigfelsSpellCasterComponent* Caster = Player->GetCaster();
	const bool bPad = Player->IsUsingGamepad();
	const float Layer = FMath::SmoothStep(0.f, 1.f, LayerBlend);
	const FVector2D C = WingCenter();
	const float D = S(58.f), R = S(57.f) + S(2.5f) * Layer;
	const TCHAR* PadLabels[] = { TEXT("Y"), TEXT("B"), TEXT("A"), TEXT("X"), TEXT("RT"), TEXT("LT") };
	const FLinearColor PadColors[] = { FLinearColor(1.f, 0.85f, 0.3f), FLinearColor(1.f, 0.35f, 0.35f), FLinearColor(0.35f, 0.9f, 0.4f),
		FLinearColor(0.35f, 0.6f, 1.f), RuneSoft, RuneSoft };
	const float SwitchFlash = FMath::Clamp(1.f - (Now() - Player->GetLastSetSwitchTime()) / 0.6f, 0.f, 1.f);

	// Schatten dahinter: hebt die Steine von hellem Pflaster ab
	Ring(C, 0.f, S(190.f), 0.f, 1.f, FLinearColor(0.f, 0.f, 0.f, 0.42f), FLinearColor(0.f, 0.f, 0.f, 0.f));

	for (int32 Slot = 1; Slot <= UEwigfelsSpellCasterComponent::SlotsPerSet; ++Slot)
	{
		const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(Caster->GetSlotSpell(Slot));
		SpellStone(Player, Spell, C + WingDirs[Slot - 1] * D, R, Spell && (Layer > 0.5f || SwitchFlash > 0.f));
	}
	for (int32 Slot = 1; Slot <= UEwigfelsSpellCasterComponent::SlotsPerSet; ++Slot)
	{
		const FVector2D K = C + WingDirs[Slot - 1] * D + FVector2D(0.f, -R * 0.84f);
		if (bPad)
		{
			KeyCap(PadLabels[Slot - 1], K, S(19.f), Fade(PadColors[Slot - 1], 0.6f + 0.4f * Layer), Slot <= 4);
		}
		else
		{
			KeyCap(FString::FromInt(Slot), K, S(18.f), RuneSoft, false);
		}
	}

	// Schild und Basis-Siegel: kleinere Steine unten links und rechts am Flügel
	const float SR = S(37.f);
	const FVector2D ShieldC = C + FVector2D(-1.72f, 1.14f) * D, BasicC = C + FVector2D(1.72f, 1.14f) * D;
	SpellStone(Player, Caster->Knows(Caster->ShieldSpell) ? Caster->FindSpellDef(Caster->ShieldSpell) : nullptr, ShieldC, SR, false);
	SpellStone(Player, Caster->Knows(Caster->BasicSpell) ? Caster->FindSpellDef(Caster->BasicSpell) : nullptr, BasicC, SR, false);
	const float GH = S(20.f);
	Glyph(EAction::Shield, bPad, ShieldC.X - GlyphWidth(EAction::Shield, bPad, GH) * 0.5f, ShieldC.Y + SR + S(4.f), GH);
	Glyph(EAction::Cast, bPad, BasicC.X - GlyphWidth(EAction::Cast, bPad, GH) * 0.5f, BasicC.Y + SR + S(4.f), GH);

	// Über dem Flügel: aktives Set, dazu wie man wechselt bzw. (Controller) die Zauber-Ebene hält
	const EAction HintAction = bPad ? EAction::SpellLayer : EAction::Sets;
	const FString Set = FText::Format(LOCTEXT("SetLabel", "Set {0}"), FText::AsNumber(Caster->GetActiveSet() + 1)).ToString();
	const float SetScale = 1.f + 0.15f * SwitchFlash, SetW = TextW(Set, RuneMedium(), SetScale);
	const float X = C.X - (SetW + S(12.f) + GlyphWidth(HintAction, bPad, GH)) * 0.5f, HY = C.Y - 2.f * D - S(24.f);
	TextC(Set, X + SetW * 0.5f, HY, FLinearColor::LerpUsingHSV(RuneGold, FLinearColor::White, SwitchFlash), RuneMedium(), SetScale);
	Glyph(HintAction, bPad, X + SetW + S(12.f), HY, GH);
}

// --- Zauberbuch ----------------------------------------------------------

FVector2D AEwigfelsHUD::SocketPlace(int32 Slot, const FVector2D& C, float CR) const
{
	const float A = CircleTurn[Slot - 1] * 2.f * PI;
	return FVector2D(C.X + FMath::Sin(A) * CR * 0.6f, C.Y - FMath::Cos(A) * CR * 0.6f);
}

void AEwigfelsHUD::TrackSockets(const TArray<FName>& Sockets, int32 EditSet, const FVector2D& C, float CR)
{
	if (EditSet == SocketSet && Sockets.Num() == LastSockets.Num())
	{
		for (int32 i = 0; i < Sockets.Num(); ++i)
		{
			if (Sockets[i] == LastSockets[i])
			{
				continue;
			}
			const int32 Before = LastSockets.Find(Sockets[i]); // im selben Set getauscht: kommt aus der anderen Fassung
			const FVector2D* Card = CardPlaces.Find(Sockets[i]);
			const FVector2D* Home = Sockets.Contains(LastSockets[i]) ? nullptr : CardPlaces.Find(LastSockets[i]);
			Flights.RemoveAll([i](const FStoneFlight& F) { return F.Slot == i + 1; });
			FStoneFlight& F = Flights.AddDefaulted_GetRef();
			F.Slot = i + 1;
			F.Spell = Sockets[i];
			F.Old = Home ? LastSockets[i] : NAME_None;
			F.From = Before != INDEX_NONE ? SocketPlace(Before + 1, C, CR) : Card ? *Card : C;
			F.OldTo = Home ? *Home : C;
			F.Start = Now();
			UEwigfelsSoundSubsystem::Play(GetWorld(), TEXT("UiWechsel"));
		}
	}
	else
	{
		Flights.Reset(); // Buch geöffnet oder Set gewechselt: ohne Flug zeigen
	}
	SocketSet = EditSet;
	LastSockets = Sockets;
	Flights.RemoveAll([this](const FStoneFlight& F) { return Now() - F.Start > FlightTime + 3.f * WaveStep + WaveFade; });
}

void AEwigfelsHUD::DrawFlights(AEwigfelsCharacter* Player, const FVector2D& C, float CR, float SR, float Alpha)
{
	for (FStoneFlight& F : Flights)
	{
		const float Age = Now() - F.Start;
		const FVector2D P = SocketPlace(F.Slot, C, CR);
		const FEwigfelsSpellDef* Spell = Player->GetCaster()->FindSpellDef(F.Spell);
		const FLinearColor Color = Spell ? StoneColor(*Spell) : RuneGold;

		// Der alte Stein löst sich und fliegt an seinen Platz in der Liste zurück
		if (const float Out = Age / 0.34f; !F.Old.IsNone() && Out < 1.f)
		{
			StoneTurn = -90.f * Out;
			SpellStone(Player, Player->GetCaster()->FindSpellDef(F.Old), FMath::Lerp(P, F.OldTo, FMath::Square(Out)), SR * FMath::Lerp(1.15f, 0.6f, Out), false, Alpha * (1.f - Out * Out));
			StoneTurn = 0.f;
		}
		if (Age < FlightTime)
		{
			// Bogen zur Fassung, dort groß schwebend eindrehen und hineindrücken
			auto Place = [&](float U)
			{
				const float M = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(U / 0.68f, 0.f, 1.f), 2.f);
				const FVector2D Top = (F.From + P) * 0.5f - FVector2D(0.f, S(110.f));
				return FMath::Lerp(FMath::Lerp(F.From, Top, M), FMath::Lerp(Top, P, M), M);
			};
			const float U = Age / FlightTime;
			const float Press = FMath::Clamp((U - 0.68f) / 0.32f, 0.f, 1.f);
			for (int32 i = 1; i <= 12; ++i)
			{
				const float Back = U - i * 0.028f;
				if (Back > 0.f && Press < 1.f)
				{
					Glow(Place(Back), 0.f, SR * (1.1f - i * 0.075f), Color, 0.5f * (1.f - i / 13.f) * Alpha);
				}
			}
			StoneTurn = -270.f * (1.f - FMath::InterpEaseOut(0.f, 1.f, U, 1.7f));
			SpellStone(Player, Spell, Place(U), SR * (Press > 0.f ? FMath::Lerp(1.5f, 1.f, Press * Press) : FMath::Lerp(0.9f, 1.5f, U / 0.68f)), true, Alpha);
			StoneTurn = 0.f;
			continue;
		}
		if (!F.bLanded)
		{
			F.bLanded = true;
			UEwigfelsSoundSubsystem::Play(GetWorld(), TEXT("UiOk"));
		}
		// Eingerastet: Ring und Funken, dann läuft das Licht nach beiden Seiten durch den Kreis
		const float After = Age - FlightTime;
		if (const float Burst = After / 0.4f; Burst < 1.f)
		{
			const float R = SR * (0.7f + 1.1f * FMath::InterpEaseOut(0.f, 1.f, Burst, 2.f)), K = (1.f - Burst) * Alpha;
			Ring(P, R * 0.82f, R, 0.f, 1.f, Fade(Color, 0.f), Fade(FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.5f), 0.8f * K));
			for (int32 i = 0; i < 14; ++i)
			{
				const float A = i * 2.4f + F.Slot;
				const FVector2D Dir(FMath::Cos(A), FMath::Sin(A));
				Disc(P + Dir * SR * (0.7f + (0.7f + 0.5f * FMath::Frac(i * 0.37f)) * Burst) + FVector2D(0.f, S(26.f) * Burst * Burst), S(2.8f) * (1.f - Burst), Fade(FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.6f), K));
			}
		}
		const float Way = After / WaveStep;
		for (const float Side : { 1.f, -1.f })
		{
			for (int32 i = 0; i < 6 && Way < 3.6f; ++i)
			{
				const float W = Way - i * 0.1f;
				if (W < 0.f || W > 3.f)
				{
					continue;
				}
				// auf der geraden Rinne zwischen zwei Fassungen
				const float A0 = CircleTurn[F.Slot - 1] * 2.f * PI + Side * FMath::FloorToFloat(W) * PI / 3.f, A1 = A0 + Side * PI / 3.f;
				const FVector2D Q0(FMath::Sin(A0), -FMath::Cos(A0)), Q1(FMath::Sin(A1), -FMath::Cos(A1));
				Glow(C + FMath::Lerp(Q0, Q1, FMath::Frac(W)) * CR * 0.6f, 0.f, S(26.f - 3.f * i), FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.45f), (0.95f - 0.15f * i) * Alpha);
			}
		}
	}
}

float AEwigfelsHUD::SocketWave(int32 Slot, FLinearColor& OutColor, const AEwigfelsCharacter* Player) const
{
	float Best = 0.f;
	for (const FStoneFlight& F : Flights)
	{
		const float Apart = FMath::Abs(CircleTurn[Slot - 1] - CircleTurn[F.Slot - 1]);
		const float Age = Now() - F.Start - FlightTime - FMath::Min(Apart, 1.f - Apart) * 6.f * WaveStep;
		const float K = Age < 0.f ? 0.f : FMath::Square(FMath::Max(0.f, 1.f - Age / WaveFade));
		if (K > Best)
		{
			Best = K;
			const FEwigfelsSpellDef* Spell = Player->GetCaster()->FindSpellDef(F.Spell);
			OutColor = Spell ? StoneColor(*Spell) : RuneGold;
		}
	}
	return Best;
}

void AEwigfelsHUD::DrawSpellbook(AEwigfelsCharacter* Player)
{
	UEwigfelsSpellbookComponent* Book = Player->GetSpellbook();
	const UEwigfelsSpellCasterComponent* Caster = Player->GetCaster();
	if (!Book || !Caster)
	{
		return;
	}
	const bool bPad = Player->IsUsingGamepad();
	const bool bOpen = Book->IsOpen();
	const float B = FMath::SmoothStep(0.f, 1.f, BookBlend);
	const float T = Now();
	const int32 EditSet = Book->GetEditSet();
	const int32 Slots = UEwigfelsSpellCasterComponent::SlotsPerSet;
	const TArray<FName> Cards = Book->GetCards();
	const bool bCardRow = bOpen && Book->GetFocusRow() == 1;
	const FName SlotSpell = Caster->GetSetSpell(EditSet, Book->GetFocusedSlot());
	const FEwigfelsSpellDef* Shown = Caster->FindSpellDef(bCardRow && Cards.IsValidIndex(Book->GetFocusedCard()) ? Cards[Book->GetFocusedCard()] : SlotSpell);
	const FLinearColor Mood = Shown ? StoneColor(*Shown) : RuneGold;

	// Das Spiel tritt zurück
	DrawRect(FLinearColor(0.004f, 0.005f, 0.010f, 0.93f * B), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	const float CR = FMath::Min(S(330.f), Canvas->ClipX * 0.2f);
	const FVector2D C(Canvas->ClipX * 0.72f, Canvas->ClipY * 0.44f);

	// Runenkreis
	auto Circle = [&](UTexture2D* Tex, const FLinearColor& Color, bool bAdditive)
	{
		if (Tex && Tex->GetResource())
		{
			FCanvasTileItem Item(C - FVector2D(CR, CR), Tex->GetResource(), FVector2D(2.f * CR, 2.f * CR), Color);
			Item.BlendMode = bAdditive ? SE_BLEND_Additive : SE_BLEND_Translucent;
			Canvas->DrawItem(Item);
		}
	};
	TArray<FName> Sockets;
	for (int32 Slot = 1; Slot <= Slots; ++Slot)
	{
		Sockets.Add(Caster->GetSetSpell(EditSet, Slot));
	}
	TrackSockets(Sockets, bOpen ? EditSet : INDEX_NONE, C, CR);
	float Surge = 0.f; // der ganze Kreis flammt auf, wenn ein Stein einrastet
	for (const FStoneFlight& F : Flights)
	{
		const float After = T - F.Start - FlightTime;
		Surge = FMath::Max(Surge, After < 0.f ? 0.f : FMath::Exp(-After * 5.f));
	}
	Circle(CircleStone, FLinearColor(1.f, 1.f, 1.f, B), false);
	Circle(CircleLight, Lit(Mood, (0.75f + 0.15f * FMath::Sin(T * 1.6f) + 1.8f * Surge) * B), true);

	TArray<FBox2D> SlotRects;
	const float SR = CR * 0.195f;
	for (int32 Slot = 1; Slot <= Slots; ++Slot)
	{
		const FVector2D P = SocketPlace(Slot, C, CR);
		const bool bFocus = bOpen && Book->GetFocusedSlot() == Slot;
		const bool bIncoming = Flights.ContainsByPredicate([&](const FStoneFlight& F) { return F.Slot == Slot && T - F.Start < FlightTime; });
		FLinearColor WaveColor = RuneGold;
		const float Flash = SocketWave(Slot, WaveColor, Player);
		if (Flash > 0.f)
		{
			Hof(P, SR * (1.f + 0.3f * Flash), WaveColor, 1.4f * Flash * B);
		}
		if (bFocus && !bIncoming)
		{
			Hof(P, SR, RuneGold, (bCardRow ? 0.55f + 0.25f * FMath::Sin(T * 5.f) : 0.8f) * B);
		}
		if (!bIncoming)
		{
			SpellStone(Player, Caster->FindSpellDef(Sockets[Slot - 1]), P, SR * (bFocus ? 1.1f : 1.f), bFocus || Flash > 0.f, B);
		}
		KeyCap(FString::FromInt(Slot), P + FVector2D(0.f, -SR * 0.88f), S(20.f), Fade(bFocus ? RuneGold : RuneSoft, B), false);
		SlotRects.Add(FBox2D(P - FVector2D(SR, SR), P + FVector2D(SR, SR)));
	}

	// Mitte: das gewählte Siegel groß; darunter Name, Wort, Wirkung
	const float TextY = C.Y + CR + S(26.f);
	if (Shown)
	{
		LitStone(RuneCell(Shown->Id), C, CR * 0.34f, Mood, 1.f, 1.15f, B);
		TextC(Shown->Name.ToString(), C.X, TextY, Fade(FLinearColor::White, B), RuneLarge(), 1.25f);
		const FString Kind = HasCategory(*Shown) ? EwigfelsSpells::CategoryName(Shown->Category).ToString() : LOCTEXT("BookOther", "Weitere").ToString();
		TextC((Shown->Incantation.IsEmpty() ? FString() : Shown->Incantation.ToString() + TEXT("   ·   ")) + Kind, C.X, TextY + S(30.f),
			Fade(FLinearColor::LerpUsingHSV(Mood, FLinearColor::White, 0.45f), B), RuneMedium(), 0.95f);
		float LineY = TextY + S(64.f);
		for (const FString& Line : Wrap(Shown->Description.ToString(), RuneSmall(), 1.05f, CR * 2.1f, 3))
		{
			TextC(Line, C.X, LineY, Fade(RuneSoft, 0.85f * B), RuneSmall(), 1.05f);
			LineY += S(26.f);
		}
		const FString Stats = Shown->Cooldown > 0.f ? FString::Printf(TEXT("%.0f Atem   ·   %.0f s"), Shown->Cost, Shown->Cooldown) : FString::Printf(TEXT("%.0f Atem"), Shown->Cost);
		TextC(Stats, C.X, LineY + S(6.f), Fade(FLinearColor(0.45f, 0.75f, 1.f), B), RuneSmall(), 1.05f);
	}
	else
	{
		TextC(LOCTEXT("Empty", "leer").ToString(), C.X, C.Y, Fade(RuneSoft, 0.6f * B), RuneMedium(), 1.f);
	}

	// Titel und Set-Reiter über den Siegeln
	const float X0 = Canvas->ClipX * 0.075f;
	const float GridW = Canvas->ClipX * 0.42f;
	Text(LOCTEXT("BookTitle", "Zauberbuch").ToString(), X0, S(54.f), Fade(RuneSoft, B), RuneLarge(), 1.7f);
	TArray<FBox2D> SetRects;
	const float TabW = S(96.f), TabH = S(40.f), TabY = S(118.f);
	for (int32 Set = 0; Set < UEwigfelsSpellCasterComponent::SetCount; ++Set)
	{
		const float TX = X0 + Set * TabW;
		const bool bEdit = Set == EditSet;
		TextC(FText::Format(LOCTEXT("SetLabel", "Set {0}"), FText::AsNumber(Set + 1)).ToString(), TX + TabW * 0.4f, TabY + TabH * 0.45f, Fade(bEdit ? RuneGold : RuneSoft, (bEdit ? 1.f : 0.55f) * B), RuneMedium(), 1.f);
		if (bEdit)
		{
			DrawRect(Fade(RuneGold, 0.9f * B), TX, TabY + TabH, TabW * 0.8f, S(2.f));
		}
		if (Set == Caster->GetActiveSet())
		{
			Disc(FVector2D(TX + TabW * 0.4f, TabY - S(2.f)), S(3.f), Fade(RuneGold, B)); // im Kampf aktiv
		}
		SetRects.Add(FBox2D(FVector2D(TX, TabY), FVector2D(TX + TabW, TabY + TabH)));
	}
	Glyph(EAction::Browse, bPad, X0 + UEwigfelsSpellCasterComponent::SetCount * TabW + S(8.f), TabY + TabH * 0.45f, S(24.f));

	// Alle gelernten Siegel nach Art geordnet
	TArray<FBox2D> CardRects;
	CardRects.Init(FBox2D(ForceInit), Cards.Num());
	auto GroupOf = [&](int32 i)
	{
		const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(Cards[i]);
		return Spell && HasCategory(*Spell) ? Spell->Category : EEwigfelsSpellCategory::None;
	};
	// Steine werden kleiner, bis alles über die Hinweise passt
	float GStep = S(84.f);
	int32 Columns = 1;
	for (float Need = BIG_NUMBER; Need > Canvas->ClipY - S(270.f) && GStep > S(40.f); GStep -= S(2.f))
	{
		Columns = FMath::Max(1, FMath::FloorToInt(GridW / GStep));
		Need = 0.f;
		for (int32 i = 0, InRow = 0; i < Cards.Num(); ++i, ++InRow)
		{
			const bool bNew = i == 0 || GroupOf(i) != GroupOf(i - 1);
			InRow = bNew || InRow == Columns ? 0 : InRow;
			Need += (bNew ? S(44.f) : 0.f) + (InRow == 0 ? GStep : 0.f);
		}
	}
	const float GR = GStep * 0.49f;
	float Y = S(196.f);
	int32 Column = 0;
	TOptional<EEwigfelsSpellCategory> Group;
	for (int32 i = 0; i < Cards.Num(); ++i)
	{
		const FEwigfelsSpellDef* Spell = Caster->FindSpellDef(Cards[i]);
		if (!Spell)
		{
			continue;
		}
		const EEwigfelsSpellCategory Category = GroupOf(i);
		if (!Group.IsSet() || Group.GetValue() != Category)
		{
			Y += Group.IsSet() ? GStep + S(12.f) : 0.f;
			Group = Category;
			Column = 0;
			const FLinearColor Col = Category == EEwigfelsSpellCategory::None ? RuneSoft : FLinearColor::LerpUsingHSV(EwigfelsSpells::CategoryColor(Category), FLinearColor::White, 0.35f);
			const FString Head = Category == EEwigfelsSpellCategory::None ? LOCTEXT("BookOther", "Weitere").ToString() : EwigfelsSpells::CategoryName(Category).ToString();
			Text(Head, X0, Y, Fade(Col, B), RuneMedium(), 0.95f);
			const float LX = X0 + TextW(Head, RuneMedium(), 0.95f) + S(14.f);
			DrawRect(Fade(Col, 0.25f * B), LX, Y + S(12.f), X0 + GridW - LX, S(1.f));
			Y += S(32.f);
		}
		else if (Column == Columns)
		{
			Column = 0;
			Y += GStep;
		}
		const FVector2D P(X0 + (Column + 0.5f) * GStep, Y + GStep * 0.5f);
		++Column;
		const bool bFocus = bCardRow && Book->GetFocusedCard() == i;
		if (bFocus)
		{
			Hof(P, GR, RuneGold, 0.8f * B);
		}
		int32 UsedSlot = 0;
		for (int32 Slot = 1; Slot <= Slots; ++Slot)
		{
			UsedSlot = Caster->GetSetSpell(EditSet, Slot) == Spell->Id ? Slot : UsedSlot;
		}
		SpellStone(Player, Spell, P, GR * (bFocus ? 1.12f : 1.f), bFocus, B);
		if (UsedSlot > 0)
		{
			KeyCap(FString::FromInt(UsedSlot), P + FVector2D(0.f, -GR * 0.86f), S(18.f), Fade(RuneGold, B), false);
		}
		CardPlaces.Add(Spell->Id, P);
		CardRects[i] = FBox2D(P - FVector2D(GR, GR), P + FVector2D(GR, GR));
	}
	if (Cards.IsEmpty())
	{
		Text(LOCTEXT("NoCards", "Noch keine Siegel gelernt – geh in den Unterricht!").ToString(), X0, Y, Fade(RuneSoft, B), RuneMedium(), 1.f);
	}
	DrawFlights(Player, C, CR, SR, B);
	if (bOpen)
	{
		Book->SetHitRects(SetRects, SlotRects, CardRects);
	}

	// Hinweise unten links
	struct FHint { EAction Action; FText Label; };
	TArray<FHint> Hints;
	if (bCardRow)
	{
		Hints = { { EAction::Confirm, LOCTEXT("BPut", "auf Platz legen") }, { EAction::QuickSlots, LOCTEXT("BDirect", "direkt auf Platz") }, { EAction::Back, LOCTEXT("BBack", "zurück") } };
	}
	else
	{
		Hints = { { EAction::Confirm, LOCTEXT("BPick", "Platz wählen") }, { EAction::Browse, LOCTEXT("BSet", "Set wählen") }, { EAction::Back, LOCTEXT("BClose", "schließen") } };
	}
	float HX = X0;
	const float HY = Canvas->ClipY - S(44.f), GH = S(26.f);
	for (const FHint& Hint : Hints)
	{
		if (Hint.Action == EAction::QuickSlots && bPad)
		{
			continue;
		}
		const FString Label = Hint.Label.ToString();
		HX += Glyph(Hint.Action, bPad, HX, HY, GH) + S(9.f);
		Text(Label, HX, HY - S(9.f), Fade(RuneSoft, 0.8f * B), RuneSmall(), 1.f);
		HX += TextW(Label, RuneSmall(), 1.f) + S(30.f);
	}
}

#undef LOCTEXT_NAMESPACE

// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "EwigfelsHUD.generated.h"

struct FEwigfelsHitEvent;
struct FEwigfelsSpellDef;
class AEwigfelsCharacter;
class AEwigfelsMissionDirector;
class UEwigfelsQuestSubsystem;
class UFont;
class UTexture2D;

/**
 * Kampf-Anzeige, direkt auf den Canvas gezeichnet (keine UMG-Assets nötig). Einfach, bunt, rund, magisch:
 *   - unten rechts: sechs Runensteine des aktiven Sets als Flügel, jedes Siegel mit eigener gemeißelter Rune. Abklingzeit:
 *     die Rune ist dunkel und füllt sich von unten mit Licht. Daneben kleiner Schild und Basis-Siegel.
 *   - links davon: Leben als Kette aus zehn Runen, Atem als Lichtband, drei Finisher-Steine (EwigfelsHUDRunen.cpp)
 *   - über dem Spieler: Warnsymbol bei Angriffen (orange blockbar, rot ausweichen)
 *   - Zauberbuch (B / Menü): links alle gelernten Siegel nach Art, rechts der große Runenkreis mit sechs Fassungen
 * Tasten-Symbole wechseln automatisch zwischen Controller und Maus/Tastatur (zuletzt benutztes Gerät).
 * Das endgültige UI (CommonUI, GDD §9) kann diese Klasse später ersetzen; Aufbau und Farben bleiben die Vorlage.
 */
UCLASS()
class EWIGFELS_API AEwigfelsHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void DrawHUD() override;

	/** Aktionen, für die ein Tasten-Symbol gezeichnet wird. */
	enum class EAction : uint8
	{
		Move, Sprint, Jump, Dodge, Cast, Shield, SpellLayer, Sets, QuickSlots, LockOn, Switch, Interact, Help, Finisher,
		Book, Confirm, Back, Browse, Cards, Journal, Map
	};

private:
	struct FFloatingNumber
	{
		FVector Location;
		FString Text;
		FLinearColor Color;
		float Start = 0.f;
		float Scale = 1.f;
		FVector2D Drift;
	};

	void HandleHit(const FEwigfelsHitEvent& Event);

	// Bereiche
	void DrawVitals(AEwigfelsCharacter* Player);
	/** Roter Riss am Bildrand auf der Seite, von der der Treffer kam. */
	void DrawHitTear(const AEwigfelsCharacter* Player);
	void DrawStatuses(AEwigfelsCharacter* Player, float X, float Y);
	void DrawSpellCluster(AEwigfelsCharacter* Player);
	void DrawSpellbook(AEwigfelsCharacter* Player);
	/** Text in Zeilen umbrechen (höchstens MaxLines, sonst „…“). */
	TArray<FString> Wrap(const FString& Str, UFont* Font, float Scale, float MaxWidth, int32 MaxLines);
	void DrawCrosshair(AEwigfelsCharacter* Player);
	void DrawEnemies(AEwigfelsCharacter* Player);
	/** Warnsymbol über dem eigenen Kopf: orange = blockbar (Schild), rot = nicht blockbar (ausweichen). */
	void DrawThreatWarning(AEwigfelsCharacter* Player);
	/** Kombo-Zähler rechts (springt bei jedem Treffer), Finisher-Steine über den Lebensrunen. */
	void DrawCombo(AEwigfelsCharacter* Player);
	void DrawFinisherMeter(AEwigfelsCharacter* Player);
	/** Kurze Zeitlupe, sobald mehrere Angriffe gleichzeitig kommen. Nur Einzelspiel. */
	void UpdateThreatSlowMotion(int32 ThreatCount);
	void DrawFloatingNumbers();
	void DrawMessage(AEwigfelsCharacter* Player);
	void DrawBark(const AEwigfelsCharacter* Player);
	void DrawInteractPrompt(AEwigfelsCharacter* Player);
	void DrawSubtitles(AEwigfelsCharacter* Player);
	void DrawHelp(AEwigfelsCharacter* Player);

	// Story (EwigfelsHUDQuest.cpp)
	void DrawStory(AEwigfelsCharacter* Player);
	/** Gespräch aus SUDS mit Antworten. false = keins aktiv. */
	bool DrawStoryDialogue(AEwigfelsCharacter* Player, float Band);
	void DrawTracker(const UEwigfelsQuestSubsystem& Quests);
	void DrawWaypoints(AEwigfelsCharacter* Player, const UEwigfelsQuestSubsystem& Quests, const AEwigfelsMissionDirector& Director);
	/** Goldener Punkt mit Entfernung; außerhalb des Bildes am Rand. */
	void DrawWaypoint(AEwigfelsCharacter* Player, const FVector& Location, const FLinearColor& Color);
	/** Kompass oben: Himmelsrichtungen, Auftragsziele, eigene Markierung. */
	void DrawCompass(AEwigfelsCharacter* Player);
	void DrawTutorialKeys(AEwigfelsCharacter* Player, uint8 Mask);
	void DrawMissionBanner(AEwigfelsMissionDirector& Director);

	// Runensteine (EwigfelsHUDRunen.cpp)
	void LoadRunes();
	/** Zelle im Atlas; unbekannte Siegel bekommen eine Ersatzrune. */
	int32 RuneCell(FName Id) const;
	/** Atlas-Zelle mittig auf C mit halber Kantenlänge R. From = Anteil, der oben fehlt (Füllstand). */
	void Cell(UTexture2D* Atlas, int32 Index, const FVector2D& C, float R, const FLinearColor& Color, bool bAdditive, float From = 0.f);
	/** Stein, dessen Rune bis Fill (0–1, von unten) mit Licht gefüllt ist. bBody: auch der Stein selbst glimmt. */
	void LitStone(int32 Index, const FVector2D& C, float R, const FLinearColor& Color, float Fill, float Light, float Alpha, bool bBody = true);
	/** Runenstein eines Siegels mit Abklingzeit, Atem-Mangel und Aufblitzen. */
	void SpellStone(AEwigfelsCharacter* Player, const FEwigfelsSpellDef* Spell, const FVector2D& C, float R, bool bShine, float Alpha = 1.f);
	/** Weicher rautenförmiger Schein hinter einem gewählten Stein der Größe R. */
	void Hof(const FVector2D& C, float R, const FLinearColor& Color, float Strength);
	/** Stein, der im Zauberbuch gerade in eine Fassung des Runenkreises fliegt. Old = verdrängter Stein, fliegt zurück. */
	struct FStoneFlight
	{
		int32 Slot = 0;
		FName Spell, Old;
		FVector2D From = FVector2D::ZeroVector, OldTo = FVector2D::ZeroVector;
		float Start = 0.f;
		bool bLanded = false;
	};
	FVector2D SocketPlace(int32 Slot, const FVector2D& C, float CR) const;
	/** Vergleicht die Belegung mit dem letzten Bild und startet für jede Änderung einen Flug. */
	void TrackSockets(const TArray<FName>& Sockets, int32 EditSet, const FVector2D& C, float CR);
	void DrawFlights(AEwigfelsCharacter* Player, const FVector2D& C, float CR, float SR, float Alpha);
	/** 0–1: wie hell der Lichtlauf nach dem Einrasten diese Fassung gerade trifft. */
	float SocketWave(int32 Slot, FLinearColor& OutColor, const AEwigfelsCharacter* Player) const;
	void KeyCap(const FString& Label, const FVector2D& C, float H, const FLinearColor& Color, bool bRound);
	void Bar(float X, float Y, float W, float H, float Frac, const FLinearColor& Color);
	/** Mitte des Zauber-Flügels unten rechts. */
	FVector2D WingCenter() const;

	// Grundformen
	/** Ring(-stück) von R0 bis R1, From/To als Anteil 0–1 im Uhrzeigersinn ab oben. R0 = 0 ergibt eine Scheibe. */
	void Ring(const FVector2D& C, float R0, float R1, float From, float To, const FLinearColor& Inner, const FLinearColor& Outer, bool bAdditive = false);
	void Disc(const FVector2D& C, float R, const FLinearColor& Color) { Ring(C, 0.f, R, 0.f, 1.f, Color, Color); }
	/** Weicher Lichthof (additiv) von R nach außen. */
	void Glow(const FVector2D& C, float R, float Width, const FLinearColor& Color, float Strength);
	/** Funkelnde Pünktchen, die um C kreisen. */
	void Sparkles(const FVector2D& C, float R, const FLinearColor& Color, int32 Count, float Seed);
	void RoundRect(float X, float Y, float W, float H, float Radius, const FLinearColor& Color);
	/** Tasten-Symbol mit linkem Rand X, mittig auf CY. Gibt die Breite zurück. */
	float Glyph(EAction Action, bool bGamepad, float X, float CY, float H);
	float GlyphWidth(EAction Action, bool bGamepad, float H);

	void Text(const FString& Str, float X, float Y, const FLinearColor& Color, UFont* Font, float Scale = 1.f, bool bCenter = false);
	/** Text mittig auf (CX, CY). */
	void TextC(const FString& Str, float CX, float CY, const FLinearColor& Color, UFont* Font, float Scale = 1.f);
	float TextW(const FString& Str, UFont* Font, float Scale = 1.f);
	FVector2D TextSize(const FString& Str, UFont* Font, float Scale) const;
	float S(float V) const { return V * UIScale; }
	float Now() const;

	UPROPERTY(Transient) TObjectPtr<UTexture2D> StoneAtlas;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> RuneAtlas;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> HaloAtlas;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> CircleStone;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> CircleLight;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> HitTear;
	TMap<FName, int32> RuneCells;
	/** Zeit, zu der ein Siegel zuletzt abkühlte (für das Aufblitzen danach). */
	TMap<FName, float> CooldownSeen;
	TArray<FStoneFlight> Flights;
	TArray<FName> LastSockets;
	int32 SocketSet = INDEX_NONE;
	/** Wo jedes Siegel in der Liste des Zauberbuchs liegt (letztes Bild). */
	TMap<FName, FVector2D> CardPlaces;
	/** Drehung der gerade gezeichneten Steine in Grad. */
	float StoneTurn = 0.f;

	TArray<FFloatingNumber> Numbers;
	FDelegateHandle HitHandle;
	float UIScale = 1.f;
	/** Fadenkreuz gleitet zum Ziel der Zielhilfe. */
	FVector2D CrosshairShift = FVector2D::ZeroVector;
	float CrosshairFight = 0.f;
	float CrosshairFocus = 0.f;
	/** Nachlaufender Ring (zeigt kurz, wie viel gerade verloren ging). */
	float GhostHealth = 1.f;
	/** Zauber-Raute leuchtet weich auf, solange RB gehalten wird (0–1). */
	float LayerBlend = 0.f;
	float BookBlend = 0.f;
	/** Titel der verfolgten Quest (nur bei Wechsel nachgeschlagen). */
	FName TrackerQuest;
	FText TrackerTitle;

public:
	/** Zeitlupe bei mehreren gleichzeitigen Angriffen (nur Einzelspiel, im Koop würde sie alle bremsen). */
	UPROPERTY(EditAnywhere, Category = "Ewigfels|HUD")
	bool bThreatSlowMotion = true;

private:
	int32 LastThreatCount = 0;
	/** Echtzeit der letzten Warn-Zeitlupe (höchstens alle 3 s). */
	float LastThreatSlowMo = -100.f;
};

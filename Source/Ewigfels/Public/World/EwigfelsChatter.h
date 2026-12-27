// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "EwigfelsChatter.generated.h"

class AEwigfelsCharacter;
class UAudioComponent;

/** Ein kurzer Satz aus Content/Data/World/Gerede.json (docs/QUEST_FORMAT.md §9). */
struct EWIGFELS_API FEwigfelsChatterLine
{
	/** Feste Kennung, zugleich Name der Tonaufnahme. */
	FName Id;
	/** tip, talk, bump, scene (Leute) oder hero_… (Spielfigur). */
	FName Kind;
	/** Personen-ID oder Rolle ("buerger", "schueler" …). Leer nur bei hero_…. */
	TArray<FName> Who;
	/** Karte, "M101" oder "M101/s0_falter". Leer = überall. */
	TArray<FName> Where;
	/** tip: nur solange dieses Ziel offen ist. hero_done: sobald es geschafft ist. */
	FName Objective;
	/** "day", "night" oder leer. */
	FName Time;
	/** scene: gehört zu diesem kleinen Gespräch zweier Leute, Reihenfolge wie in der Datei. */
	FName Scene;
	FText Text;
	/** Antwort der Spielfigur (Aufnahme: Id + "_A"). */
	FText Hero;
};

/** Wo und wann gerade gesprochen wird. */
struct EWIGFELS_API FEwigfelsChatterPlace
{
	FName Map;
	FName Mission;
	FName Stage;
	bool bNight = false;
	TFunction<bool(FName)> IsDone;
};

/** Tonaufnahmen: /Game/Audio/Stimmen/<de|en>/<Kennung>. Fehlt die Datei, bleibt es beim Untertitel. */
namespace EwigfelsVoice
{
	/** Voice "f"/"m": erst <Kennung>_<Voice>, dann <Kennung>. */
	EWIGFELS_API UAudioComponent* Play(const AActor* Speaker, FName Id, FName Voice = NAME_None);
	/** Kennung einer Dialogzeile: Sprecher + Prüfsumme des deutschen Textes (gleiche Rechnung wie Scripts/Tools/stimmen_liste.py). */
	EWIGFELS_API FName DialogueId(const FString& SpeakerId, const FText& Text);
	/** So lange braucht man zum Lesen. */
	EWIGFELS_API float ReadSeconds(const FText& Text);
}

/**
 * Kurze Sätze ohne Dialogkamera: Leute geben Tipps oder plaudern, die Spielfigur ruft etwas unterwegs und im Kampf.
 * Die Spielfigur wird nur lokal beobachtet, Zurufe sind reine Optik.
 */
UCLASS()
class EWIGFELS_API UEwigfelsChatterSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	static const TArray<FEwigfelsChatterLine>& All();
	static const FEwigfelsChatterLine* Find(FName Id);
	static bool Parse(const FString& Json, TArray<FEwigfelsChatterLine>& Out, FString& OutError);
	/** Alle passenden Sätze dieser Art. Genauere Orte schlagen "überall", wenn bNarrow gesetzt ist. */
	static TArray<const FEwigfelsChatterLine*> Match(const TArray<FEwigfelsChatterLine>& Lines, FName Kind, FName NpcId, FName Role, const FEwigfelsChatterPlace& Place, bool bNarrow);
	/** Hat diese Person überhaupt etwas zu sagen? */
	static bool HasLines(FName NpcId, FName Role);
	/** Sätze eines kleinen Gesprächs in Reihenfolge. */
	static TArray<const FEwigfelsChatterLine*> SceneLines(FName Scene);
	bool IsNight() const { return Here().bNight; }

	/** Nächster Satz einer Person: erst Tipps zur Aufgabe, dann Geplauder, nichts doppelt, bis alles dran war. Used merkt sich die Person. */
	const FEwigfelsChatterLine* Pick(FName NpcId, FName Role, TArray<FName>& Used) const;
	const FEwigfelsChatterLine* PickAny(FName Kind, FName NpcId = NAME_None, FName Role = NAME_None) const;

	/** Die eigene Spielfigur ruft etwas. Ohne bForce nur, wenn gerade niemand spricht und die Pause um ist. */
	void HeroSays(FName Kind, bool bForce = false);
	/** Ziel geschafft: passender Satz (hero_done), falls es einen gibt. */
	void ObjectiveDone(FName Objective);
	static void HeroLine(AEwigfelsCharacter& Player, FName VoiceId, const FText& Text);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	FEwigfelsChatterPlace Here() const;
	AEwigfelsCharacter* LocalPlayer() const;
	/** Zweimal je Sekunde: Kampf, Leben und Etappe der eigenen Figur. */
	void Watch();
	void WatchFight(const AEwigfelsCharacter& Player);

	FTimerHandle WatchTimer;
	FName SeenStage;
	float StageAt = 0.f;
	bool bStageSaid = true;
	int32 LastFoes = 0;
	bool bWasLow = false;
	float NextHero = 0.f;
	mutable TArray<FName> Recent;
};

// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "World/EwigfelsInteractable.h"
#include "EwigfelsStoryNPC.generated.h"

class AEwigfelsCharacter;
class UEwigfelsAppearanceComponent;
class UEwigfelsCombatComponent;
class UEwigfelsCreatureBodyComponent;
class UEwigfelsPlaceholderBody;
struct FEwigfelsMissionNpc;

/**
 * Figur einer Mission mit SUDS-Dialog (Daten: Content/Data/World/Missionen/<Quest>.json).
 * Aussehen aus dem Katalog des Charakter-Editors; fehlen die Modelle, steht der Platzhalter da.
 * Ohne offenes Gespräch sagt sie einen kurzen Satz (Gerede.json), bleibt dabei stehen und dreht sich zum Spieler.
 * Mit "loop" spaziert sie, mit "path" führt sie den Spieler und wartet, wenn er zurückbleibt. Bewegung rechnet der Server.
 */
UCLASS(NotPlaceable)
class EWIGFELS_API AEwigfelsStoryNPC : public ACharacter, public IEwigfelsInteractable
{
	GENERATED_BODY()

public:
	AEwigfelsStoryNPC();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation,
		FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override;

	virtual FText GetInteractPrompt_Implementation() const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	/** Vor dem Spawnen setzen (SpawnActorDeferred). */
	void Setup(FName InMissionId, int32 InNpcIndex) { MissionId = InMissionId; NpcIndex = InNpcIndex; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|NPC")
	FName GetNpcId() const;

	/** Hat dieses Gespräch gerade ein offenes Ziel (und ist die Vorbedingung erledigt)? */
	bool CanTalk() const;

	/** Hat die Figur kurze Sätze? */
	bool CanChat() const;

	/** Nur Server: stehen bleiben, zum Spieler drehen, kurzer Wortwechsel. */
	void Chat(APawn* Player);

	/** Nur Server: einzelner Zuruf ohne Gruß der Spielfigur, die Figur hält kurz an ("bump" = angerempelt, "shop" = am Stand). */
	void Say(FName Kind, APawn* Player);

	/** Vom Boden bis zur Kapselmitte (Spawn-Höhe). */
	static float HalfHeightOf(const FEwigfelsMissionNpc& Def);

	/** Zieht einer Figur auf dem Baukasten-Skelett Kopf, Haare und Kleidung dieser Missions-Figur an. Nur Server. */
	static void DressAs(const FEwigfelsMissionNpc& Def, const ACharacter* Figure, UEwigfelsAppearanceComponent* Appearance);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|NPC")
	TObjectPtr<UEwigfelsCombatComponent> Combat;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|NPC")
	TObjectPtr<UEwigfelsPlaceholderBody> PlaceholderBody;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|NPC")
	TObjectPtr<UEwigfelsCreatureBodyComponent> Body;

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|NPC")
	TObjectPtr<UEwigfelsAppearanceComponent> Appearance;

	UPROPERTY(Replicated)
	FName MissionId;

	/** Eintrag in den Missions-Daten (dieselbe Figur kann je Etappe woanders stehen). */
	UPROPERTY(Replicated)
	int32 NpcIndex = INDEX_NONE;

	virtual const FEwigfelsMissionNpc* GetDef() const;

	/** Spielfigur grüßt (wahlweise), Figur antwortet, Spielfigur sagt noch etwas. Zeiten rechnet jede Maschine selbst. */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_Chat(FName GreetId, FName LineId, APawn* Player);

private:
	void ShowChatLine(FName LineId, bool bHeroAnswer, TWeakObjectPtr<APawn> Player);
	void Stroll(const FEwigfelsMissionNpc& Def, const APawn* Player, float Distance);
	void BuildBody(const FEwigfelsMissionNpc& Def);
	const APawn* FindNearestPlayer(float& OutDistance) const;

	/** Angerempelt: Schritt in Richtung Push, die Spielfigur schiebt die Schulter vor. */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_Bump(AEwigfelsCharacter* Player, FVector_NetQuantizeNormal Push, bool bHard);

	int32 PathIndex = 0;
	/** Steht im Gespräch bis dahin, mit dieser Person. */
	float HoldUntil = 0.f;
	TWeakObjectPtr<APawn> HoldWith;
	TArray<FName> UsedLines;
	/** Spazieren: Pause am Punkt, seit wann es nicht weitergeht. */
	float RestUntil = 0.f;
	float StuckSince = -1.f;
	FTimerHandle ChatTimer;
	FTimerHandle AnswerTimer;
	float BumpedUntil = 0.f;
};

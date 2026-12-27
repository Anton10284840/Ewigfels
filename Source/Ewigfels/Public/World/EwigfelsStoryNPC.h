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
class UStaticMeshComponent;
struct FEwigfelsMissionNpc;
struct FEwigfelsNpcTask;

/**
 * Figur einer Mission mit SUDS-Dialog (Daten: Content/Data/World/Missionen/<Quest>.json).
 * Aussehen aus dem Katalog des Charakter-Editors; fehlen die Modelle, steht der Platzhalter da.
 * Ohne offenes Gespräch sagt sie einen kurzen Satz (Gerede.json), bleibt dabei stehen und dreht sich zum Spieler.
 * Mit "routine" hat sie einen Tagesablauf (Aufgabe für Aufgabe, Tätigkeiten aus Taetigkeiten.json, kleine Gespräche zu zweit),
 * mit "loop" spaziert sie, mit "path" führt sie den Spieler und wartet, wenn er zurückbleibt. Bewegung rechnet der Server.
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

	/** Nur Server: Tätigkeit aus Taetigkeiten.json, None = nur stehen. */
	void SetActivity(FName NewActivity);

	UFUNCTION(BlueprintPure, Category = "Ewigfels|NPC")
	FName GetNpcId() const;

	virtual const FEwigfelsMissionNpc* GetDef() const;

	/** Hat dieses Gespräch gerade ein offenes Ziel (und ist die Vorbedingung erledigt)? */
	bool CanTalk() const;

	/** Hat die Figur kurze Sätze? */
	bool CanChat() const;

	/** Nur Server: stehen bleiben, zum Spieler drehen, kurzer Wortwechsel. */
	void Chat(APawn* Player);

	/** Nur Server: einzelner Zuruf ohne Gruß der Spielfigur, die Figur hält kurz an ("bump" = angerempelt, "shop" = am Stand). */
	void Say(FName Kind, APawn* Player);

	/** Weg um Hindernisse herum (Navmesh), ohne den Startpunkt. Leer = kein Navmesh oder kein Weg: geradeaus. */
	static TArray<FVector> RouteTo(UWorld* World, const FVector& From, const FVector& To);

	/** So weit rutscht sie am Arbeitsplatz noch auf den genauen Punkt (cm). */
	static constexpr float SettleDistance = 60.f;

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

	/** So nah muss der Spieler sein, damit sie die Arbeit ruhen lässt und ihn ansieht (cm). */
	virtual float NoticeDistance() const { return CanTalk() ? 450.f : 0.f; }

	/** Spielfigur grüßt (wahlweise), Figur antwortet, Spielfigur sagt noch etwas. Zeiten rechnet jede Maschine selbst. */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_Chat(FName GreetId, FName LineId, APawn* Player);

private:
	void ShowChatLine(FName LineId, bool bHeroAnswer, TWeakObjectPtr<APawn> Player);
	/** Satz aus einem Gespräch zweier Leute: Stimme für alle, Untertitel für Spieler in Hörweite. */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_Overheard(FName LineId);

	/** Ein Schritt Richtung Target. true = da (oder kommt nicht weiter). */
	bool StepTo(const FVector& Target, float Reach, float Speed, const APawn* Player, float Distance);
	void Stroll(const FEwigfelsMissionNpc& Def, const APawn* Player, float Distance);

	// Tagesablauf (nur Server)
	void RunRoutine(const FEwigfelsMissionNpc& Def, const APawn* Player, float Distance, float DeltaSeconds);
	void NextTask(int32 Num);
	bool FitsTime(const FEwigfelsNpcTask& Task) const;
	/** Die Person Id, wenn sie in der Nähe ist und nicht gerade etwas anderes macht. */
	AEwigfelsStoryNPC* FindPartner(FName Id) const;
	void RunScene(const FEwigfelsNpcTask& Task, AEwigfelsStoryNPC& Partner, float PlayerDistance);
	void TurnTo(float Yaw, float DeltaSeconds, float Speed);

	UFUNCTION()
	void OnRep_Activity();

	/** Was sie gerade tut, None = steht oder geht. */
	UPROPERTY(ReplicatedUsing = OnRep_Activity)
	FName Activity;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Tool;

	/** Restlicher Weg zu RouteGoal. */
	TArray<FVector> Route;
	FVector RouteGoal = FVector(TNumericLimits<float>::Max());

	int32 TaskIndex = 0;
	int32 WayIndex = 0;
	bool bWorking = false;
	bool bAtHome = false;
	bool bMet = false;
	float TaskUntil = 0.f;
	int32 SceneLine = INDEX_NONE;
	float SceneNext = 0.f;
	/** Dasselbe Gespräch nicht gleich wieder. */
	float SceneAgain = 0.f;
	/** Partner spricht gerade: so lange die Geste von außen (Reden, Zuhoeren). */
	FName PoseFromScene;
	float PoseUntil = 0.f;
	TWeakObjectPtr<AActor> PoseToward;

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

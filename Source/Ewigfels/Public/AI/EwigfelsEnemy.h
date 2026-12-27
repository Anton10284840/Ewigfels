// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "EwigfelsEnemy.generated.h"

class UEwigfelsBossComponent;
class UEwigfelsCombatComponent;
class UEwigfelsSpellCasterComponent;
class UEwigfelsPlaceholderBody;
class UEwigfelsCreatureBodyComponent;

/**
 * Gegner/Kreatur. Typ kommt aus Content/Data/Creatures (CreatureId), Angriffe sind Weisen (gleiches System wie der Spieler).
 * KI: AEwigfelsEnemyController (nur auf dem Server). Repliziert: Typ, Bewegung, Leben, Status, Wirken.
 */
UCLASS()
class EWIGFELS_API AEwigfelsEnemy : public ACharacter
{
	GENERATED_BODY()

public:
	AEwigfelsEnemy(const FObjectInitializer& ObjectInitializer);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Vor dem Spawnen setzen (SpawnActorDeferred) oder im Level einstellen. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|AI")
	void SetCreatureId(FName NewId) { CreatureId = NewId; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	FName GetCreatureId() const { return CreatureId; }

	/** Farbschild abweichend vom Typ (Wellen). Vor dem Spawnen setzen. */
	void SetStartWard(EEwigfelsSpellCategory Ward) { StartWard = Ward; }

	/** Kennt den Spieler von Anfang an (Wellen): läuft aus jeder Entfernung los. */
	void SetHunting(bool bHunt) { bHunting = bHunt; }
	bool IsHunting() const { return bHunting; }

	/** Helfer aus einem Siegel (Belebung, Stummer Kreis) oder Begleiter: kämpft Seconds s für Summoner (0 = bleibt). Nur Server. */
	static AEwigfelsEnemy* SpawnHelper(AActor* Summoner, FName Creature, const FTransform& At, float Seconds,
		TSubclassOf<AEwigfelsEnemy> Class = nullptr, TFunctionRef<void(AEwigfelsEnemy*)> Prepare = [](AEwigfelsEnemy*) {});
	AActor* GetMaster() const { return Master.Get(); }

	const FEwigfelsCreatureDef* GetCreatureDef() const;

	UEwigfelsCreatureBodyComponent* GetBody() const { return Body; }

	/** Wird gerade weggeschleudert oder liegt noch (entscheidet nichts). */
	bool IsFlung() const { return bFlung; }

	/** Lokal, alle Maschinen: Leiche kräftig wegstoßen (Finisher). */
	void FlingCorpse(const FVector& Velocity);

	/** Reine Rechenfunktion (getestet): ab diesem Tempo gibt es eine Ragdoll. */
	static bool IsFlingVelocity(const FVector& Velocity);

	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	FText GetDisplayName() const;

	UEwigfelsCombatComponent* GetCombat() const { return Combat; }
	UEwigfelsSpellCasterComponent* GetCaster() const { return Caster; }
	UEwigfelsBossComponent* GetBoss() const { return Boss; }

	/** Angriffe der laufenden Kampfphase (sonst die des Typs). */
	const TArray<FName>& GetActiveSpells() const;

	/** Hat aufgegeben: neutral, kniet. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	bool IsSurrendered() const;

	/** Tot oder aufgegeben: für Wellen und Quests erledigt. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	bool IsDefeated() const;

	/** Lokal, alle Maschinen: Platzhalter-Körper geht in die Knie (echte Figuren zeigen ihre Taumel-Pose). */
	void PlaySurrenderPose();

	/** Gerade am Ausholen (Vorwarnung). Für HUD und Animation. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	bool IsTelegraphing() const;

	/** Restzeit bis zum Schlag in s (0 = kein Angriff unterwegs). Lokal. */
	float GetTelegraphRemaining() const;

	/** Gesamte Ausholzeit des laufenden Angriffs (für den Warnring). Lokal. */
	float GetTelegraphDuration() const { return TelegraphDuration; }

	/** Laufender Angriff ist nicht blockbar (rotes Warnsymbol: ausweichen). */
	bool IsThreatUnblockable() const { return bThreatUnblockable; }

	/** Wen der laufende Angriff treffen soll (Warnsymbol über dessen Kopf). nullptr = alle in der Nähe. */
	AActor* GetThreatTarget() const { return ThreatTarget; }

	/** KI setzt das Ziel vor jedem Angriff. Nur Server, wird repliziert. */
	void SetThreatTarget(AActor* NewTarget) { ThreatTarget = NewTarget; }

	/** Scheut das Licht des Ziels: geht gebremst (Server, KI). */
	void SetLightShy(bool bShy) { bLightShy = bShy; }

	/** Lauf- oder Gehtempo setzen (Server, KI). */
	void SetRunning(bool bRun);

	/** Wann zuletzt Schaden genommen (HUD blendet Lebensbalken ein). Lokal. */
	float GetLastHitTime() const { return LastHitTime; }

	/** Brust, je nach Größe des Wesens: dort sitzt das Fadenkreuz. */
	FVector GetChest() const;

	/** Kämpft gerade gegen einen Spieler: verfolgt ihn, greift Pawn an oder wurde eben getroffen (Musik, Kampfkamera). */
	bool IsFighting(const APawn* Pawn, float HitMemory = 5.f) const;

protected:
	UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_CreatureId, Category = "Ewigfels|AI")
	FName CreatureId = TEXT("Novize");

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI")
	TObjectPtr<UEwigfelsCombatComponent> Combat;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI")
	TObjectPtr<UEwigfelsSpellCasterComponent> Caster;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI")
	TObjectPtr<UEwigfelsPlaceholderBody> PlaceholderBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI")
	TObjectPtr<UEwigfelsCreatureBodyComponent> Body;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI")
	TObjectPtr<UEwigfelsBossComponent> Boss;

	virtual void NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation,
		FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override;

	UFUNCTION()
	void HandleDefenseChanged();

	UFUNCTION()
	void HandleDefenseHit(bool bBroken, bool bGuard, FVector Direction);

	UFUNCTION()
	void OnRep_CreatureId();

	UFUNCTION()
	void HandleCastStarted(FName SpellId, uint8 ChainIndex, float CastTime);

	UFUNCTION()
	void HandleSpellReleased(FName SpellId, FVector Origin, FVector Direction);

	UFUNCTION()
	void HandleHitFeedback(float Amount, FVector Location, EEwigfelsHitResult Result, AActor* InstigatorActor);

	UFUNCTION()
	void HandleDied(AActor* Killer);

	UFUNCTION()
	void HandleStaggered(float Seconds);

private:
	void ApplyCreatureDef();
	void UpdateFling();
	void UpdateGuard();

	EEwigfelsSpellCategory StartWard = EEwigfelsSpellCategory::None;
	bool bHunting = false;
	bool bLightShy = false;
	/** Nur Server: gesetzt bei Helfern. */
	TWeakObjectPtr<AActor> Master;
	bool bFlung = false;
	bool bBounced = false;
	FVector LastVelocity = FVector::ZeroVector;
	/** Nur Server. */
	float GuardBackTime = 0.f;

	float TelegraphUntil = 0.f;
	float TelegraphDuration = 0.f;
	bool bThreatUnblockable = false;

	UPROPERTY(Replicated)
	TObjectPtr<AActor> ThreatTarget;
	float LastHitTime = -100.f;
	bool bDefApplied = false;
};

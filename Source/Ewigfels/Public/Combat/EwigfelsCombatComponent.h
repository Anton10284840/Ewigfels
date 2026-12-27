// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/NetSerialization.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "EwigfelsCombatComponent.generated.h"

struct FEwigfelsStatusDef;
class UEwigfelsSpellSubsystem;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FEwigfelsHealthChanged, float, Health, float, MaxHealth);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FEwigfelsHitFeedback, float, Amount, FVector, Location, EEwigfelsHitResult, Result, AActor*, Instigator);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FEwigfelsDied, AActor*, Killer);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FEwigfelsStatusesChanged);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FEwigfelsStaggered, float, Seconds);
DECLARE_MULTICAST_DELEGATE_OneParam(FEwigfelsImpulse, const FVector&);

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FEwigfelsDefenseChanged);
/** Schild getroffen: gebrochen oder abgeprallt, Turmschild oder Farbschild, Richtung des Treffers. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FEwigfelsDefenseHit, bool, bBroken, bool, bGuard, FVector, Direction);

/** Abfangen von Schaden (z. B. Glockenschild). Darf Info.Amount ändern. Nur Server. */
DECLARE_DELEGATE_RetVal_OneParam(EEwigfelsHitResult, FEwigfelsDamageInterceptor, FEwigfelsDamageInfo& /*Info*/);

/**
 * Leben, Team, Status-Effekte, Treffer und Tod – für Spieler, Gegner und Kreaturen gleich.
 *
 * Netzwerk (Koop-fähig): Alles, was den Spielstand ändert (ApplyDamage, ApplyStatus, Heal, …), läuft nur auf dem Server
 * (HasAuthority). Leben, Tod und Status werden repliziert; Treffer-Feedback (Zahlen, Blitz) kommt per Multicast.
 */
UCLASS(ClassGroup = (Ewigfels), meta = (BlueprintSpawnableComponent))
class EWIGFELS_API UEwigfelsCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsCombatComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// --- Server-Aktionen ---

	/** Verarbeitet Schaden inkl. Block/Parade (Interceptor), Unverwundbarkeit und Tod. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	EEwigfelsHitResult ApplyDamage(FEwigfelsDamageInfo Info);

	/** Trägt einen Status auf (Dauer 0 = Standard). Hebt Gegen-Status auf, stapelt und eskaliert. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	bool ApplyStatus(FName StatusId, float Duration, AActor* Instigator);

	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	bool RemoveStatus(FName StatusId);

	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	void Heal(float Amount);

	/** Stoß in Weltkoordinaten (cm/s). Bei Figuren über LaunchCharacter. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	void ApplyImpulse(FVector Velocity);

	/** Unterbricht laufende Angriffe/Weisen für Seconds. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	void Stagger(float Seconds);

	/** Ausweichen: so lange keine Treffer. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	void SetInvulnerableFor(float Seconds);

	/** Treffer drücken das Leben nicht unter diesen Anteil (Boss-Phasen, Aufgeben). 0 = aus. Nur Server. */
	void SetHealthFloor(float Fraction) { HealthFloor = FMath::Clamp(Fraction, 0.f, 1.f); }

	/** Stirbt sofort, an Schild, Untergrenze und Unverwundbarkeit vorbei. Nur Server. */
	void Kill(AActor* Killer);

	/** Fesselkanon: Share jedes Schadens springt auf Other über (und umgekehrt). Nur Server. */
	void LinkWith(UEwigfelsCombatComponent* Other, float Share, float Seconds);

	/** Alle Status weg, auch Schweben und Festhalten. Nur Server. */
	void ClearStatuses();

	/** Farbschild setzen (None = weg). Nur Server. */
	void SetWard(EEwigfelsSpellCategory NewWard);

	/** Turmschild vorn hoch/runter. Nur Server. */
	void SetGuard(bool bUp);

	/** Trifft eine Weise der Art Category auf offene Haut, prallt sie ab oder bricht sie den Schild? Nur Server, genau einmal pro Treffer. */
	EEwigfelsDefense TestDefense(EEwigfelsSpellCategory Category, AActor* Attacker, const FVector& Location);

	/** Volle Gesundheit, Status weg, lebendig (Respawn, Arena-Neustart). Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Combat")
	void ResetCombatState();

	// --- Abfragen (überall) ---

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	EEwigfelsSpellCategory GetWard() const { return Ward; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	bool IsGuardUp() const { return bGuardUp; }

	/** Reine Rechenfunktion (getestet): bricht Category einen Schild der Art Shield? */
	static bool BreaksWard(EEwigfelsSpellCategory Category, EEwigfelsSpellCategory Shield)
	{
		return Shield != EEwigfelsSpellCategory::None && (Category == Shield || Category == EEwigfelsSpellCategory::Any);
	}

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	float GetHealth() const { return Health; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	float GetMaxHealth() const { return MaxHealth; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	bool IsDead() const { return bDead; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	bool HasStatus(FName StatusId) const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	int32 GetStatusStacks(FName StatusId) const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	TArray<FEwigfelsActiveStatus> GetActiveStatuses() const { return ActiveStatuses; }

	int32 GetActiveStatusCount() const { return ActiveStatuses.Num(); }

	/** Produkt der Bewegungs-Multiplikatoren aller Status (Gefroren = 0). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	float GetMoveSpeedMultiplier() const;

	/** Trägt einen Status mit reflects_projectiles (Spiegelklang)? Dann prallen feindliche Geschosse zurück. */
	bool ReflectsProjectiles() const;

	/** Erster aktiver Status, dessen Definition Test besteht (Tarnung, Schweben …). nullptr = keiner. */
	const FEwigfelsStatusDef* FindStatusWhere(TFunctionRef<bool(const FEwigfelsStatusDef&)> Test) const;

	/** Getarnt (Schattensiegel). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	bool IsHidden() const;

	/** Umkreis, in dem Verborgenes sichtbar wird (0 = keiner). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	float GetRevealRadius() const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	float GetActionSpeedMultiplier() const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	float GetAtemRegenMultiplier() const;

	/** Gefroren, betäubt, taumelnd oder tot. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	bool CanAct() const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	bool IsStaggered() const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	EEwigfelsTeam GetTeam() const { return Team; }

	void SetTeam(EEwigfelsTeam NewTeam) { Team = NewTeam; }
	void SetMaxHealth(float NewMax, bool bRefill);

	/** Feindlich = beide haben Kampfkomponente, verschiedene Teams, keins neutral. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Combat")
	static bool AreHostile(const AActor* A, const AActor* B);

	/** Nur Server: Figur steht am Spiegel (Charakter-Editor, Laden). Gegner lassen sie in Ruhe, Treffer zählen nicht. */
	void SetSafe(bool bInSafe) { bSafe = bInSafe; }
	bool IsSafe() const { return bSafe; }

	static UEwigfelsCombatComponent* Find(const AActor* Actor);

	/** Server-Weltzeit (gleich auf allen Maschinen), Basis aller Ablaufzeiten. */
	float GetServerTime() const;

	// --- Ereignisse ---

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsHealthChanged OnHealthChanged;

	/** Auf allen Maschinen (Multicast). Für Schadenszahlen, Treffer-Blitz, Treffer-Animation. */
	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsHitFeedback OnHitFeedback;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsDied OnDied;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsStatusesChanged OnStatusesChanged;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsStaggered OnStaggered;

	/** Nur Server: jemand stößt diese Figur. */
	FEwigfelsImpulse OnImpulse;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsDefenseChanged OnDefenseChanged;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Combat")
	FEwigfelsDefenseHit OnDefenseHit;

	/** Öffnungswinkel des Turmschilds nach vorn. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Combat")
	float GuardArc = 140.f;

	/** Glockenschild und andere Abwehr. Nur Server, ein Abfänger pro Komponente. */
	FEwigfelsDamageInterceptor DamageInterceptor;

	/** Feste Werte, nicht repliziert (kommen aus Klasse/Datei). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Combat")
	float DefaultMaxHealth = 100.f;

	/** Element → Schadensfaktor (0,5 = halber Schaden). Z. B. Fluchsänger: Glut 1,5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Combat")
	TMap<FName, float> ElementMultipliers;

	/** Ab so viel Schaden auf einmal gibt es eine Treffer-Reaktion (Taumeln). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Combat")
	float StaggerThreshold = 18.f;

	/** Wie lange ein Taumeln dauert. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Combat")
	float StaggerDuration = 0.45f;

protected:
	UFUNCTION()
	void OnRep_Health(float OldHealth);

	UFUNCTION()
	void OnRep_Dead();

	UFUNCTION()
	void OnRep_Statuses();

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_HitFeedback(float Amount, FVector_NetQuantize Location, EEwigfelsHitResult Result, AActor* Instigator);

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_Staggered(float Seconds);

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_DefenseHit(bool bBroken, bool bGuard, FVector_NetQuantizeNormal Direction);

	UFUNCTION()
	void OnRep_Defense();

private:
	void SetHealth(float NewHealth);
	void Die(AActor* Killer);
	void TickStatusesServer(float DeltaTime);
	const FEwigfelsStatusDef* StatusDef(FName Id) const;

	UPROPERTY(ReplicatedUsing = OnRep_Health)
	float Health = 100.f;

	UPROPERTY(Replicated)
	float MaxHealth = 100.f;

	UPROPERTY(Replicated, EditAnywhere, Category = "Ewigfels|Combat")
	EEwigfelsTeam Team = EEwigfelsTeam::Neutral;

	UPROPERTY(ReplicatedUsing = OnRep_Dead)
	bool bDead = false;

	/** Nur Server. */
	bool bSafe = false;

	UPROPERTY(ReplicatedUsing = OnRep_Statuses)
	TArray<FEwigfelsActiveStatus> ActiveStatuses;

	UPROPERTY(Replicated)
	float StaggerEndTime = 0.f;

	UPROPERTY(ReplicatedUsing = OnRep_Defense)
	EEwigfelsSpellCategory Ward = EEwigfelsSpellCategory::None;

	UPROPERTY(ReplicatedUsing = OnRep_Defense)
	bool bGuardUp = false;

	/** Nur Server. */
	float InvulnerableEndTime = 0.f;
	float HealthFloor = 0.f;
	TWeakObjectPtr<UEwigfelsCombatComponent> LinkedTo;
	float LinkShare = 0.f;
	float LinkUntil = 0.f;
	float DotAccumulator = 0.f;
};

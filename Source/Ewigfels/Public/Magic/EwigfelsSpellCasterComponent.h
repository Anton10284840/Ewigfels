// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/NetSerialization.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "EwigfelsSpellCasterComponent.generated.h"

class UEwigfelsSaveSubsystem;
class UEwigfelsSpellSubsystem;
class UEwigfelsCombatComponent;
class UEwigfelsSpellTargetComponent;

USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsSpellCooldown
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	FName SpellId;

	/** Server-Weltzeit, ab der die Weise wieder geht. */
	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	float ReadyTime = 0.f;
};

/** Was gerade gewirkt wird – repliziert, damit Animation und HUD auf allen Maschinen gleich sind. */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsCastState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	FName SpellId;

	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	float StartTime = 0.f;

	/** Ausholen fertig, Weise ausgelöst. */
	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	float ReleaseTime = 0.f;

	/** Bis dahin keine neue Weise (Erholung). */
	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	float BusyUntil = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ewigfels|Magic")
	uint8 ChainIndex = 0;

	/** Zählt bei jedem Wirken hoch, damit OnRep auch bei gleicher Weise feuert. */
	UPROPERTY()
	uint8 Serial = 0;
};

UENUM(BlueprintType)
enum class EEwigfelsCastFailReason : uint8
{
	None,
	UnknownSpell,
	NotInLoadout,
	Busy,
	Cooldown,
	NoAtem,
	CannotAct
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FEwigfelsCastStarted, FName, SpellId, uint8, ChainIndex, float, CastTime);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FEwigfelsSpellReleased, FName, SpellId, FVector, Origin, FVector, Direction);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(FEwigfelsBeamFired, FName, SpellId, FVector, Start, FVector, End, bool, bHitTarget, uint8, ChainIndex);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FEwigfelsImpactFx, FName, SpellId, FVector, Location, FVector, Normal, bool, bBig);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FEwigfelsCastFailed, FName, SpellId, EEwigfelsCastFailReason, Reason);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FEwigfelsShieldChanged, bool, bShieldUp);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FEwigfelsParried, AActor*, Attacker, FVector, Location);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FEwigfelsAtemChanged, float, Atem, float, MaxAtem);

/**
 * Wirkt Weisen: Atem, Abklingzeiten, Ausholen/Erholung, Ketten (Funkenstoß), Schild mit Parade (Reinklang).
 * Für Spieler UND Gegner – Gegner-Angriffe sind ebenfalls Weisen (Content/Data/Spells/Gegnerweisen.json).
 *
 * Netzwerk: Der lokale Spieler ruft RequestCast/RequestShield. Das schickt Ziel und Zielpunkt an den Server
 * (Server_Cast), der prüft Kosten/Abklingzeit, zieht Atem ab und löst die Weise aus. Geschosse sind replizierte Actors,
 * Schaden nur auf dem Server. Animation/VFX: der eigene Client spielt sofort (Vorhersage), alle anderen per Multicast.
 * KI ruft direkt CastSpell (läuft eh auf dem Server).
 */
UCLASS(ClassGroup = (Ewigfels), meta = (BlueprintSpawnableComponent))
class EWIGFELS_API UEwigfelsSpellCasterComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsSpellCasterComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// --- Lokaler Spieler ---

	/** Schnellwahl-Slot (0 = Basisangriff Funkenstoß, 1–4 = Weisen 1–4). Sendet an den Server. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Magic")
	void RequestCastSlot(int32 SlotIndex);

	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Magic")
	void RequestCast(FName SpellId);

	/** Glockenschild hoch/runter. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Magic")
	void RequestShield(bool bUp);

	/** Lock-On-Ziel des lokalen Spielers (für Zielsuche der Geschosse). */
	void SetAimTarget(AActor* Target) { AimTarget = Target; }
	AActor* GetAimTarget() const { return AimTarget.Get(); }

	/** Zielpunkt für die nächste Weise (Spieler: Kamera-Mitte, KI: Gegner). Wird mitgeschickt. */
	void SetAimPointProvider(TFunction<FVector()> Provider) { AimPointProvider = MoveTemp(Provider); }

	// --- Server ---

	/** Wirkt die Weise sofort auf dem Server (KI, Konter, Tests). */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	EEwigfelsCastFailReason CastSpell(FName SpellId, FVector AimPoint, AActor* Target);

	/** Zauber aus der Welt (Riss der Ur-Rune), auch wenn er nicht in der Belegung steht. */
	EEwigfelsCastFailReason CastFromWorld(FName SpellId);

	/** Nur Server: true = eigene Zauber und Schild sind gesperrt, nur Risse wirken (Mission: als Kind). */
	void SetWorldMagicOnly(bool bOnly);
	bool IsWorldMagicOnly() const { return bWorldMagicOnly; }

	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	void RestoreAtem(float Amount);

	/** Zieht Atem ab, wenn genug da ist (Ausweichen). Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	bool TrySpendAtem(float Amount);

	/** Bricht Ausholen ab (Treffer, Taumeln). */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	void InterruptCast();

	/** Animation Canceling: Ausholen UND Erholung sofort beenden (Ausweichen, Schild). Setzt die Grundangriff-Kette zurück. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	void CancelForDefense();

	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	void SetLoadout(const TArray<FName>& NewLoadout);

	/** Sets des lokalen Spielers aus dem Spielstand holen, sonst die Standard-Belegung. Nur Server. */
	void RestoreLoadout();

	/** Zauber-Sets: 4 Sets mit je 4 Plätzen. Basis-Weise und Schild kommen dazu (immer dabei). */
	static constexpr int32 SetCount = 4;
	static constexpr int32 SlotsPerSet = 6;

	/** Zauberbuch: Weise auf Platz 1–4 von Set 0–3 legen. Liegt sie im selben Set schon woanders, tauschen die Plätze.
	 *  Dieselbe Weise darf in mehreren Sets liegen. Lokal aufrufen, läuft auf dem Server. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Magic")
	void RequestSetSlot(int32 SetIndex, int32 SlotIndex, FName SpellId);

	/** Aktives Set wechseln (F1–F4, Mausrad, Steuerkreuz). Lokal sofort, Server bestätigt. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Magic")
	void RequestSelectSet(int32 SetIndex);

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	int32 GetActiveSet() const { return ActiveSet; }

	/** Weise auf Platz 1–4 von Set 0–3. NAME_None, wenn leer. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	FName GetSetSpell(int32 SetIndex, int32 SlotIndex) const;

	/** Reine Rechenfunktion (getestet): Belegung in feste Form bringen = Basis, Schild, dann 16 Plätze (leer = NAME_None). */
	static TArray<FName> NormalizeSetLoadout(const TArray<FName>& Raw, FName Basic, FName Shield);

	/** Alle Weisen, die die Figur kann (Zauberbuch). Basis und Schild eingeschlossen. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	TArray<FName> GetKnownSpells() const { return KnownSpells; }

	/** Hat die Spielfigur diese Weise schon gelernt? KI kennt immer alles. */
	bool Knows(FName SpellId) const;

	/** Kennt die Spielfigur schon eine Weise dieser Art (bricht deren Farbschild)? */
	bool KnowsCategory(EEwigfelsSpellCategory Category) const;

	/** Weise von Hand freischalten (Vorführung, Tests). In der Geschichte entscheidet EwigfelsSpellLessons. Nur Server. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Ewigfels|Magic")
	void LearnSpell(FName SpellId);

	/** Einschlag-Optik auf allen Maschinen (z. B. Aufprall nach Schmettern). Nur Server. */
	void BroadcastImpactFx(FName SpellId, const FVector& Location, const FVector& Normal, bool bBig);

	/** Ein Ziel wird von dieser Weise gehalten: zweiter Druck (recast) ist bis Seconds möglich. Nur Server. */
	void NotifyHeldTarget(FName SpellId, AActor* Target, float Seconds);

	/** true, wenn der nächste Druck dieser Weise die Zweitwirkung auslöst (HUD, Kosten, Abklingzeit). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	bool IsRecastReady(FName SpellId) const;

	/** Klinkenzauber: lässt den Spieler die Rune im Schloss nachzeichnen (UEwigfelsRuneLockSubsystem). Nur Server. */
	void StartLock(UEwigfelsSpellTargetComponent* Lock);

	/** Rune fertig gezeichnet. Der Server öffnet nur das Schloss, an dem er das Zeichnen gestartet hat. */
	UFUNCTION(Server, Reliable)
	void Server_LockSolved(UEwigfelsSpellTargetComponent* Lock);

	// --- Abfragen ---

	/** Prüfung ohne Wirkung (HUD: Slot ausgegraut). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	EEwigfelsCastFailReason CanCast(FName SpellId) const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	float GetAtem() const { return Atem; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	float GetMaxAtem() const { return MaxAtem; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	TArray<FName> GetLoadout() const { return Loadout; }

	/** Weise auf Platz 1–4 des aktiven Sets, 0 = Basis. NAME_None, wenn leer. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	FName GetSlotSpell(int32 SlotIndex) const;

	/** Restzeit in s bis die Weise wieder geht (0 = bereit). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	float GetCooldownRemaining(FName SpellId) const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	bool IsShieldUp() const { return bShieldUp; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	bool IsCasting() const;

	/** true = eine Weise wird gerade aufgebaut (Ausholen läuft, noch nicht ausgelöst). Gegenklang unterbricht genau dann. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	bool IsWindingUp() const;

	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	FEwigfelsCastState GetCastState() const { return CastState; }

	/** Fingerspitze (bzw. Mitte beider Hände), aus der die Weise kommt. */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	FVector GetCastOrigin(bool bTwoHanded) const;

	/** Fingerspitze der gewählten Hand (Both = Mitte beider Hände). */
	UFUNCTION(BlueprintPure, Category = "Ewigfels|Magic")
	FVector GetCastOriginForHand(EEwigfelsCastHand Hand) const;

	/**
	 * Anim Notify "Zauber los" (UEwigfelsAnimNotify_SpellRelease): löst die laufende Weise sofort aus, aus dieser Hand.
	 * Nur Server, nur für Weisen mit anim.release = "notify"; sonst ignoriert (Gesten-Montagen teilen sich viele Weisen).
	 */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Magic")
	void HandleReleaseNotify(EEwigfelsCastHand Hand);

	const FEwigfelsSpellDef* FindSpellDef(FName SpellId) const;

	/** Kettenglied für die nächste Wirkung dieser Weise (rein rechnerisch, für Tests öffentlich). */
	static uint8 NextChainIndex(const FEwigfelsSpellDef& Spell, FName LastSpell, uint8 LastIndex, float LastReleaseTime, float NowTime);

	/** Parade-Entscheid: true = innerhalb des Fensters seit dem Hochnehmen. */
	static bool IsWithinParryWindow(float ShieldUpTime, float Now, float Window) { return Now - ShieldUpTime <= Window; }

	// --- Einstellungen ---

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	float DefaultMaxAtem = 100.f;

	/** Atem pro Sekunde, nach AtemRegenDelay ohne Ausgabe. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	float AtemRegenPerSecond = 16.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	float AtemRegenDelay = 0.9f;

	/** Glockenschild-Weise (Schutz-Taste). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	FName ShieldSpell = TEXT("glockenschild");

	/** Slot 0 (linke Maustaste). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	FName BasicSpell = TEXT("funkenstoss");

	/** Schild wirkt nur gegen Treffer von vorne (voller Winkel in Grad). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	float ShieldArc = 280.f;

	/** Zeitlupe bei Reinklang – nur im Einzelspiel (im Koop würde sie alle verlangsamen). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|Magic")
	bool bParrySlowMotion = true;

	// --- Ereignisse (auf allen Maschinen) ---

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsCastStarted OnCastStarted;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsSpellReleased OnSpellReleased;

	/** Strahl-Weise ausgelöst (Start an den Fingern, End = Ziel/Wand). Für Blitz-Optik, Kamerastoß, Treff-Stopp. */
	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsBeamFired OnBeamFired;

	/** Nur lokal beim Wirker (HUD-Hinweis „Kein Atem“). */
	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsCastFailed OnCastFailed;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsShieldChanged OnShieldChanged;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsParried OnParried;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsAtemChanged OnAtemChanged;

	/** Einschlag (Aufprall nach Schmettern). Für Kamerastoß in der Nähe. */
	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|Magic")
	FEwigfelsImpactFx OnImpactFx;

protected:
	UFUNCTION(Server, Reliable)
	void Server_Cast(FName SpellId, FVector_NetQuantize AimPoint, AActor* Target);

	UFUNCTION(Server, Reliable)
	void Server_SetShield(bool bUp);

	UFUNCTION(Server, Reliable)
	void Server_SetSetSlot(uint8 SetIndex, uint8 SlotIndex, FName SpellId);

	UFUNCTION(Server, Reliable)
	void Server_SelectSet(uint8 SetIndex);

	/** Index in Loadout für Set/Platz (Loadout = Basis, Schild, Set 1 Platz 1–4, Set 2 …). */
	static int32 SetSlotToLoadoutIndex(int32 SetIndex, int32 SlotIndex) { return 2 + SetIndex * SlotsPerSet + (SlotIndex - 1); }

	UFUNCTION(Client, Reliable)
	void Client_OpenLock(UEwigfelsSpellTargetComponent* Lock);

	UFUNCTION(Client, Reliable)
	void Client_SpellsLearned(const TArray<FName>& SpellIds);

	UFUNCTION(Client, Reliable)
	void Client_CastRejected(FName SpellId, EEwigfelsCastFailReason Reason);

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_SpellReleased(FName SpellId, FVector_NetQuantize Origin, FVector_NetQuantizeNormal Direction);

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_BeamFired(FName SpellId, FVector_NetQuantize Start, FVector_NetQuantize End, FVector_NetQuantizeNormal Normal,
		bool bHitTarget, uint8 ChainIndex);

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_ImpactFx(FName SpellId, FVector_NetQuantize Location, FVector_NetQuantizeNormal Normal, bool bBig);

	/** Boden-Weise: Tick = -1 beim Wirken (Vorwarnung + Hauptefekt), danach 0..Ticks-1 bei jeder Wirkung. */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_GroundFx(FName SpellId, FVector_NetQuantize Location, int8 Tick);

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_Parried(AActor* Attacker, FVector_NetQuantize Location);

	UFUNCTION()
	void OnRep_CastState();

	/** Ladephase-Optik an der Hand (läuft auf jedem Rechner, an dem OnCastStarted feuert). */
	UFUNCTION()
	void HandleOwnCastStarted(FName SpellId, uint8 ChainIndex, float CastTime);

	UFUNCTION()
	void OnRep_ShieldUp();

	UFUNCTION()
	void OnRep_Atem();

public:
	/** Schadensfaktor des Überraschungsangriffs, gilt nur für den ersten Treffer. Nur Server. */
	float ConsumeAmbush();
protected:

private:
	/** Wer aus der Tarnung angreift, wird sichtbar und schlägt einmal härter zu. */
	void LeaveStealth(const FEwigfelsSpellDef& Spell);
	void ApplyHitStop(AActor* Target, float Seconds);
	bool TryRecast(const FEwigfelsSpellDef& Spell);
	void BounceBeam(const FEwigfelsSpellDef& Spell, AActor* FirstTarget, const TArray<AActor*>& AlreadyHit);

	EEwigfelsCastFailReason CastSpellInternal(FName SpellId, FVector AimPoint, AActor* Target, bool bSkipLoadoutCheck);
	void ReleaseSpell(FName SpellId, uint8 ChainIndex);
	void ExecuteDelivery(const FEwigfelsSpellDef& Spell, uint8 ChainIndex, const FVector& Origin, const FVector& Direction, const FVector& AimPoint);
	void SpawnSpellProjectile(const FEwigfelsSpellDef& Spell, bool bChainEnd, const FVector& Origin, const FVector& Direction);
	/** Salve (delivery.burst): Schuss ShotIndex abfeuern und den nächsten planen. */
	void FireBurstShot(FName SpellId, bool bChainEnd, int32 ShotIndex);
	/** Boden-Weise: eine Wirkung am Punkt, plant die nächste. */
	void GroundTick(FName SpellId, FVector Point, int32 TickIndex);
	/** Zielpunkt einer Boden-Weise: auf Reichweite begrenzt und auf den Boden gelegt. */
	/** Reichweite; hat die Spielerseite ein Ziel, reicht der Zauber mindestens bis dorthin. */
	float ReachOf(const FEwigfelsSpellDef& Spell) const;
	FVector ResolveGroundPoint(const FEwigfelsSpellDef& Spell, const FVector& AimPoint) const;
	/** Gelernte Weisen aus dem Stand der Quests (EwigfelsSpellLessons). Nur Server, nur Spieler. */
	void RefreshKnown();
	/** Neue Weise auf den ersten freien Platz legen, außer sie liegt schon in einem Set. */
	void PlaceLearned(FName SpellId);
	void SpendAtem(float Amount);
	void SetShieldServer(bool bUp);
	EEwigfelsHitResult InterceptDamage(FEwigfelsDamageInfo& Info);
	bool IsLocallyControlledOwner() const;
	float Now() const;
	UEwigfelsCombatComponent* GetCombat() const;
	UEwigfelsSpellSubsystem* GetSpells() const;
	/** Nur für die Figur des lokalen Spielers, sonst nullptr. */
	UEwigfelsSaveSubsystem* GetPlayerSave() const;
	FVector ComputeLocalAimPoint() const;

	UPROPERTY(Replicated)
	bool bWorldMagicOnly = false;

	UPROPERTY(ReplicatedUsing = OnRep_Atem)
	float Atem = 100.f;

	UPROPERTY(Replicated)
	float MaxAtem = 100.f;

	UPROPERTY(Replicated)
	TArray<FName> Loadout;

	/** Aktives Zauber-Set 0–3. */
	UPROPERTY(Replicated)
	uint8 ActiveSet = 0;

	UPROPERTY(Replicated)
	TArray<FName> KnownSpells;

	/** Geschichte läuft: nur Gelerntes, Sets füllen sich nach und nach. */
	bool bStoryMagic = false;
	/** Sets frisch geladen: Gelerntes ohne Einblendung übernehmen. */
	bool bFreshLoadout = true;
	float NextKnownCheck = 0.f;

	UPROPERTY(Replicated)
	TArray<FEwigfelsSpellCooldown> Cooldowns;

	UPROPERTY(ReplicatedUsing = OnRep_CastState)
	FEwigfelsCastState CastState;

	UPROPERTY(ReplicatedUsing = OnRep_ShieldUp)
	bool bShieldUp = false;

	/** Weise, deren Zweitwirkung gerade bereitsteht (Haltelied hält jemanden), und bis wann (Server-Zeit). */
	UPROPERTY(Replicated)
	FName RecastSpell;

	UPROPERTY(Replicated)
	float RecastUntil = 0.f;

	/** Server-Zeit, zu der der Schild hochging (Parierfenster). */
	UPROPERTY(Replicated)
	float ShieldUpTime = 0.f;

	// Nur Server
	FName PendingSpell;
	FVector PendingAimPoint = FVector::ZeroVector;
	TWeakObjectPtr<AActor> PendingTarget;
	FTimerHandle ReleaseTimer;
	/** Hand, aus der die laufende Weise kommt (Notify kann sie ändern). */
	EEwigfelsCastHand PendingHand = EEwigfelsCastHand::Right;
	TArray<TWeakObjectPtr<AActor>> RecastTargets;
	float LastSpendTime = -100.f;
	TWeakObjectPtr<UEwigfelsSpellTargetComponent> OpenLock;
	float AmbushMultiplier = 1.f;
	float AmbushUntil = -1.f;

	// Lokal
	TWeakObjectPtr<AActor> AimTarget;
	TFunction<FVector()> AimPointProvider;
	/** Serial der letzten lokal vorhergesagten Wirkung, damit OnRep sie nicht doppelt abspielt. */
	uint8 PredictedSerial = 0;
	/** Serial, für das OnRep_CastState zuletzt OnCastStarted gefeuert hat. */
	uint8 LastRepSerial = 0;
	bool bHasPrediction = false;
};

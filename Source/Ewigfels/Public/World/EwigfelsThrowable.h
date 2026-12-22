// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "GameFramework/Actor.h"
#include "EwigfelsThrowable.generated.h"

struct FEwigfelsSpellDef;
class UEwigfelsSpellTargetComponent;
class UStaticMeshComponent;

/** Ein Wurfgegenstand aus Content/Data/World/Wurfobjekte.json. */
struct EWIGFELS_API FEwigfelsThrowableDef
{
	FName Id;
	FSoftObjectPath Mesh;
	FSoftObjectPath SplinterMaterial;
	/** Grundform, solange das Mesh fehlt. */
	FName Shape = TEXT("cube");
	float Damage = 30.f;
	float Radius = 170.f;
	float HalfHeight = 45.f;
};

struct EWIGFELS_API FEwigfelsThrowableData
{
	TMap<FName, FEwigfelsThrowableDef> Objects;
	/** Plätze in der Testarena bzw. im Akademie-Hof (relativ zur Arena, am Boden). */
	TArray<TPair<FName, FTransform>> Arena;

	static bool Parse(const FString& JsonText, FEwigfelsThrowableData& Out, FString& OutError);
	static const FEwigfelsThrowableData& Get();
};

/**
 * Fass, Kiste …: Kraftweisen packen oder werfen sie auf Gegner.
 *   Heranziehen (Ziehklang): Gegenstand schwebt neben der Figur, der nächste Angriff wirft ihn.
 *   Wegstoßen (Windstoß, Hammerton …): fliegt sofort auf den angepeilten Gegner.
 * Zerspringt beim Aufprall, zählt als Kraft (bricht violette Schilde). Physik und Treffer nur auf dem Server.
 */
UCLASS()
class EWIGFELS_API AEwigfelsThrowable : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsThrowable();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation,
		FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override;

	/** Ground = Standplatz am Boden. Nur Server. */
	static AEwigfelsThrowable* Spawn(UWorld* World, FName Id, const FTransform& Ground);

	/** Vom Zaubern aufgerufen: greift oder wirft passende Gegenstände. true, wenn etwas bewegt wurde. Nur Server. */
	static bool HandleSpell(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Direction, AActor* LockedTarget);

	/** Leichtschein, zweiter Druck: wirft, was Caster gerade schweben lässt. false = hält nichts. Nur Server. */
	static bool ThrowHeld(AActor* Caster, const FVector& Direction, AActor* LockedTarget, FVector& OutPoint);

	/** Reine Rechenfunktion (getestet): Startgeschwindigkeit, mit der ein Wurf To trifft. */
	static FVector ThrowVelocity(const FVector& From, const FVector& To, float Speed, float Gravity);

	void Grab(AActor* NewHolder);
	void ThrowAt(AActor* InThrower, const FVector& Point);

	AActor* GetHolder() const { return Holder; }
	bool IsBroken() const { return bBroken; }

protected:
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** Leichtschein, Schrumpfschein, Rückschein. */
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|World")
	TObjectPtr<UEwigfelsSpellTargetComponent> SpellTarget;

	UPROPERTY(ReplicatedUsing = OnRep_ObjectId)
	FName ObjectId;

	UPROPERTY(ReplicatedUsing = OnRep_Holder)
	TObjectPtr<AActor> Holder;

	/** Kollision wird nicht repliziert: Gegriffenes darf auch bei Mitspielern nicht im Weg sein. */
	UFUNCTION()
	void OnRep_Holder();

	UFUNCTION()
	void OnRep_ObjectId();

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_Shatter(FVector_NetQuantize At, FVector_NetQuantize Drift);

private:
	static FVector AimPoint(AActor* Caster, const FVector& Direction, AActor* LockedTarget);
	void ApplyLook();
	void Drop();
	void Shatter(const FVector& At, AActor* DirectHit);

	TWeakObjectPtr<AActor> Thrower;
	float HoldUntil = 0.f;
	float FlyTime = 0.f;
	bool bFlying = false;
	bool bBroken = false;
};

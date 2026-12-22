// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "EwigfelsSpellTargetComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FEwigfelsSpellTargetEvent);

/** Eine Erinnerung für Seelenecho aus Content/Data/World/Erinnerungen.json. */
struct EWIGFELS_API FEwigfelsMemoryDef
{
	struct FFigure
	{
		/** Relativ zum Ort, cm. Die Lichtgestalt geht während der Erinnerung von From nach To. */
		FVector From = FVector::ZeroVector;
		FVector To = FVector::ZeroVector;
		float Height = 1.f;
	};

	TArray<FText> Lines;
	TArray<FFigure> Figures;

	/** Alle Erinnerungen, Schlüssel = id. */
	static bool Parse(const FString& JsonText, TMap<FName, FEwigfelsMemoryDef>& Out, FString& OutError);
	static const FEwigfelsMemoryDef* Find(FName Id);
};

/**
 * Macht einen Actor zum Ziel für Wandelsiegel: reparieren (Wiederschein), öffnen (Klinkenzauber), Größe ändern (Schrumpfschein),
 * erinnern (Seelenecho), zurückdrehen (Rückschein), schweben (Leichtschein, nur AEwigfelsThrowable).
 *
 * Im Level: an den Actor hängen, Häkchen setzen, Actor auf "Replicates" stellen. Zerbrochenes: Mesh-Teile mit dem Tag "Ganz"
 * sind nur heil zu sehen, Teile mit "Kaputt" nur zerbrochen. Repariertes und Offenes merkt sich der Weltstatus
 * (Flags <ObjectId>_repariert, <ObjectId>_offen), Quests bekommen {kind: interact, target: ObjectId}.
 * Zustand nur auf dem Server, Aussehen baut jede Maschine aus den replizierten Werten.
 */
UCLASS(ClassGroup = (Ewigfels), meta = (BlueprintSpawnableComponent))
class EWIGFELS_API UEwigfelsSpellTargetComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsSpellTargetComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** delivery "touch": wirkt auf Ding oder Gegner im Blick. OutEnd = Ende des Lichtfadens. false = nichts getroffen. Nur Server. */
	static bool Touch(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Direction, AActor* LockedTarget, FVector& OutEnd);

	/** Kann dieser Effekt hier gerade etwas bewirken? */
	bool Accepts(EEwigfelsSpellEffectType Type) const;

	/** Nur Server. */
	void Apply(const FEwigfelsSpellEffect& Effect, AActor* Caster);

	/** Rune richtig nachgezeichnet. Nur Server. */
	void Unlock();

	UFUNCTION(BlueprintPure, Category = "Ewigfels|World")
	bool IsBroken() const { return bBroken; }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|World")
	bool IsLocked() const { return bLocked; }

	/** Eindeutiger Name für Weltstatus und Quests. Leer = wird nicht gespeichert. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World")
	FName ObjectId;

	/** Zerbrochen: Wiederschein macht es für immer ganz, Rückschein nur für ein paar Sekunden. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, ReplicatedUsing = OnRep_Broken, Category = "Ewigfels|World")
	bool bBroken = false;

	/** false: Nur Rückschein hilft (alte Rätsel). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World")
	bool bRepairable = true;

	/** Rückschein bringt das Ding an seinen Anfangsplatz. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World")
	bool bRewindable = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World")
	bool bResizable = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World")
	bool bLevitates = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, ReplicatedUsing = OnRep_Locked, Category = "Ewigfels|World")
	bool bLocked = false;

	/** Striche der Rune im Schloss (3 leicht, 9 schwer). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World", meta = (ClampMin = 3, ClampMax = 9))
	int32 LockStrokes = 5;

	/** Erinnerung für Seelenecho (Erinnerungen.json). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|World")
	FName MemoryId;

	/** Auf allen Maschinen, auch wenn der Zustand schon aus dem Spielstand kommt. */
	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|World")
	FEwigfelsSpellTargetEvent OnRepaired;

	UPROPERTY(BlueprintAssignable, Category = "Ewigfels|World")
	FEwigfelsSpellTargetEvent OnUnlocked;

protected:
	UFUNCTION()
	void OnRep_Broken();

	UFUNCTION()
	void OnRep_Locked();

	UFUNCTION()
	void OnRep_Scale();

	/** Endgültige Größe, (0,0,0) = nie verändert. */
	UPROPERTY(ReplicatedUsing = OnRep_Scale)
	FVector TargetScale = FVector::ZeroVector;

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_Glow(FLinearColor Color);

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_Memory();

private:
	static UEwigfelsSpellTargetComponent* FindAimed(const AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Direction);
	void ReadSavedState();
	void ShowParts();
	void SetBroken(bool bNew);
	void SetSizeStep(int32 Step);
	/** Weltstatus und Quests. */
	void Report(const TCHAR* FlagSuffix) const;
	void ShowMemoryLine(int32 Index);

	FTransform StartTransform;
	FVector BaseScale = FVector::OneVector;
	int32 SizeStep = 0;
	/** Größe bzw. Rückschein läuft ab. */
	FTimerHandle SizeTimer;
	FTimerHandle RewindTimer;
	FTimerHandle MemoryTimer;
};

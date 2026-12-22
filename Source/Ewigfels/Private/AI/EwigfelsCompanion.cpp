// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsCompanion.h"
#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemyController.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsStoryNPC.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	/** Ab diesem Anteil am Leben kniet er. */
	constexpr float DownFraction = 0.02f;
	constexpr float DownSeconds = 9.f;
	constexpr float FightRadius = 2600.f;
	/** Zu weit weg (cm) und das eine Weile: neben den Spieler setzen. */
	constexpr float LostDistance = 2200.f;
	const TCHAR* BarkKeys[] = { TEXT("start"), TEXT("kill"), TEXT("player_low"), TEXT("down"), TEXT("up"), TEXT("won") };
	static_assert(UE_ARRAY_COUNT(BarkKeys) == static_cast<int32>(EEwigfelsBark::Count), "BarkKeys passt nicht zu EEwigfelsBark");
}

// ---------------------------------------------------------------------------
// Daten

bool FEwigfelsCompanionDef::Parse(const FString& JsonText, TArray<FEwigfelsCompanionDef>& Out, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Root) || !Root || !Root->TryGetArrayField(TEXT("companions"), List))
	{
		OutError = TEXT("kein gültiges JSON mit \"companions\"");
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject>* Obj = nullptr;
		FString Id, Creature;
		if (!Value->TryGetObject(Obj) || !(*Obj)->TryGetStringField(TEXT("id"), Id) || !(*Obj)->TryGetStringField(TEXT("creature"), Creature))
		{
			OutError = TEXT("Begleiter ohne id oder creature");
			return false;
		}
		FEwigfelsCompanionDef& Def = Out.AddDefaulted_GetRef();
		Def.Id = FName(*Id);
		Def.Creature = FName(*Creature);
		const TSharedPtr<FJsonObject>* Look = nullptr;
		if ((*Obj)->TryGetObjectField(TEXT("look_from"), Look))
		{
			Def.LookMission = FName(*(*Look)->GetStringField(TEXT("mission")));
			Def.LookNpc = FName(*(*Look)->GetStringField(TEXT("npc")));
		}
		const TSharedPtr<FJsonObject>* Barks = nullptr;
		if ((*Obj)->TryGetObjectField(TEXT("barks"), Barks))
		{
			for (int32 i = 0; i < UE_ARRAY_COUNT(BarkKeys); ++i)
			{
				const TArray<TSharedPtr<FJsonValue>>* Lines = nullptr;
				if ((*Barks)->TryGetArrayField(BarkKeys[i], Lines))
				{
					for (const TSharedPtr<FJsonValue>& Line : *Lines)
					{
						Def.Barks[i].Add(EwigfelsLanguage::TextFromJson(Line));
					}
				}
			}
		}
	}
	return true;
}

const FEwigfelsCompanionDef* FEwigfelsCompanionDef::Find(FName Id)
{
	static TArray<FEwigfelsCompanionDef> All;
	static FString LoadedFor;
	if (LoadedFor != EwigfelsLanguage::Get()) // Texte hängen an der Sprache
	{
		LoadedFor = EwigfelsLanguage::Get();
		All.Reset();
		FString Text, Error;
		const FString File = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("World"), TEXT("Begleiter.json"));
		if (!FFileHelper::LoadFileToString(Text, *File) || !Parse(Text, All, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Begleiter.json: %s"), *Error);
		}
	}
	return All.FindByPredicate([Id](const FEwigfelsCompanionDef& D) { return D.Id == Id; });
}

// ---------------------------------------------------------------------------
// Figur

AEwigfelsCompanion::AEwigfelsCompanion(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	Appearance = CreateDefaultSubobject<UEwigfelsAppearanceComponent>(TEXT("Appearance"));
	Combat->SetTeam(EEwigfelsTeam::Player);
}

void AEwigfelsCompanion::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsCompanion, CompanionId, COND_InitialOnly);
}

AEwigfelsCompanion* AEwigfelsCompanion::FindFor(const AActor* Player)
{
	if (Player)
	{
		for (TActorIterator<AEwigfelsCompanion> It(Player->GetWorld()); It; ++It)
		{
			if (It->GetMaster() == Player) // nicht GetOwner: das ist nach dem Besetzen die KI
			{
				return *It;
			}
		}
	}
	return nullptr;
}

AEwigfelsCompanion* AEwigfelsCompanion::Join(AActor* Player, FName Id, const FVector& Location)
{
	const FEwigfelsCompanionDef* Def = FEwigfelsCompanionDef::Find(Id);
	if (!Player || !Player->HasAuthority() || !Def)
	{
		return nullptr;
	}
	if (AEwigfelsCompanion* Present = FindFor(Player))
	{
		return Present;
	}
	const FTransform At(FRotator(0.f, Player->GetActorRotation().Yaw, 0.f), Location);
	return Cast<AEwigfelsCompanion>(SpawnHelper(Player, Def->Creature, At, 0.f, StaticClass(), [Id](AEwigfelsEnemy* New)
	{
		CastChecked<AEwigfelsCompanion>(New)->CompanionId = Id;
	}));
}

void AEwigfelsCompanion::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		Combat->SetHealthFloor(DownFraction);
		ApplyLook();
	}
}

void AEwigfelsCompanion::ApplyLook()
{
	const FEwigfelsCompanionDef* Def = FEwigfelsCompanionDef::Find(CompanionId);
	const FEwigfelsMissionDef* Mission = Def ? FEwigfelsMissionDef::Find(Def->LookMission) : nullptr;
	const FEwigfelsMissionNpc* Npc = Mission ? Mission->Npcs.FindByPredicate([Def](const FEwigfelsMissionNpc& N) { return N.Id == Def->LookNpc; }) : nullptr;
	if (Npc)
	{
		AEwigfelsStoryNPC::DressAs(*Npc, this, Appearance);
	}
}

// ---------------------------------------------------------------------------
// Verhalten

void AEwigfelsCompanion::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const AActor* Player = GetMaster();
	if (!HasAuthority())
	{
		return;
	}
	if (!Player)
	{
		Destroy(); // Spieler ist weg
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (IsDown())
	{
		if (Now >= DownUntil)
		{
			DownUntil = 0.f;
			Combat->SetSafe(false);
			Combat->RemoveStatus(TEXT("stunned"));
			Combat->Heal(Combat->GetMaxHealth() * 0.7f);
			Bark(EEwigfelsBark::Up, true);
		}
		return;
	}
	if (Combat->GetHealth() <= Combat->GetMaxHealth() * DownFraction + 0.5f)
	{
		DownUntil = Now + DownSeconds;
		Caster->InterruptCast();
		Combat->ClearStatuses();
		Combat->ApplyStatus(TEXT("stunned"), DownSeconds, this);
		Combat->SetSafe(true);
		SetThreatTarget(nullptr);
		Bark(EEwigfelsBark::Down, true);
		return;
	}
	if (Now >= NextCheck)
	{
		NextCheck = Now + 0.5f;
		UpdateFight();
		CatchUp(Player);
	}
}

void AEwigfelsCompanion::UpdateFight()
{
	const AActor* Player = GetMaster();
	int32 Foes = 0;
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); It; ++It)
	{
		const FEwigfelsCreatureDef* Def = It->GetCreatureDef();
		Foes += Def && Def->Behavior != EEwigfelsCreatureBehavior::Dummy && !It->IsDefeated() && UEwigfelsCombatComponent::AreHostile(this, *It)
			&& FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) < FMath::Square(FightRadius);
	}
	if (Foes > 0 && LastFoes == 0)
	{
		Bark(EEwigfelsBark::Start);
	}
	else if (Foes == 0 && LastFoes > 0)
	{
		Bark(EEwigfelsBark::Won, true);
	}
	else if (Foes < LastFoes && FMath::FRand() < 0.4f)
	{
		Bark(EEwigfelsBark::Kill);
	}
	LastFoes = Foes;

	const UEwigfelsCombatComponent* Theirs = UEwigfelsCombatComponent::Find(Player);
	const bool bLow = Theirs && !Theirs->IsDead() && Theirs->GetHealth() < Theirs->GetMaxHealth() * 0.3f;
	if (bLow && !bPlayerWasLow)
	{
		Bark(EEwigfelsBark::PlayerLow, true);
	}
	bPlayerWasLow = bLow;
	if (Foes == 0)
	{
		Combat->Heal(Combat->GetMaxHealth() * 0.04f); // verschnauft
	}
}

void AEwigfelsCompanion::CatchUp(const AActor* Player)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (FVector::Dist(Player->GetActorLocation(), GetActorLocation()) < LostDistance)
	{
		FarSince = -1.f;
		return;
	}
	if (FarSince < 0.f)
	{
		FarSince = Now;
	}
	const ACharacter* Hero = Cast<ACharacter>(Player);
	if (Now - FarSince < 3.f || !Hero || !Hero->GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	// Hinter dem Spieler auftauchen, wo ihn die Kamera nicht zeigt
	const FVector Behind = Player->GetActorLocation() - Hero->GetControlRotation().Vector().GetSafeNormal2D() * 700.f + FVector(0.f, 0.f, 40.f);
	if (TeleportTo(Behind, Player->GetActorRotation()) || TeleportTo(Player->GetActorLocation() - Player->GetActorForwardVector() * 150.f, Player->GetActorRotation()))
	{
		FarSince = -1.f;
	}
}

void AEwigfelsCompanion::Bark(EEwigfelsBark Kind, bool bForce)
{
	const FEwigfelsCompanionDef* Def = FEwigfelsCompanionDef::Find(CompanionId);
	const int32 Num = Def ? Def->Barks[static_cast<int32>(Kind)].Num() : 0;
	const float Now = GetWorld()->GetTimeSeconds();
	if (Num == 0 || (!bForce && Now < NextBark))
	{
		return;
	}
	NextBark = Now + 9.f;
	int32 Index = FMath::RandRange(0, Num - 1);
	const int32 Key = static_cast<int32>(Kind) * 100;
	if (Key + Index == LastBark) // nicht zweimal dasselbe
	{
		Index = (Index + 1) % Num;
	}
	LastBark = Key + Index;
	UE_LOG(LogEwigfels, Verbose, TEXT("%s: %s"), *CompanionId.ToString(), BarkKeys[static_cast<int32>(Kind)]);
	Multicast_Bark(static_cast<uint8>(Kind), static_cast<uint8>(Index));
}

void AEwigfelsCompanion::Multicast_Bark_Implementation(uint8 Kind, uint8 Index)
{
	const FEwigfelsCompanionDef* Def = FEwigfelsCompanionDef::Find(CompanionId);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AEwigfelsCharacter* Listener = PC && PC->IsLocalController() ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
	if (Def && Listener && Kind < static_cast<uint8>(EEwigfelsBark::Count) && Def->Barks[Kind].IsValidIndex(Index)
		&& FVector::DistSquared(Listener->GetActorLocation(), GetActorLocation()) < FMath::Square(4000.f))
	{
		Listener->ShowBark(GetDisplayName(), Def->Barks[Kind][Index], 3.5f);
	}
}

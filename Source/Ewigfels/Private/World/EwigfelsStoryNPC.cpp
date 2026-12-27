// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsStoryNPC.h"
#include "AI/EwigfelsCreatureBodyComponent.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Appearance/EwigfelsAppearanceSubsystem.h"
#include "Character/EwigfelsCharacter.h"
#include "Character/EwigfelsPlaceholderBody.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "World/EwigfelsChatter.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsMissionDirector.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "EwigfelsStoryNPC"

namespace
{
	/** So weit darf der Spieler zurückbleiben, bevor die Figur wartet (cm). */
	constexpr float LeadWaitDistance = 800.f;
	/** Tempo der Laufschleife: so schnell holt die Figur auf, wenn der Spieler schon weiter vorn ist. */
	constexpr float CatchUpSpeed = 500.f;
	/** Anrempeln: erst ab diesem Tempo der Spielfigur, ab BumpHardSpeed kräftig (Sprint). */
	constexpr float BumpMinSpeed = 120.f, BumpHardSpeed = 520.f;
	constexpr float BumpSeconds = 0.8f;
	const TCHAR* StoryAnimFolder = TEXT("/Game/Characters/UEFN_Mannequin/Animations");
}

AEwigfelsStoryNPC::AEwigfelsStoryNPC()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicatingMovement(true);
	GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
	GetMesh()->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.f, 260.f, 0.f);
	GetCharacterMovement()->MaxAcceleration = 600.f; // weich anlaufen und ausrollen
	GetCharacterMovement()->BrakingDecelerationWalking = 500.f;
	GetCharacterMovement()->BrakingFrictionFactor = 0.5f;
	GetCharacterMovement()->bRunPhysicsWithNoController = true; // läuft und fällt ohne KI-Controller

	Combat = CreateDefaultSubobject<UEwigfelsCombatComponent>(TEXT("Combat"));
	Combat->SetTeam(EEwigfelsTeam::Neutral); // Gegner und Spieler lassen Story-Figuren in Ruhe

	PlaceholderBody = CreateDefaultSubobject<UEwigfelsPlaceholderBody>(TEXT("PlaceholderBody"));
	PlaceholderBody->SetupAttachment(RootComponent);
	Body = CreateDefaultSubobject<UEwigfelsCreatureBodyComponent>(TEXT("Body"));
	Appearance = CreateDefaultSubobject<UEwigfelsAppearanceComponent>(TEXT("Appearance"));
}

void AEwigfelsStoryNPC::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsStoryNPC, MissionId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AEwigfelsStoryNPC, NpcIndex, COND_InitialOnly);
}

const FEwigfelsMissionNpc* AEwigfelsStoryNPC::GetDef() const
{
	const FEwigfelsMissionDef* Mission = FEwigfelsMissionDef::Find(MissionId);
	return Mission && Mission->Npcs.IsValidIndex(NpcIndex) ? &Mission->Npcs[NpcIndex] : nullptr;
}

FName AEwigfelsStoryNPC::GetNpcId() const
{
	const FEwigfelsMissionNpc* Def = GetDef();
	return Def ? Def->Id : NAME_None;
}

float AEwigfelsStoryNPC::HalfHeightOf(const FEwigfelsMissionNpc& Def)
{
	return 90.f * Def.Height;
}

void AEwigfelsStoryNPC::BeginPlay()
{
	// Vor Super: der Platzhalter baut sich nur auf, wenn hier kein echter Körper entsteht
	const FEwigfelsMissionNpc* Def = GetDef();
	if (Def)
	{
		GetCapsuleComponent()->SetCapsuleSize(FMath::Min(34.f, 34.f * Def->Height + 4.f), HalfHeightOf(*Def));
		GetCharacterMovement()->MaxWalkSpeed = Def->WalkSpeed;
		PlaceholderBody->SetLook(FLinearColor(0.08f, 0.16f, 0.1f), FLinearColor(0.55f, 1.f, 0.6f), FLinearColor(0.85f, 1.f, 0.85f), Def->Height, false);
		if (UStaticMesh* Shape = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Def->Mesh)))
		{
			PlaceholderBody->SetBodyMesh(Shape, Def->Motion);
			Appearance->DestroyComponent(); // sonst zieht es dem Teekessel die Standardfigur an
		}
		else
		{
			BuildBody(*Def);
		}
	}
	Super::BeginPlay();
	if (Def && Def->Mesh.IsNull() && HasAuthority())
	{
		DressAs(*Def, this, Appearance);
	}
}

void AEwigfelsStoryNPC::BuildBody(const FEwigfelsMissionNpc& Def)
{
	const UGameInstance* GI = GetGameInstance();
	const UEwigfelsAppearanceSubsystem* Looks = GI ? GI->GetSubsystem<UEwigfelsAppearanceSubsystem>() : nullptr;
	const FEwigfelsLookCatalog* Catalog = Looks ? &Looks->GetCatalog() : nullptr;
	const FEwigfelsLookOption* BodyOption = Catalog
		? Catalog->Find(EwigfelsLook::Cat::Body, Def.BodyType.IsNone() ? Catalog->Defaults.BodyType : Def.BodyType) : nullptr;

	FEwigfelsCreatureDef Figure;
	Figure.Look.Height = Def.Height;
	Figure.AnimSet.Idle = FSoftObjectPath(FString::Printf(TEXT("%s/Idle/M_Relaxed_Stand_Idle_Loop.M_Relaxed_Stand_Idle_Loop"), StoryAnimFolder));
	Figure.AnimSet.Fwd = FSoftObjectPath(FString::Printf(TEXT("%s/Walk/M_Neutral_Walk_Loop_F.M_Neutral_Walk_Loop_F"), StoryAnimFolder));
	Figure.AnimSet.Run = FSoftObjectPath(FString::Printf(TEXT("%s/Run/M_Neutral_Run_Loop_F.M_Neutral_Run_Loop_F"), StoryAnimFolder));
	Figure.AnimSet.RunSpeed = 500.f;
	Figure.AnimSet.Bwd = Figure.AnimSet.Left = Figure.AnimSet.Right = Figure.AnimSet.Fwd;
	Figure.AnimSet.ClipSpeed = 200.f;
	for (int32 i = 1; i <= 8; ++i)
	{
		Figure.AnimSet.Breaks.Add(FSoftObjectPath(FString::Printf(TEXT("%s/Idle/M_Relaxed_Stand_Idle_Break_v%02d.M_Relaxed_Stand_Idle_Break_v%02d"), StoryAnimFolder, i, i)));
	}
	for (const TCHAR* Clip : { TEXT("Zurueck"), TEXT("Stolpern"), TEXT("Seite_Rechts"), TEXT("Seite_Links") }) // Stoß von vorn, hinten, links, rechts
	{
		Figure.AnimSet.Hit.Add(FSoftObjectPath(FString::Printf(TEXT("/Game/Animations/Combat/Treffer/A_Treffer_%s.A_Treffer_%s"), Clip, Clip)));
	}
	Figure.AnimSet.bSpeedPerHeight = true;
	if (BodyOption && EwigfelsSpellVisuals::LoadIfExists(BodyOption->Asset) && EwigfelsSpellVisuals::LoadIfExists(Figure.AnimSet.Idle))
	{
		Figure.Look.Mesh = BodyOption->Asset;
		Body->Build(Figure);
		return;
	}
	// Ohne Figuren-Baukasten: Erwachsene bekommen den Körper der Novizen
	const UEwigfelsCreatureSubsystem* Creatures = GI ? GI->GetSubsystem<UEwigfelsCreatureSubsystem>() : nullptr;
	const FEwigfelsCreatureDef* Novize = Creatures ? Creatures->FindCreature(TEXT("Novize")) : nullptr;
	if (Novize && Def.Height > 0.85f)
	{
		Figure = *Novize;
		Figure.Look.Height = Def.Height;
		Figure.Look.Mesh = FSoftObjectPath(TEXT("/Game/ParagonGideon/Characters/Heroes/Gideon/Meshes/Gideon.Gideon"));
		Body->Build(Figure);
	}
}

void AEwigfelsStoryNPC::DressAs(const FEwigfelsMissionNpc& Def, const ACharacter* Figure, UEwigfelsAppearanceComponent* Appearance)
{
	const UGameInstance* GI = Figure->GetGameInstance();
	const UEwigfelsAppearanceSubsystem* Looks = GI ? GI->GetSubsystem<UEwigfelsAppearanceSubsystem>() : nullptr;
	const USkeletalMeshComponent* Skel = Figure->GetMesh();
	if (!Looks || (Skel->GetSkeletalMeshAsset() && Skel->GetSkeletalMeshAsset()->GetPathName().Contains(TEXT("Paragon"))))
	{
		return; // Ersatzkörper hat ein anderes Skelett: keine Köpfe und Kleider dranhängen
	}
	FEwigfelsAppearance Look = Looks->GetCatalog().Defaults;
	Look.Name = Def.Name.ToString();
	Look.Height = 1.f; // die Größe steckt schon im Körper
	Look.bCreated = true;
	if (!Def.BodyType.IsNone()) { Look.BodyType = Def.BodyType; }
	if (!Def.Face.IsNone())     { Look.FaceA = Look.FaceB = Def.Face; }
	if (!Def.Hair.IsNone())     { Look.HairStyle = Def.Hair; }
	if (!Def.Beard.IsNone())    { Look.Beard = Def.Beard; }
	if (!Def.SkinColor.IsEmpty()) { Look.SkinColor = FColor::FromHex(Def.SkinColor); }
	if (!Def.HairColor.IsEmpty()) { Look.HairColor = Look.HairTipColor = FColor::FromHex(Def.HairColor); }
	for (const TPair<FName, TPair<FName, FString>>& Piece : Def.Outfit)
	{
		FEwigfelsOutfitPiece& Target = Look.FindOrAddPiece(Piece.Key);
		if (!Piece.Value.Key.IsNone())      { Target.Item = Piece.Value.Key; }
		if (!Piece.Value.Value.IsEmpty())   { Target.Color1 = FColor::FromHex(Piece.Value.Value); }
	}
	Appearance->SetAppearanceAuthority(Look);
}

bool AEwigfelsStoryNPC::CanTalk() const
{
	const FEwigfelsMissionNpc* Def = GetDef();
	const AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	return Def && Director && !Def->Dialogue.IsNone()
		&& Director->HasOpenObjective(TEXT("dialogue"), Def->Dialogue.ToString())
		&& (Def->After.IsNone() || Director->IsObjectiveDone(Def->After));
}

FText AEwigfelsStoryNPC::GetInteractPrompt_Implementation() const
{
	const FEwigfelsMissionNpc* Def = GetDef();
	if (!Def || (!CanTalk() && !CanChat()))
	{
		return FText::GetEmpty();
	}
	return FText::Format(CanTalk() ? LOCTEXT("Talk", "Mit {0} sprechen") : LOCTEXT("Chat", "{0} ansprechen"), Def->Name);
}

void AEwigfelsStoryNPC::Interact_Implementation(APawn* InstigatorPawn)
{
	const AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(InstigatorPawn);
	const FEwigfelsMissionNpc* Def = GetDef();
	const FEwigfelsMissionDef* Mission = MissionId.IsNone() ? nullptr : FEwigfelsMissionDef::Find(MissionId);
	if (Player && Player->GetDialogueRunner() && Def && Mission && CanTalk())
	{
		Player->GetDialogueRunner()->StartDialogue(Def->Dialogue, Mission->DialoguePath, this);
	}
	else if (Player && !CanTalk())
	{
		if (HasAuthority()) { Chat(InstigatorPawn); }
		else if (Player->GetDialogueRunner()) { Player->GetDialogueRunner()->Server_Chat(this); }
	}
}

bool AEwigfelsStoryNPC::CanChat() const
{
	const FEwigfelsMissionNpc* Def = GetDef();
	return Def && UEwigfelsChatterSubsystem::HasLines(Def->Id, Def->Role);
}

void AEwigfelsStoryNPC::Chat(APawn* Player)
{
	const FEwigfelsMissionNpc* Def = GetDef();
	const UEwigfelsChatterSubsystem* Chatter = GetWorld()->GetSubsystem<UEwigfelsChatterSubsystem>();
	const float Now = GetWorld()->GetTimeSeconds();
	if (!HasAuthority() || !Def || !Chatter || !Player || Now < HoldUntil)
	{
		return;
	}
	const FEwigfelsChatterLine* Line = Chatter->Pick(Def->Id, Def->Role, UsedLines);
	if (!Line)
	{
		return;
	}
	const FEwigfelsChatterLine* Greet = Chatter->PickAny(TEXT("hero_greet"));
	HoldWith = Player;
	HoldUntil = Now + (Greet ? EwigfelsVoice::ReadSeconds(Greet->Text) : 0.f) + EwigfelsVoice::ReadSeconds(Line->Text) + 0.5f;
	Multicast_Chat(Greet ? Greet->Id : NAME_None, Line->Id, Player);
}

void AEwigfelsStoryNPC::Say(FName Kind, APawn* Player)
{
	const FEwigfelsMissionNpc* Def = GetDef();
	const UEwigfelsChatterSubsystem* Chatter = GetWorld()->GetSubsystem<UEwigfelsChatterSubsystem>();
	const float Now = GetWorld()->GetTimeSeconds();
	if (!HasAuthority() || !Def || !Chatter || Now < HoldUntil)
	{
		return;
	}
	if (const FEwigfelsChatterLine* Line = Chatter->PickAny(Kind, Def->Id, Def->Role))
	{
		HoldWith = Player;
		HoldUntil = Now + 2.f;
		Multicast_Chat(NAME_None, Line->Id, Player);
	}
}

void AEwigfelsStoryNPC::Multicast_Chat_Implementation(FName GreetId, FName LineId, APawn* Player)
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(AnswerTimer);
	const FEwigfelsChatterLine* Greet = UEwigfelsChatterSubsystem::Find(GreetId);
	const TWeakObjectPtr<APawn> With = Player;
	if (!Greet)
	{
		ShowChatLine(LineId, false, With);
		return;
	}
	if (AEwigfelsCharacter* Hero = Cast<AEwigfelsCharacter>(Player); Hero && Hero->IsLocallyControlled())
	{
		UEwigfelsChatterSubsystem::HeroLine(*Hero, Greet->Id, Greet->Text);
	}
	Timers.SetTimer(ChatTimer, FTimerDelegate::CreateUObject(this, &AEwigfelsStoryNPC::ShowChatLine, LineId, false, With), EwigfelsVoice::ReadSeconds(Greet->Text), false);
}

void AEwigfelsStoryNPC::ShowChatLine(FName LineId, bool bHeroAnswer, TWeakObjectPtr<APawn> Player)
{
	const FEwigfelsMissionNpc* Def = GetDef();
	const FEwigfelsChatterLine* Line = UEwigfelsChatterSubsystem::Find(LineId);
	AEwigfelsCharacter* Hero = Cast<AEwigfelsCharacter>(Player.Get());
	if (!Def || !Line || !Hero)
	{
		return;
	}
	if (bHeroAnswer)
	{
		if (Hero->IsLocallyControlled())
		{
			UEwigfelsChatterSubsystem::HeroLine(*Hero, FName(*(LineId.ToString() + TEXT("_A"))), Line->Hero);
		}
		return;
	}
	const float Seconds = EwigfelsVoice::ReadSeconds(Line->Text);
	EwigfelsVoice::Play(this, LineId, Def->Voice);
	if (Hero->IsLocallyControlled())
	{
		Hero->ShowBark(Def->Name, Line->Text, Seconds);
		if (!Line->Hero.IsEmpty())
		{
			GetWorldTimerManager().SetTimer(AnswerTimer, FTimerDelegate::CreateUObject(this, &AEwigfelsStoryNPC::ShowChatLine, LineId, true, Player), Seconds, false);
		}
	}
}

void AEwigfelsStoryNPC::Stroll(const FEwigfelsMissionNpc& Def, const APawn* Player, float Distance)
{
	const float Now = GetWorld()->GetTimeSeconds();
	PathIndex %= Def.Path.Num();
	const FVector To = (Def.Path[PathIndex] - GetActorLocation()) * FVector(1.f, 1.f, 0.f);
	if (To.Size() < 70.f)
	{
		PathIndex = (PathIndex + 1) % Def.Path.Num();
		RestUntil = Now + (FMath::FRand() < 0.35f ? FMath::FRandRange(2.f, 6.f) : 0.f);
		StuckSince = -1.f;
		return;
	}
	// Nicht in den Spieler hineinlaufen
	const FVector ToPlayer = Player->GetActorLocation() - GetActorLocation();
	const bool bInWay = Distance < 130.f && FVector::DotProduct(ToPlayer.GetSafeNormal2D(), To.GetSafeNormal()) > 0.5f;
	if (Now < RestUntil || bInWay)
	{
		StuckSince = -1.f;
		return;
	}
	GetCharacterMovement()->MaxWalkSpeed = Def.WalkSpeed;
	AddMovementInput(To.GetSafeNormal());
	if (GetVelocity().Size2D() > 25.f)
	{
		StuckSince = -1.f;
	}
	else if (StuckSince < 0.f)
	{
		StuckSince = Now;
	}
	else if (Now - StuckSince > 2.f)
	{
		PathIndex = (PathIndex + 1) % Def.Path.Num(); // hängt an etwas: anderes Ziel
		StuckSince = -1.f;
	}
}

const APawn* AEwigfelsStoryNPC::FindNearestPlayer(float& OutDistance) const
{
	const APawn* Best = nullptr;
	OutDistance = TNumericLimits<float>::Max();
	for (TActorIterator<AEwigfelsCharacter> It(GetWorld()); It; ++It)
	{
		const float Distance = FVector::Dist2D(It->GetActorLocation(), GetActorLocation());
		if (It->IsPlayerControlled() && Distance < OutDistance)
		{
			OutDistance = Distance;
			Best = *It;
		}
	}
	return Best;
}

void AEwigfelsStoryNPC::NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation,
	FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit)
{
	Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);
	AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(Other);
	const float Now = GetWorld()->GetTimeSeconds();
	if (!HasAuthority() || bSelfMoved || !Player || !Player->IsPlayerControlled() || Now < BumpedUntil || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	const FVector Run = Player->GetVelocity() * FVector(1.f, 1.f, 0.f);
	const FVector Ahead = Run.GetSafeNormal();
	const FVector Off = (GetActorLocation() - Player->GetActorLocation()) * FVector(1.f, 1.f, 0.f);
	if (Run.Size() < BumpMinSpeed || (Off.GetSafeNormal() | Ahead) < 0.35f) // nur entlanggestreift
	{
		return;
	}
	// Aus dem Weg: nach hinten und zu der Seite, auf der die Figur ohnehin schon steht
	FVector Side = Off - Ahead * (Off | Ahead);
	Side = Side.Size() > 3.f ? Side.GetSafeNormal() : FVector::CrossProduct(FVector::UpVector, Ahead);
	const FVector Push = (Ahead * 0.6f + Side * 0.8f).GetSafeNormal();
	const bool bHard = Run.Size() >= BumpHardSpeed;
	BumpedUntil = Now + BumpSeconds;

	// Kein Schritt vom Steg oder in eine Stufe: dort bleibt es bei der Bewegung
	const FVector To = GetActorLocation() + Push * 90.f;
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FHitResult Floor;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsBump), false, this);
	Params.AddIgnoredActor(Player);
	if (GetWorld()->LineTraceSingleByChannel(Floor, To, To - FVector(0.f, 0.f, Half + 45.f), ECC_Pawn, Params))
	{
		GetCharacterMovement()->Velocity = Push * (bHard ? 380.f : 260.f);
	}
	Multicast_Bump(Player, Push, bHard);
	Say(TEXT("bump"), Player);
}

void AEwigfelsStoryNPC::Multicast_Bump_Implementation(AEwigfelsCharacter* Player, FVector_NetQuantizeNormal Push, bool bHard)
{
	Body->PlayHit(-FVector(Push), bHard ? 1.25f : 1.f);
	if (Player)
	{
		Player->PlayBump(bHard);
	}
}

void AEwigfelsStoryNPC::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority())
	{
		return;
	}
	const FEwigfelsMissionNpc* Def = GetDef();
	float Distance = 0.f;
	const APawn* Player = FindNearestPlayer(Distance);
	if (!Def || !Player || GetWorld()->GetTimeSeconds() < BumpedUntil)
	{
		return;
	}

	if (GetWorld()->GetTimeSeconds() < HoldUntil && HoldWith.IsValid())
	{
		const FRotator Want(0.f, (HoldWith->GetActorLocation() - GetActorLocation()).Rotation().Yaw, 0.f);
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), Want, DeltaSeconds, 6.f));
		return;
	}
	if (Def->bLoop && Def->Path.Num() > 1)
	{
		Stroll(*Def, Player, Distance);
		return;
	}
	if (Def->Path.IsValidIndex(PathIndex))
	{
		const FVector To = (Def->Path[PathIndex] - GetActorLocation()) * FVector(1.f, 1.f, 0.f);
		if (To.Size() < 90.f)
		{
			++PathIndex;
			return;
		}
		// Weiter, solange der Spieler nah ist oder schon weiter vorn läuft
		const bool bPlayerAhead = FVector::Dist2D(Player->GetActorLocation(), Def->Path.Last()) < FVector::Dist2D(GetActorLocation(), Def->Path.Last());
		if (Distance < LeadWaitDistance || bPlayerAhead)
		{
			GetCharacterMovement()->MaxWalkSpeed = bPlayerAhead && Distance > 300.f ? CatchUpSpeed : Def->WalkSpeed;
			AddMovementInput(To.GetSafeNormal());
			return;
		}
	}
	// Steht: dem Spieler zuwenden, wenn er in der Nähe ist
	if (Distance < 900.f)
	{
		const FRotator Want(0.f, (Player->GetActorLocation() - GetActorLocation()).Rotation().Yaw, 0.f);
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), Want, DeltaSeconds, 5.f));
	}
}

#undef LOCTEXT_NAMESPACE

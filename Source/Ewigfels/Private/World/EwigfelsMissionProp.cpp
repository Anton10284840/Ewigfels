// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMissionProp.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "UI/EwigfelsRuneLock.h"
#include "World/EwigfelsChatter.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsMissionDirector.h"
#include "Animation/AnimMontage.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

namespace
{
	const FLinearColor MothColor(1.f, 0.86f, 0.5f);
	constexpr float RunnerHomeSeconds = 2.2f;
	constexpr float RunnerReturnSeconds = 1.5f;
	constexpr int32 PuzzleTimedTries = 2;  // so oft darf die Zeit ablaufen, dann kommt der Tipp
	constexpr int32 PuzzleLinkedTries = 9; // so viele Griffe ohne Lösung
	constexpr float RiftFizzleSeconds = 2.5f;
	const FLinearColor RiftColor(0.72f, 0.42f, 1.f);
	const FLinearColor EmberColor(0.35f, 0.4f, 0.55f);
	constexpr float PropReach = 420.f; // Prüfung auf dem Server, etwas großzügiger als der Fokus der Figur (280)
}

AEwigfelsMissionProp::AEwigfelsMissionProp()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // nur der Falter bewegt sich
	bReplicates = true;

	Trigger = CreateDefaultSubobject<USphereComponent>(TEXT("Trigger"));
	Trigger->InitSphereRadius(70.f);
	Trigger->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Trigger->SetCollisionObjectType(ECC_WorldDynamic);
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore); // nur für die Umkreis-Suche der Figur, nie im Weg
	Trigger->SetCanEverAffectNavigation(false);
	RootComponent = Trigger;

	auto MakePart = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(RootComponent);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		Part->SetVisibility(false);
		return Part;
	};
	Stand = MakePart(TEXT("Stand"));
	Flame = MakePart(TEXT("Flame"));
	WingL = MakePart(TEXT("WingL"));
	WingR = MakePart(TEXT("WingR"));
	Flame->SetCastShadow(false);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(900.f);
	Light->SetCastShadows(false);
}

void AEwigfelsMissionProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsMissionProp, MissionId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AEwigfelsMissionProp, PropId, COND_InitialOnly);
	DOREPLIFETIME(AEwigfelsMissionProp, Step);
	DOREPLIFETIME(AEwigfelsMissionProp, bDone);
	DOREPLIFETIME(AEwigfelsMissionProp, LitColor);
}

const FEwigfelsMissionProp* AEwigfelsMissionProp::GetDef() const
{
	const FEwigfelsMissionDef* Mission = FEwigfelsMissionDef::Find(MissionId);
	return Mission ? Mission->FindProp(PropId) : nullptr;
}

bool AEwigfelsMissionProp::IsMoth() const
{
	const FEwigfelsMissionProp* Def = GetDef();
	return Def && Def->Kind == TEXT("moth");
}

bool AEwigfelsMissionProp::IsRunes() const
{
	const FEwigfelsMissionProp* Def = GetDef();
	return Def && Def->Kind == TEXT("runes");
}

bool AEwigfelsMissionProp::IsRunner() const
{
	const FEwigfelsMissionProp* Def = GetDef();
	return Def && Def->Kind == TEXT("runner");
}

bool AEwigfelsMissionProp::IsRift() const
{
	const FEwigfelsMissionProp* Def = GetDef();
	return Def && Def->Kind == TEXT("rift");
}

FVector AEwigfelsMissionProp::GetSpot() const
{
	const FEwigfelsMissionProp* Def = GetDef();
	return Def ? Def->Spots[FMath::Min<int32>(Step, Def->Spots.Num() - 1)] : GetActorLocation();
}

void AEwigfelsMissionProp::BeginPlay()
{
	Super::BeginPlay();
	const FEwigfelsMissionProp* Def = GetDef();
	if (!Def)
	{
		return;
	}
	UStaticMesh* Sphere = EwigfelsSpellVisuals::GetShape(TEXT("sphere"));
	Flame->SetStaticMesh(Sphere);
	if (IsRunes())
	{
		Trigger->SetCollisionEnabled(ECollisionEnabled::NoCollision); // man tritt drauf, statt zu drücken
		TArray<FVector> Places = Def->Spots;
		Places.Append(Def->Wrong);
		for (const FVector& Place : Places)
		{
			UStaticMeshComponent* Plate = NewObject<UStaticMeshComponent>(this);
			UStaticMesh* Sign = Def->PlateMeshes.Num() > 0
				? Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Def->PlateMeshes[Plates.Num() % Def->PlateMeshes.Num()])) : nullptr;
			Plate->SetStaticMesh(Sign ? Sign : EwigfelsSpellVisuals::GetShape(TEXT("cylinder")));
			Plate->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Plate->SetCanEverAffectNavigation(false);
			Plate->SetCastShadow(false);
			Plate->SetupAttachment(RootComponent);
			Plate->RegisterComponent();
			Plate->SetWorldLocationAndRotation(Place, FRotator(0.f, Def->Yaw, 0.f));
			Plate->SetWorldScale3D(Sign ? FVector::OneVector : FVector(1.05f, 1.05f, 0.02f));
			Plates.Add(Plate);
			PlateMats.Add(EwigfelsSpellVisuals::ApplyGlow(Plate, LitColor, 0.15f));
		}
		SetActorTickEnabled(true);
	}
	else if (IsMoth())
	{
		// Leuchtender Leib, zwei Papierflügel
		Flame->SetRelativeScale3D(FVector(0.09f, 0.045f, 0.045f));
		Flame->SetVisibility(true);
		EwigfelsSpellVisuals::ApplyGlow(Flame, MothColor, 5.f);
		EwigfelsSpellVisuals::AddHalo(Flame, MothColor, 26.f, 0.8f);
		UStaticMesh* WingMesh = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(TEXT("/Game/Environment/Prolog/SM_Falterfluegel.SM_Falterfluegel"))));
		for (UStaticMeshComponent* Wing : { WingL.Get(), WingR.Get() })
		{
			Wing->SetStaticMesh(WingMesh ? WingMesh : EwigfelsSpellVisuals::GetShape(TEXT("cube")));
			Wing->SetRelativeScale3D(WingMesh ? FVector(1.f, Wing == WingL ? -1.f : 1.f, 1.f) : FVector(0.11f, 0.13f, 0.004f));
			Wing->SetVisibility(true);
			EwigfelsSpellVisuals::ApplyGlow(Wing, FLinearColor(0.95f, 0.88f, 0.7f), 1.2f);
		}
		Light->SetLightColor(MothColor);
		Light->SetIntensity(60.f);
		Light->SetAttenuationRadius(350.f);
		SetActorTickEnabled(true);
	}
	else
	{
		const FVector FlameOffset(0.f, 0.f, Def->FlameHeight);
		if (UStaticMesh* Mesh = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Def->Mesh)))
		{
			Stand->SetStaticMesh(Mesh);
			Stand->SetVisibility(true);
		}
		else if (Def->FlameHeight > 60.f && Def->Strokes == 0 && !IsRift())
		{
			// Ohne Modell: schlichter Pfahl
			Stand->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("cylinder")));
			Stand->SetRelativeLocation(FlameOffset * 0.5f);
			Stand->SetRelativeScale3D(FVector(0.09f, 0.09f, Def->FlameHeight / 100.f));
			Stand->SetVisibility(true);
			EwigfelsSpellVisuals::ApplySolid(Stand, FLinearColor(0.05f, 0.04f, 0.035f), 0.6f);
		}
		Flame->SetRelativeLocation(FlameOffset);
		Flame->SetRelativeScale3D(FVector(0.1f, 0.1f, 0.15f));
		Light->SetRelativeLocation(FlameOffset);
		// Stehlampe: die Umkreis-Suche soll den Fuß finden, nicht die Flamme in 3 m Höhe
		Trigger->SetSphereRadius(80.f);
		if (IsRunner() || IsRift())
		{
			SetActorTickEnabled(true);
		}
	}
	if (HasAuthority() && GetPuzzle() && Def->bLit)
	{
		SetLit(true);
	}
	ShownStep = Step;
	RefreshLook();
}

const FEwigfelsMissionPuzzle* AEwigfelsMissionProp::GetPuzzle() const
{
	const FEwigfelsMissionDef* Mission = FEwigfelsMissionDef::Find(MissionId);
	const FEwigfelsMissionProp* Def = Mission ? Mission->FindProp(PropId) : nullptr;
	return Def && !Def->Puzzle.IsNone() ? Mission->FindPuzzle(Def->Puzzle) : nullptr;
}

TArray<AEwigfelsMissionProp*> AEwigfelsMissionProp::GetPeers() const
{
	TArray<AEwigfelsMissionProp*> Peers;
	const FEwigfelsMissionPuzzle* Puzzle = GetPuzzle();
	for (TActorIterator<AEwigfelsMissionProp> It(GetWorld()); Puzzle && It; ++It)
	{
		if (It->GetPuzzle() == Puzzle)
		{
			Peers.Add(*It);
		}
	}
	return Peers;
}

void AEwigfelsMissionProp::SetLit(bool bLit)
{
	if (bDone != bLit)
	{
		bDone = bLit;
		Step = bLit ? 1 : 0;
		ForceNetUpdate();
		OnRep_State();
	}
}

void AEwigfelsMissionProp::UsePuzzle(const FEwigfelsMissionProp& Def, const FEwigfelsMissionPuzzle& Puzzle)
{
	const TArray<AEwigfelsMissionProp*> Peers = GetPeers();
	const FLinearColor Color = LitColor;
	const bool bLinked = Def.Links.Num() > 0;
	SetLit(!bLinked || !bDone);
	for (AEwigfelsMissionProp* Peer : Peers)
	{
		if (Def.Links.Contains(Peer->PropId))
		{
			Peer->LitColor = Color;
			Peer->SetLit(!Peer->bDone);
		}
	}
	AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	const bool bSolved = !Peers.ContainsByPredicate([](const AEwigfelsMissionProp* P) { return !P->bDone; });
	if (!bSolved)
	{
		if (Puzzle.Seconds > 0.f && !Peers.ContainsByPredicate([this](const AEwigfelsMissionProp* P) { return P != this && P->bDone; }))
		{
			GetWorldTimerManager().SetTimer(PuzzleTimer, this, &AEwigfelsMissionProp::HandleTimeUp, Puzzle.Seconds, false);
		}
		if (bLinked)
		{
			for (AEwigfelsMissionProp* Peer : Peers) { ++Peer->Tries; }
		}
		const FText& Line = bLinked && Tries % PuzzleLinkedTries == 0 ? Puzzle.Hint : (Def.Says.Num() > 0 ? Def.Says[0] : FText::GetEmpty());
		if (Director && !Line.IsEmpty())
		{
			Director->Say(Line, 3.f);
		}
		return;
	}
	for (AEwigfelsMissionProp* Peer : Peers)
	{
		GetWorldTimerManager().ClearTimer(Peer->PuzzleTimer);
		Peer->Trigger->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	if (Director)
	{
		Director->Say(Puzzle.Solved, 3.5f);
	}
	if (UEwigfelsQuestSubsystem* Quests = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
	{
		Quests->ReportEvent(Puzzle.Report, Puzzle.Target);
	}
}

void AEwigfelsMissionProp::UseRift(const FEwigfelsMissionProp& Def, APawn& User)
{
	const int32 Attempt = Step;
	const bool bFizzle = Attempt < Def.Fizzles;
	if (!bFizzle)
	{
		UEwigfelsSpellCasterComponent* Caster = User.FindComponentByClass<UEwigfelsSpellCasterComponent>();
		if (!Caster || Caster->CastFromWorld(Def.Spell) != EEwigfelsCastFailReason::None)
		{
			return; // gerade beschäftigt: der Riss bleibt offen
		}
	}
	Step = static_cast<uint8>(FMath::Min(Attempt + 1, 250));
	bDone = true;
	Trigger->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetWorldTimerManager().SetTimer(RiftTimer, this, &AEwigfelsMissionProp::HandleRecharged, bFizzle ? RiftFizzleSeconds : Def.Recharge, false);
	ForceNetUpdate();
	OnRep_State();
	AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	if (Director && Def.Says.IsValidIndex(Attempt))
	{
		Director->Say(Def.Says[Attempt], 3.5f);
	}
	UEwigfelsQuestSubsystem* Quests = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
	if (Quests && !Def.Target.IsEmpty())
	{
		Quests->ReportEvent(Def.Report, Def.Target);
	}
}

void AEwigfelsMissionProp::HandleRecharged()
{
	bDone = false;
	Trigger->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	ForceNetUpdate();
	OnRep_State();
}

void AEwigfelsMissionProp::TickRift(const FEwigfelsMissionProp& Def)
{
	if (bDone)
	{
		return;
	}
	// Ruhiges Atmen = die Kraft gehorcht. Hartes Flackern = sie wird versagen.
	const float T = GetWorld()->GetTimeSeconds();
	const float Pulse = Step < Def.Fizzles
		? (FMath::Sin(T * 23.f) + FMath::Sin(T * 37.f) > 0.3f ? 1.f : 0.25f)
		: 0.9f + 0.1f * FMath::Sin(T * 2.4f);
	Flame->SetRelativeScale3D(FVector(0.03f, 0.16f, 1.1f) * Pulse);
	Light->SetIntensity(700.f * Pulse);
}

void AEwigfelsMissionProp::HandleTimeUp()
{
	const FEwigfelsMissionPuzzle* Puzzle = GetPuzzle();
	const TArray<AEwigfelsMissionProp*> Peers = GetPeers();
	if (!Puzzle || !Peers.ContainsByPredicate([](const AEwigfelsMissionProp* P) { return !P->bDone; }))
	{
		return;
	}
	for (AEwigfelsMissionProp* Peer : Peers)
	{
		++Peer->Tries;
		Peer->SetLit(false);
	}
	if (AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld()))
	{
		Director->Say(Tries >= PuzzleTimedTries && !Puzzle->Hint.IsEmpty() ? Puzzle->Hint : Puzzle->Fail, 3.5f);
	}
}

void AEwigfelsMissionProp::TickBurnDown(const FEwigfelsMissionPuzzle& Puzzle)
{
	// Alle Flammen schrumpfen gemeinsam, gerechnet ab der ersten: daran sieht man die Restzeit
	float First = GetWorld()->GetTimeSeconds();
	bool bAll = true;
	for (const AEwigfelsMissionProp* Peer : GetPeers())
	{
		bAll &= Peer->bDone;
		First = Peer->bDone ? FMath::Min(First, Peer->LitAt) : First;
	}
	const float Left = bAll ? 1.f : FMath::Clamp(1.f - (GetWorld()->GetTimeSeconds() - First) / Puzzle.Seconds, 0.f, 1.f);
	Flame->SetRelativeScale3D(FVector(0.1f, 0.1f, 0.15f) * (bDone ? 0.35f + 0.65f * Left : 0.5f));
	Light->SetIntensity(bDone ? 450.f * (0.25f + 0.75f * Left) : 0.f);
}

void AEwigfelsMissionProp::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsRunes())
	{
		TickRunes(*GetDef());
		return;
	}
	if (IsRunner())
	{
		TickRunner(*GetDef());
		return;
	}
	if (IsRift())
	{
		TickRift(*GetDef());
		return;
	}
	if (!IsMoth())
	{
		if (const FEwigfelsMissionPuzzle* Puzzle = GetPuzzle())
		{
			TickBurnDown(*Puzzle);
		}
		return;
	}
	// Flatterflug um den aktuellen Platz (rein optisch, jede Maschine für sich)
	const float T = GetWorld()->GetTimeSeconds();
	const FVector Want = GetSpot() + FVector(FMath::Cos(T * 1.7f) * 55.f, FMath::Sin(T * 2.3f) * 55.f, FMath::Sin(T * 4.1f) * 16.f);
	const FVector Next = FMath::VInterpTo(GetActorLocation(), Want, DeltaSeconds, 2.2f);
	const FVector Dir = Next - GetActorLocation();
	const FRotator Heading = Dir.SizeSquared2D() > 0.05f ? FRotator(0.f, Dir.Rotation().Yaw, 0.f) : GetActorRotation();
	SetActorLocationAndRotation(Next, FMath::RInterpTo(GetActorRotation(), Heading, DeltaSeconds, 6.f));

	const float Flap = 20.f + 45.f * FMath::Sin(T * 26.f);
	WingL->SetRelativeLocationAndRotation(FVector(0.f, -0.8f, 1.f), FRotator(0.f, 0.f, Flap));
	WingR->SetRelativeLocationAndRotation(FVector(0.f, 0.8f, 1.f), FRotator(0.f, 0.f, -Flap));
}

FText AEwigfelsMissionProp::GetInteractPrompt_Implementation() const
{
	const FEwigfelsMissionProp* Def = GetDef();
	return Def && (!bDone || Def->Links.Num() > 0) && !IsRunes() ? Def->Prompt : FText::GetEmpty();
}

void AEwigfelsMissionProp::Interact_Implementation(APawn* InstigatorPawn)
{
	AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(InstigatorPawn);
	const FEwigfelsMissionProp* Def = GetDef();
	if (!Player || !Def || (bDone && Def->Links.Num() == 0))
	{
		return;
	}
	const APlayerController* PC = Cast<APlayerController>(Player->GetController());
	const ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	UEwigfelsRuneLockSubsystem* Runes = LP && Def->Strokes > 0 ? LP->GetSubsystem<UEwigfelsRuneLockSubsystem>() : nullptr;
	if (Runes)
	{
		Runes->OpenRune(static_cast<int32>(GetTypeHash(PropId.ToString())), Def->Strokes,
			[WeakThis = TWeakObjectPtr<AEwigfelsMissionProp>(this), WeakUser = TWeakObjectPtr<APawn>(InstigatorPawn)]()
			{
				if (WeakThis.IsValid() && WeakUser.IsValid())
				{
					WeakThis->Perform(WeakUser.Get());
				}
			});
		return;
	}
	Perform(InstigatorPawn);
}

void AEwigfelsMissionProp::Perform(APawn* User)
{
	AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(User);
	const FEwigfelsMissionProp* Def = GetDef();
	if (!Player || !Def || (bDone && Def->Links.Num() == 0))
	{
		return;
	}
	if (!IsMoth() && !IsRift())
	{
		// Schnippen, sofort beim eigenen Spieler sichtbar
		Player->PlayAnimMontage(Cast<UAnimMontage>(EwigfelsSpellVisuals::LoadIfExists(EwigfelsSpells::GestureMontagePath(TEXT("flick")))));
	}
	if (HasAuthority())
	{
		Use(User);
	}
	else if (UEwigfelsDialogueRunnerComponent* Runner = Player->GetDialogueRunner())
	{
		Runner->Server_UseProp(this);
	}
}

void AEwigfelsMissionProp::Use(APawn* User)
{
	const FEwigfelsMissionProp* Def = GetDef();
	const float Now = GetWorld()->GetTimeSeconds();
	if (!HasAuthority() || !Def || !User || (bDone && Def->Links.Num() == 0) || IsRunes() || Now - LastUseTime < 0.6f
		|| FVector::Dist(User->GetActorLocation(), GetActorLocation()) > PropReach)
	{
		return;
	}
	LastUseTime = Now;
	if (IsRift())
	{
		UseRift(*Def, *User);
		return;
	}
	if (const UEwigfelsAppearanceComponent* Look = User->FindComponentByClass<UEwigfelsAppearanceComponent>())
	{
		LitColor = Look->GetMagicColor();
	}
	if (const FEwigfelsMissionPuzzle* Puzzle = GetPuzzle())
	{
		UsePuzzle(*Def, *Puzzle);
		return;
	}
	const int32 Attempt = Step;
	++Step;
	bDone = Step >= Def->Steps;
	if (bDone)
	{
		Trigger->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	ForceNetUpdate();
	OnRep_State();

	if (AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld()))
	{
		if (Def->Says.IsValidIndex(Attempt))
		{
			Director->Say(Def->Says[Attempt], bDone ? 3.f : 2.2f);
		}
	}
	if (bDone)
	{
		if (UEwigfelsQuestSubsystem* Quests = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
		{
			Quests->ReportEvent(Def->Report, Def->Target);
		}
	}
}

void AEwigfelsMissionProp::TickRunner(const FEwigfelsMissionProp& Def)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (bDone)
	{
		// Leichtschein: im Bogen nach Hause, sanft absetzen
		const float A = FMath::Clamp((Now - CaughtTime) / RunnerHomeSeconds, 0.f, 1.f);
		const float Smooth = FMath::SmoothStep(0.f, 1.f, A);
		SetActorLocation(FMath::Lerp(CaughtAt, Def.Home, Smooth) + FVector(0.f, 0.f, 150.f * FMath::Sin(A * UE_PI)));
		Stand->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator(0.f, 360.f * Smooth, 6.f * FMath::Sin(A * UE_PI * 4.f) * (1.f - A)));
		Light->SetIntensity(500.f * FMath::Sin(A * UE_PI));
		if (A >= 1.f)
		{
			SetActorTickEnabled(false);
		}
		return;
	}
	// Runde durch alle Punkte; aus der Server-Uhr gerechnet, darum läuft er überall gleich
	float Length = 0.f;
	const int32 Num = Def.Spots.Num();
	for (int32 i = 0; i < Num; ++i)
	{
		Length += FVector::Dist(Def.Spots[i], Def.Spots[(i + 1) % Num]);
	}
	if (Length < 1.f)
	{
		return;
	}
	const AGameStateBase* GameState = GetWorld()->GetGameState();
	const double Clock = GameState ? GameState->GetServerWorldTimeSeconds() : static_cast<double>(Now);
	float Along = static_cast<float>(FMath::Fmod(Clock * Def.Speed, static_cast<double>(Length)));
	for (int32 i = 0; i < Num; ++i)
	{
		const FVector& From = Def.Spots[i];
		const FVector& To = Def.Spots[(i + 1) % Num];
		const float Leg = FVector::Dist(From, To);
		if (Along <= Leg && Leg > 0.f)
		{
			const FRotator Heading(0.f, (To - From).Rotation().Yaw, 0.f);
			const FVector Goal = FMath::Lerp(From, To, Along / Leg);
			SetActorLocationAndRotation(Now - ReleasedAt < RunnerReturnSeconds ? FMath::VInterpTo(GetActorLocation(), Goal, GetWorld()->GetDeltaSeconds(), 5.f) : Goal, FMath::RInterpTo(GetActorRotation(), Heading, GetWorld()->GetDeltaSeconds(), 7.f));
			break;
		}
		Along -= Leg;
	}
	const float Step01 = FMath::Fmod(Now * 2.6f, 1.f);
	Stand->SetRelativeLocationAndRotation(FVector(0.f, 0.f, 9.f * FMath::Sin(Step01 * UE_PI)),
		FRotator(4.f * FMath::Sin(Now * 2.6f * UE_TWO_PI), 0.f, 7.f * FMath::Sin(Now * 2.6f * UE_PI)));
}

void AEwigfelsMissionProp::TickRunes(const FEwigfelsMissionProp& Def)
{
	// Unten zeigt die Treppe die Folge vor, eine Rune nach der anderen; gelaufene bleiben hell
	const float Beat = FMath::Fmod(GetWorld()->GetTimeSeconds() / Def.Beat, Def.Spots.Num() + 2.f);
	for (int32 i = 0; i < PlateMats.Num(); ++i)
	{
		const bool bRight = Def.Spots.IsValidIndex(i);
		const bool bWalked = bRight && (bDone || i < Step);
		const float Show = bRight && Step == 0 && !bDone ? FMath::Clamp(1.f - FMath::Abs(Beat - i - 0.5f) * 1.6f, 0.f, 1.f) : 0.f;
		// Lügner: Jede falsche Platte zuckt zu ihrer eigenen Zeit rot auf
		const float Lie = Def.bFakes && !bRight && Step == 0 && !bDone
			? FMath::Clamp(1.f - FMath::Abs(FMath::Fmod(Beat + i * 1.7f, 5.f) - 2.5f) * 2.f, 0.f, 1.f) : 0.f;
		if (PlateMats[i])
		{
			PlateMats[i]->SetScalarParameterValue(TEXT("Glow"), bWalked ? 5.f : 0.15f + 6.f * Show + 3.f * Lie);
			if (Def.bFakes && !bRight)
			{
				PlateMats[i]->SetVectorParameterValue(TEXT("Color"), Lie > 0.f ? FLinearColor(1.f, 0.06f, 0.03f) : LitColor);
			}
		}
	}
	const float Now = GetWorld()->GetTimeSeconds();
	AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	if (!HasAuthority() || bDone || !Director || Now - LastUseTime < 0.3f)
	{
		return;
	}
	for (TActorIterator<AEwigfelsCharacter> It(GetWorld()); It; ++It)
	{
		if (!It->IsPlayerControlled())
		{
			continue;
		}
		const FVector Foot = It->GetActorLocation() - FVector(0.f, 0.f, It->GetSimpleCollisionHalfHeight());
		for (int32 i = 0; i < Plates.Num(); ++i)
		{
			const FVector At = Plates[i]->GetComponentLocation();
			if (i < Step || FVector::Dist2D(Foot, At) > 50.f || FMath::Abs(Foot.Z - At.Z) > 25.f)
			{
				continue;
			}
			LastUseTime = Now;
			if (i == Step)
			{
				++Step;
				bDone = Step >= Def.Spots.Num();
				Director->Say(Def.Says.IsValidIndex(Step) ? Def.Says[Step] : FText::GetEmpty(), 1.8f);
				EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), At, FRotator::ZeroRotator, LitColor, FVector(0.1f), FVector(0.9f), 0.4f, 2500.f, 600.f);
			}
			else
			{
				Step = 0;
				Director->Say(Def.Says.IsValidIndex(0) ? Def.Says[0] : FText::GetEmpty(), 3.f);
				Director->ReturnToStageStart();
			}
			ForceNetUpdate();
			if (UEwigfelsQuestSubsystem* Quests = bDone && GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
			{
				Quests->ReportEvent(Def.Report, Def.Target);
			}
			return;
		}
	}
}

void AEwigfelsMissionProp::OnRep_State()
{
	RefreshLook();
}

void AEwigfelsMissionProp::RefreshLook()
{
	const FEwigfelsMissionProp* Def = GetDef();
	if (!Def || IsRunes())
	{
		return;
	}
	const bool bAttempt = Step != ShownStep;
	ShownStep = Step;
	const FVector Spark = IsMoth() ? GetActorLocation() : GetActorLocation() + FVector(0.f, 0.f, Def->FlameHeight);
	if (bAttempt)
	{
		// Funke: klein beim Fehlversuch, groß beim Gelingen
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), Spark, FRotator::ZeroRotator, IsMoth() ? MothColor : LitColor,
			FVector(0.05f), FVector(bDone ? 1.1f : 0.25f), bDone ? 0.5f : 0.2f, bDone ? 9000.f : 1500.f, bDone ? 1200.f : 400.f);
	}
	if (IsRift())
	{
		if (!bHalo)
		{
			bHalo = true;
			EwigfelsSpellVisuals::ApplyGlow(Flame, RiftColor, 14.f);
			EwigfelsSpellVisuals::AddHalo(Flame, RiftColor, 190.f, 2.f);
			Light->SetLightColor(RiftColor);
		}
		Flame->SetVisibility(!bDone, true);
		if (bDone) { Light->SetIntensity(0.f); }
		if (bDone && !bShownDone)
		{
			if (UEwigfelsChatterSubsystem* Chatter = GetWorld()->GetSubsystem<UEwigfelsChatterSubsystem>())
			{
				Chatter->HeroSays(Step <= GetDef()->Fizzles ? TEXT("hero_fizzle") : TEXT("hero_rift"), true);
			}
		}
		bShownDone = bDone;
		return;
	}
	const FEwigfelsMissionPuzzle* Puzzle = GetPuzzle();
	if (!bDone)
	{
		if (Puzzle && IsRunner() && bShownDone)
		{
			// Losgerissen: zurück in die Runde
			ReleasedAt = GetWorld()->GetTimeSeconds();
			Light->SetIntensity(0.f);
			SetActorTickEnabled(true);
		}
		else if (Puzzle && !IsRunner())
		{
			// Aus, aber zu finden: eine schwache Glut bleibt
			Flame->SetVisibility(false, true); // samt Lichthof
			Flame->SetVisibility(true);
			Flame->SetRelativeScale3D(FVector(0.05f, 0.05f, 0.075f));
			EwigfelsSpellVisuals::ApplyGlow(Flame, EmberColor, 1.2f);
			Light->SetIntensity(0.f);
			SetActorTickEnabled(false);
		}
		bShownDone = false;
		return;
	}
	if (bShownDone)
	{
		return;
	}
	bShownDone = true;
	LitAt = GetWorld()->GetTimeSeconds();
	if (IsMoth())
	{
		// Gefangen: der Falter faltet sich zum Brief
		SetActorTickEnabled(false);
		SetActorHiddenInGame(true);
		return;
	}
	if (IsRunner())
	{
		CaughtAt = GetActorLocation();
		CaughtTime = GetWorld()->GetTimeSeconds();
		Light->SetRelativeLocation(FVector(0.f, 0.f, 90.f));
		Light->SetLightColor(LitColor);
		SetActorTickEnabled(true);
		return;
	}
	if (Def->Kind == TEXT("item"))
	{
		Stand->SetVisibility(false); // mitgenommen
		return;
	}
	Flame->SetVisibility(true, true);
	Flame->SetRelativeScale3D(FVector(0.1f, 0.1f, 0.15f));
	EwigfelsSpellVisuals::ApplyGlow(Flame, LitColor, 18.f);
	if (!bHalo)
	{
		bHalo = true;
		EwigfelsSpellVisuals::AddHalo(Flame, LitColor, 110.f, 3.f);
	}
	Light->SetLightColor(LitColor);
	Light->SetIntensity(450.f);
	if (Puzzle && Puzzle->Seconds > 0.f)
	{
		SetActorTickEnabled(true);
	}
}

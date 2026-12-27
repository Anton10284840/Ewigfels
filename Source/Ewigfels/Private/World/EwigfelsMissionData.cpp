// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMissionData.h"
#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace EwigfelsMissionJson
{
	using FObj = TSharedPtr<FJsonObject>;

	FVector Vec(const TSharedPtr<FJsonValue>& Value, const FVector& Default = FVector::ZeroVector)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		return Value.IsValid() && Value->TryGetArray(A) && A->Num() == 3
			? FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()) : Default;
	}

	FVector Vec(const FObj& O, const TCHAR* Field, const FVector& Default = FVector::ZeroVector)
	{
		return Vec(O->TryGetField(Field), Default);
	}

	TArray<FVector> VecList(const FObj& O, const TCHAR* Field)
	{
		TArray<FVector> Out;
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (O->TryGetArrayField(Field, A))
		{
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				Out.Add(Vec(V));
			}
		}
		return Out;
	}

	float Num(const FObj& O, const TCHAR* Field, float Default)
	{
		double N = Default;
		O->TryGetNumberField(Field, N);
		return static_cast<float>(N);
	}

	bool Flag(const FObj& O, const TCHAR* Field, bool bDefault)
	{
		bool B = bDefault;
		O->TryGetBoolField(Field, B);
		return B;
	}

	FString Str(const FObj& O, const TCHAR* Field, const TCHAR* Default = TEXT(""))
	{
		FString S;
		return O->TryGetStringField(Field, S) ? S : FString(Default);
	}

	FName Name(const FObj& O, const TCHAR* Field, const TCHAR* Default = TEXT(""))
	{
		const FString S = Str(O, Field, Default);
		return S.IsEmpty() ? NAME_None : FName(*S);
	}

	FSoftObjectPath Asset(const FObj& O, const TCHAR* Field)
	{
		const FString S = Str(O, Field);
		return S.IsEmpty() ? FSoftObjectPath() : FSoftObjectPath(S);
	}

	FLinearColor Color(const FObj& O, const FLinearColor& Default)
	{
		const FString S = Str(O, TEXT("color"));
		return S.IsEmpty() ? Default : FLinearColor(FColor::FromHex(S));
	}

	TArray<FName> Stages(const FObj& O)
	{
		TArray<FString> S;
		O->TryGetStringArrayField(TEXT("stages"), S);
		TArray<FName> Out;
		for (const FString& X : S)
		{
			Out.Add(FName(*X));
		}
		return Out;
	}

	TArray<FText> Texts(const FObj& O, const TCHAR* Field)
	{
		TArray<FText> Out;
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (O->TryGetArrayField(Field, A))
		{
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				Out.Add(EwigfelsLanguage::TextFromJson(V));
			}
		}
		return Out;
	}

	/** Jeden Eintrag einer Liste lesen; ein Eintrag, der kein Objekt ist, ist ein Fehler. */
	bool Each(const FObj& Root, const TCHAR* Field, FString& OutError, TFunctionRef<void(const FObj&)> Read)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!Root->TryGetArrayField(Field, A))
		{
			return true;
		}
		for (const TSharedPtr<FJsonValue>& V : *A)
		{
			const FObj* O = nullptr;
			if (!V->TryGetObject(O))
			{
				OutError = FString::Printf(TEXT("%s: Eintrag ist kein Objekt"), Field);
				return false;
			}
			Read(*O);
		}
		return true;
	}
}

FEwigfelsMissionNpc FEwigfelsMissionNpc::Parse(const TSharedPtr<FJsonObject>& O, FString& OutError)
{
	namespace Read = EwigfelsMissionJson; // die Felder heißen teils wie die Leser
	FEwigfelsMissionNpc N;
	N.Id = Read::Name(O, TEXT("id"));
	N.Name = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("name")));
	N.Dialogue = Read::Name(O, TEXT("dialogue"));
	N.After = Read::Name(O, TEXT("after"));
	N.Location = Read::Vec(O, TEXT("loc"));
	N.Yaw = Read::Num(O, TEXT("yaw"), 0.f);
	N.bGround = Read::Flag(O, TEXT("ground"), false);
	N.Height = FMath::Clamp(Read::Num(O, TEXT("height"), 1.f), 0.4f, 1.3f);
	N.WalkSpeed = Read::Num(O, TEXT("walk_speed"), N.WalkSpeed);
	N.Path = Read::VecList(O, TEXT("path"));
	N.bLoop = Read::Flag(O, TEXT("loop"), false);
	Read::Each(O, TEXT("routine"), OutError, [&N](const Read::FObj& Entry)
	{
		FEwigfelsNpcTask& Task = N.Routine.AddDefaulted_GetRef();
		Task.Activity = Read::Name(Entry, TEXT("do"));
		Task.Path = Read::VecList(Entry, TEXT("path"));
		Task.bTurn = Entry->HasField(TEXT("yaw"));
		Task.Yaw = Read::Num(Entry, TEXT("yaw"), 0.f);
		const TArray<TSharedPtr<FJsonValue>>* Seconds = nullptr;
		if (Entry->TryGetArrayField(TEXT("seconds"), Seconds) && Seconds->Num() == 2)
		{
			Task.SecondsMin = static_cast<float>((*Seconds)[0]->AsNumber());
			Task.SecondsMax = static_cast<float>((*Seconds)[1]->AsNumber());
		}
		Task.Time = Read::Name(Entry, TEXT("time"));
		Task.With = Read::Name(Entry, TEXT("with"));
		Task.Scene = Read::Name(Entry, TEXT("scene"));
	});
	N.Role = Read::Name(O, TEXT("role"));
	N.Voice = Read::Name(O, TEXT("voice"));
	N.Mesh = Read::Asset(O, TEXT("mesh"));
	N.Motion = Read::Name(O, TEXT("motion"));
	N.Stages = Read::Stages(O);
	N.If = Read::Str(O, TEXT("if"));
	const Read::FObj* Look = nullptr;
	if (O->TryGetObjectField(TEXT("look"), Look))
	{
		N.BodyType = Read::Name(*Look, TEXT("body"));
		N.Face = Read::Name(*Look, TEXT("face"));
		N.Hair = Read::Name(*Look, TEXT("hair"));
		N.Beard = Read::Name(*Look, TEXT("beard"));
		N.HairColor = Read::Str(*Look, TEXT("hair_color"));
		N.SkinColor = Read::Str(*Look, TEXT("skin_color"));
		Read::Each(*Look, TEXT("outfit"), OutError, [&N](const Read::FObj& Piece)
		{
			N.Outfit.Add(Read::Name(Piece, TEXT("slot")), TPair<FName, FString>(Read::Name(Piece, TEXT("item")), Read::Str(Piece, TEXT("color"))));
		});
	}
	return N;
}

bool FEwigfelsMissionDef::Parse(const FString& JsonText, FEwigfelsMissionDef& Out, FString& OutError)
{
	using namespace EwigfelsMissionJson;
	Out = FEwigfelsMissionDef();
	FObj Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		OutError = TEXT("kein gueltiges JSON: ") + Reader->GetErrorMessage();
		return false;
	}
	Out.QuestId = Name(Root, TEXT("quest"));
	Out.Map = Str(Root, TEXT("map"));
	Out.DialoguePath = Str(Root, TEXT("dialogue_path"), TEXT("/Game/Data/Dialogues/Akt1"));
	if (Out.QuestId.IsNone())
	{
		OutError = TEXT("'quest' fehlt");
		return false;
	}

	bool bOk = Each(Root, TEXT("scenery"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionPart& P = Out.Scenery.AddDefaulted_GetRef();
		P.Shape = Name(O, TEXT("shape"), TEXT("cube"));
		P.Mesh = Asset(O, TEXT("mesh"));
		P.Material = Asset(O, TEXT("material"));
		P.Color = Color(O, P.Color);
		P.Glow = Num(O, TEXT("glow"), 0.f);
		const FVector Rot = Vec(O, TEXT("rot")); // Pitch, Yaw, Roll
		P.Transform = FTransform(FRotator(Rot.X, Rot.Y, Rot.Z), Vec(O, TEXT("loc")), Vec(O, TEXT("scale"), FVector::OneVector));
		P.bCollision = Flag(O, TEXT("collision"), true);
		P.bShadow = Flag(O, TEXT("shadow"), true);
		P.Circle = Vec(O, TEXT("circle"));
		P.Phase = Num(O, TEXT("phase"), 0.f);
		P.Bob = Num(O, TEXT("bob"), 0.f);
		P.Spin = Num(O, TEXT("spin"), 0.f);
		P.Stages = EwigfelsMissionJson::Stages(O);
		P.If = Str(O, TEXT("if"));
	});
	bOk = bOk && Each(Root, TEXT("lights"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionLight& L = Out.Lights.AddDefaulted_GetRef();
		L.Location = Vec(O, TEXT("loc"));
		L.Color = Color(O, L.Color);
		L.Lumens = Num(O, TEXT("lumens"), L.Lumens);
		L.Radius = Num(O, TEXT("radius"), L.Radius);
		const FVector Rot = Vec(O, TEXT("rot")); // Pitch, Yaw, Roll
		L.Rotation = FRotator(Rot.X, Rot.Y, Rot.Z);
		L.Cone = Num(O, TEXT("cone"), 0.f);
		L.bShadow = Flag(O, TEXT("shadow"), false);
		L.Haze = Num(O, TEXT("haze"), L.Haze);
		L.Stages = EwigfelsMissionJson::Stages(O);
		L.If = Str(O, TEXT("if"));
	});
	bOk = bOk && Each(Root, TEXT("npcs"), OutError, [&Out, &OutError](const FObj& O)
	{
		Out.Npcs.Add(FEwigfelsMissionNpc::Parse(O, OutError));
	});
	bOk = bOk && Each(Root, TEXT("puzzles"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionPuzzle& P = Out.Puzzles.AddDefaulted_GetRef();
		P.Id = Name(O, TEXT("id"));
		P.Report = Name(O, TEXT("report"), TEXT("interact"));
		P.Target = Str(O, TEXT("target"));
		P.Seconds = Num(O, TEXT("seconds"), 0.f);
		P.Fail = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("fail")));
		P.Solved = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("solved")));
		P.Hint = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("hint")));
	});
	bOk = bOk && Each(Root, TEXT("props"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionProp& P = Out.Props.AddDefaulted_GetRef();
		P.Id = Name(O, TEXT("id"));
		P.Kind = Name(O, TEXT("kind"), TEXT("lantern"));
		P.Report = Name(O, TEXT("report"), TEXT("interact"));
		P.Target = Str(O, TEXT("target"));
		P.Marker = Name(O, TEXT("marker"));
		P.Prompt = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("prompt")));
		P.Spots = VecList(O, TEXT("spots"));
		P.Wrong = VecList(O, TEXT("wrong"));
		TArray<FString> PlateMeshes;
		O->TryGetStringArrayField(TEXT("plates"), PlateMeshes);
		for (const FString& PlateMesh : PlateMeshes)
		{
			P.PlateMeshes.Add(FSoftObjectPath(PlateMesh));
		}
		P.Strokes = FMath::RoundToInt(Num(O, TEXT("strokes"), 0.f));
		P.Yaw = Num(O, TEXT("yaw"), 0.f);
		P.Speed = Num(O, TEXT("speed"), P.Speed);
		P.Home = Vec(O, TEXT("home"));
		P.Steps = FMath::Max(1, FMath::RoundToInt(Num(O, TEXT("steps"), 1.f)));
		P.Says = Texts(O, TEXT("says"));
		P.bGround = Flag(O, TEXT("ground"), false);
		P.Mesh = Asset(O, TEXT("mesh"));
		P.FlameHeight = Num(O, TEXT("flame_height"), 0.f);
		P.After = Name(O, TEXT("after"));
		P.Puzzle = Name(O, TEXT("puzzle"));
		TArray<FString> Links;
		O->TryGetStringArrayField(TEXT("links"), Links);
		for (const FString& Link : Links)
		{
			P.Links.Add(FName(*Link));
		}
		P.bLit = Flag(O, TEXT("lit"), false);
		P.Spell = Name(O, TEXT("spell"));
		P.Recharge = FMath::Max(1.f, Num(O, TEXT("recharge"), P.Recharge));
		P.Fizzles = FMath::RoundToInt(Num(O, TEXT("fizzles"), 0.f));
		P.Beat = FMath::Max(0.2f, Num(O, TEXT("beat"), P.Beat));
		P.bFakes = Flag(O, TEXT("fakes"), false);
		P.Stages = EwigfelsMissionJson::Stages(O);
		P.If = Str(O, TEXT("if"));
	});
	bOk = bOk && Each(Root, TEXT("zones"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionZone& Z = Out.Zones.AddDefaulted_GetRef();
		Z.Target = Str(O, TEXT("target"));
		Z.Location = Vec(O, TEXT("loc"));
		Z.Radius = Num(O, TEXT("radius"), Z.Radius);
		Z.After = Name(O, TEXT("after"));
		Z.Stages = EwigfelsMissionJson::Stages(O);
		Z.If = Str(O, TEXT("if"));
	});
	bOk = bOk && Each(Root, TEXT("enemies"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionEnemy& E = Out.Enemies.AddDefaulted_GetRef();
		E.Creature = Name(O, TEXT("creature"));
		E.Location = Vec(O, TEXT("loc"));
		E.Wave = FMath::RoundToInt(Num(O, TEXT("wave"), 0.f));
		E.After = Name(O, TEXT("after"));
		E.Until = Name(O, TEXT("until"));
		E.Respawn = Num(O, TEXT("respawn"), E.Respawn);
		E.Ward = Str(O, TEXT("ward"));
		E.Stages = EwigfelsMissionJson::Stages(O);
		E.If = Str(O, TEXT("if"));
	});
	bOk = bOk && Each(Root, TEXT("stages"), OutError, [&Out](const FObj& O)
	{
		FEwigfelsMissionStage S;
		S.bHasSpawn = O->HasField(TEXT("spawn"));
		S.Spawn = Vec(O, TEXT("spawn"));
		S.SpawnYaw = Num(O, TEXT("yaw"), 0.f);
		S.bGround = Flag(O, TEXT("ground"), false);
		S.bCheckpoint = Flag(O, TEXT("checkpoint"), false);
		S.Figure = Name(O, TEXT("figure"));
		S.bMagic = Flag(O, TEXT("magic"), true);
		S.Delay = Num(O, TEXT("delay"), 0.f);
		S.Fog = Num(O, TEXT("fog"), 1.f);
		S.Hour = Num(O, TEXT("hour"), -1.f);
		S.RescueZ = Num(O, TEXT("rescue_z"), S.RescueZ);
		S.Say = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("say")));
		Out.Stages.Add(Name(O, TEXT("id")), S);
	});
	if (!bOk || !OutError.IsEmpty())
	{
		return false;
	}
	Out.RewardLines = Texts(Root, TEXT("reward_lines"));

	for (FEwigfelsMissionProp& P : Out.Props)
	{
		if (P.Id.IsNone() || P.Spots.Num() == 0)
		{
			OutError = FString::Printf(TEXT("props: '%s' braucht id und spots"), *P.Id.ToString());
			return false;
		}
		if (P.Puzzle.IsNone())
		{
			continue;
		}
		const FEwigfelsMissionPuzzle* Puzzle = Out.FindPuzzle(P.Puzzle);
		if (!Puzzle)
		{
			OutError = FString::Printf(TEXT("props: '%s' verweist auf unbekannten Verbund '%s'"), *P.Id.ToString(), *P.Puzzle.ToString());
			return false;
		}
		P.Report = Puzzle->Report;
		P.Target = Puzzle->Target;
	}
	for (const FEwigfelsMissionNpc& N : Out.Npcs)
	{
		if (N.Id.IsNone())
		{
			OutError = TEXT("npcs: Eintrag ohne id");
			return false;
		}
	}
	return true;
}

const FEwigfelsMissionDef* FEwigfelsMissionDef::Find(FName QuestId)
{
	static TMap<FName, FEwigfelsMissionDef>& Missions = *new TMap<FName, FEwigfelsMissionDef>(); // lebt bis Programmende (FText)
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		const FString Dir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("World"), TEXT("Missionen"));
		TArray<FString> Files;
		IFileManager::Get().FindFiles(Files, *FPaths::Combine(Dir, TEXT("*.json")), true, false);
		for (const FString& File : Files)
		{
			FString Text;
			FString Error;
			FEwigfelsMissionDef Def;
			if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(Dir, File)) || !Parse(Text, Def, Error))
			{
				UE_LOG(LogEwigfels, Error, TEXT("Mission: %s: %s"), *File, *Error);
				continue;
			}
			const FName Id = Def.QuestId;
			Missions.Add(Id, MoveTemp(Def));
		}
		UE_LOG(LogEwigfels, Log, TEXT("Mission: %d Missions-Welten geladen"), Missions.Num());
	}
	return Missions.Find(QuestId);
}

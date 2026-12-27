// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsCreatureTypes.h"
#include "EwigfelsLanguage.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "Ewigfels.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	FText ReadCreatureLocText(const TSharedPtr<FJsonObject>& Obj, const FString& Field)
	{
		return Obj.IsValid() ? EwigfelsLanguage::TextFromJson(Obj->TryGetField(Field)) : FText::GetEmpty();
	}

	float CreatureNum(const TSharedPtr<FJsonObject>& Obj, const FString& Field, float Default)
	{
		double V = 0.0;
		return Obj->TryGetNumberField(Field, V) ? static_cast<float>(V) : Default;
	}

	void CreatureColor(const TSharedPtr<FJsonObject>& Obj, const FString& Field, FLinearColor& Out, const FString& Where, TArray<FString>& Errors)
	{
		FString Hex;
		if (Obj->TryGetStringField(Field, Hex) && !EwigfelsSpells::ParseHexColor(Hex, Out))
		{
			Errors.Add(FString::Printf(TEXT("%s.%s: '%s' ist kein #RRGGBB"), *Where, *Field, *Hex));
		}
	}

	/** Pfade in anim_sets sind relativ zu "path"; "Idle" → <path>/Idle.Idle. Mit "/" am Anfang: ganzer Pfad. */
	FEwigfelsAnimSet ParseAnimSet(const TSharedPtr<FJsonObject>& Obj, const FString& Where, TArray<FString>& Errors)
	{
		FEwigfelsAnimSet Set;
		FString Base;
		Obj->TryGetStringField(TEXT("path"), Base);
		auto ToPath = [&Base](const FString& Name)
		{
			const FString Full = Name.StartsWith(TEXT("/")) ? Name : Base / Name;
			return FSoftObjectPath(Full + TEXT(".") + FPaths::GetBaseFilename(Full));
		};
		auto Read = [&](const TCHAR* Field, FSoftObjectPath& Out)
		{
			FString Name;
			if (Obj->TryGetStringField(Field, Name)) { Out = ToPath(Name); }
		};
		Read(TEXT("idle"), Set.Idle);
		Read(TEXT("fwd"), Set.Fwd);
		Read(TEXT("run"), Set.Run);
		Read(TEXT("bwd"), Set.Bwd);
		Read(TEXT("left"), Set.Left);
		Read(TEXT("right"), Set.Right);
		Read(TEXT("air"), Set.Air);
		Read(TEXT("stun"), Set.Stun);
		Read(TEXT("get_up"), Set.GetUp);
		FString Physics;
		if (Obj->TryGetStringField(TEXT("physics"), Physics)) { Set.Physics = FSoftObjectPath(Physics); }
		Set.ClipSpeed = FMath::Max(50.f, CreatureNum(Obj, TEXT("clip_speed"), Set.ClipSpeed));
		Set.RunSpeed = CreatureNum(Obj, TEXT("run_speed"), 0.f);
		Obj->TryGetBoolField(TEXT("speed_per_height"), Set.bSpeedPerHeight);
		TArray<FString> Hits;
		Obj->TryGetStringArrayField(TEXT("hit"), Hits);
		if (Hits.Num() != 0 && Hits.Num() != 4)
		{
			Errors.Add(Where + TEXT(".hit: braucht genau 4 Clips (vorn, hinten, links, rechts)"));
			Hits.Reset();
		}
		for (const FString& Hit : Hits) { Set.Hit.Add(ToPath(Hit)); }
		TArray<FString> Breaks;
		Obj->TryGetStringArrayField(TEXT("breaks"), Breaks);
		for (const FString& Break : Breaks) { Set.Breaks.Add(ToPath(Break)); }
		auto ReadCasts = [&](const TCHAR* Field, TArray<FEwigfelsCastClip>& Out)
		{
			const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
			if (!Obj->TryGetArrayField(Field, List)) { return; }
			for (const TSharedPtr<FJsonValue>& Value : *List)
			{
				const TSharedPtr<FJsonObject>* Entry = nullptr;
				FString Name;
				if (Value->TryGetObject(Entry) && (*Entry)->TryGetStringField(TEXT("clip"), Name))
				{
					FEwigfelsCastClip& Clip = Out.AddDefaulted_GetRef();
					Clip.Clip = ToPath(Name);
					Clip.Release = FMath::Max(0.02f, CreatureNum(*Entry, TEXT("release"), Clip.Release));
				}
			}
		};
		ReadCasts(TEXT("cast"), Set.Cast);
		ReadCasts(TEXT("cast_two"), Set.CastTwo);
		return Set;
	}

	void ReadSummon(const TSharedPtr<FJsonObject>& Obj, const FString& Field, FEwigfelsSummon& Out, const FString& Where, TArray<FString>& Errors)
	{
		const TSharedPtr<FJsonObject>* Entry = nullptr;
		if (!Obj->TryGetObjectField(Field, Entry))
		{
			return;
		}
		FString Id;
		if (!(*Entry)->TryGetStringField(TEXT("creature"), Id) || Id.IsEmpty())
		{
			Errors.Add(FString::Printf(TEXT("%s.%s: creature fehlt"), *Where, *Field));
			return;
		}
		Out.Creature = FName(*Id);
		Out.Count = FMath::Clamp(FMath::RoundToInt32(CreatureNum(*Entry, TEXT("count"), 1.f)), 1, 8);
		(*Entry)->TryGetBoolField(TEXT("bound"), Out.bBound);
	}

	void ReadPhases(const TSharedPtr<FJsonObject>& Obj, FEwigfelsCreatureDef& Def, const FString& Where, TArray<FString>& Errors)
	{
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (!Obj->TryGetArrayField(TEXT("phases"), List))
		{
			return;
		}
		for (int32 i = 0; i < List->Num(); ++i)
		{
			const FString At = FString::Printf(TEXT("%s.phases[%d]"), *Where, i);
			const TSharedPtr<FJsonObject>* Entry = nullptr;
			if (!(*List)[i]->TryGetObject(Entry))
			{
				Errors.Add(At + TEXT(": muss ein Objekt sein"));
				continue;
			}
			FEwigfelsBossPhase Phase;
			Phase.At = CreatureNum(*Entry, TEXT("at"), 0.f);
			if (Phase.At <= 0.f || Phase.At > 1.f || (Def.Phases.Num() > 0 && Phase.At >= Def.Phases.Last().At))
			{
				Errors.Add(At + TEXT(": at muss zwischen 0 und 1 liegen und kleiner als in der Phase davor sein"));
				continue;
			}
			Phase.Name = ReadCreatureLocText(*Entry, TEXT("name"));
			TArray<FString> Spells;
			(*Entry)->TryGetStringArrayField(TEXT("spells"), Spells);
			for (const FString& Id : Spells) { Phase.Spells.Add(FName(*Id)); }
			Phase.SpeedMultiplier = FMath::Clamp(CreatureNum(*Entry, TEXT("speed_mult"), 1.f), 0.1f, 3.f);
			Phase.Invulnerable = FMath::Clamp(CreatureNum(*Entry, TEXT("invulnerable"), Phase.Invulnerable), 0.f, 10.f);
			FString Ward;
			if ((*Entry)->TryGetStringField(TEXT("ward"), Ward) && !EwigfelsSpells::ParseCategory(Ward, Phase.Ward))
			{
				Errors.Add(FString::Printf(TEXT("%s: unbekannter ward '%s'"), *At, *Ward));
			}
			ReadSummon(*Entry, TEXT("summon"), Phase.Summon, At, Errors);
			Def.Phases.Add(MoveTemp(Phase));
		}
	}

	FString CreatureDir()
	{
		return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("Creatures"));
	}
}

bool EwigfelsCreatures::ParseCreatureFile(const FString& JsonText, const FString& SourceName, TArray<FEwigfelsCreatureDef>& Out, TArray<FString>& OutErrors)
{
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		OutErrors.Add(FString::Printf(TEXT("%s: kein gueltiges JSON: %s"), *SourceName, *Reader->GetErrorMessage()));
		return false;
	}
	TMap<FString, FEwigfelsAnimSet> AnimSets;
	const TSharedPtr<FJsonObject>* SetsObj = nullptr;
	if (Root->TryGetObjectField(TEXT("anim_sets"), SetsObj))
	{
		for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : (*SetsObj)->Values)
		{
			const TSharedPtr<FJsonObject>* SetObj = nullptr;
			if (Pair.Value->TryGetObject(SetObj))
			{
				AnimSets.Add(FString(*Pair.Key), ParseAnimSet(*SetObj, SourceName + TEXT(": anim_sets.") + FString(*Pair.Key), OutErrors));
			}
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (!Root->TryGetArrayField(TEXT("creatures"), Arr) || !Arr)
	{
		return true;
	}
	for (int32 i = 0; i < Arr->Num(); ++i)
	{
		const FString Where = FString::Printf(TEXT("%s: creatures[%d]"), *SourceName, i);
		const TSharedPtr<FJsonObject>* ObjPtr = nullptr;
		if (!(*Arr)[i]->TryGetObject(ObjPtr) || !ObjPtr)
		{
			OutErrors.Add(Where + TEXT(": muss ein Objekt sein"));
			continue;
		}
		const TSharedPtr<FJsonObject>& C = *ObjPtr;
		FEwigfelsCreatureDef Def;
		FString S;
		if (!C->TryGetStringField(TEXT("id"), S) || S.IsEmpty())
		{
			OutErrors.Add(Where + TEXT(": id fehlt"));
			continue;
		}
		Def.Id = FName(*S);
		Def.Name = ReadCreatureLocText(C, TEXT("name"));
		if (Def.Name.IsEmpty())
		{
			Def.Name = FText::FromName(Def.Id);
		}
		if (C->TryGetStringField(TEXT("faction"), S)) { Def.Faction = FName(*S); }
		if (C->TryGetStringField(TEXT("behavior"), S))
		{
			if (S == TEXT("melee"))       { Def.Behavior = EEwigfelsCreatureBehavior::Melee; }
			else if (S == TEXT("ranged")) { Def.Behavior = EEwigfelsCreatureBehavior::Ranged; }
			else if (S == TEXT("dummy"))  { Def.Behavior = EEwigfelsCreatureBehavior::Dummy; }
			else { OutErrors.Add(FString::Printf(TEXT("%s: unbekanntes behavior '%s'"), *Where, *S)); }
		}
		Def.Health = FMath::Max(1.f, CreatureNum(C, TEXT("health"), Def.Health));
		Def.WalkSpeed = CreatureNum(C, TEXT("walk_speed"), Def.WalkSpeed);
		Def.RunSpeed = CreatureNum(C, TEXT("run_speed"), Def.RunSpeed);
		Def.AggroRadius = CreatureNum(C, TEXT("aggro_radius"), Def.AggroRadius);
		Def.AttackRange = CreatureNum(C, TEXT("attack_range"), Def.AttackRange);
		Def.PreferredRange = CreatureNum(C, TEXT("preferred_range"), Def.PreferredRange);
		Def.FleeRange = CreatureNum(C, TEXT("flee_range"), Def.FleeRange);
		Def.StaggerThreshold = CreatureNum(C, TEXT("stagger_threshold"), Def.StaggerThreshold);
		C->TryGetBoolField(TEXT("guard"), Def.bGuard);
		C->TryGetBoolField(TEXT("animal"), Def.bAnimal);
		Def.GuardRestore = FMath::Max(1.f, CreatureNum(C, TEXT("guard_restore"), Def.GuardRestore));
		if (C->TryGetStringField(TEXT("ward"), S) && !EwigfelsSpells::ParseCategory(S, Def.Ward))
		{
			OutErrors.Add(FString::Printf(TEXT("%s: unbekannter ward '%s'"), *Where, *S));
		}
		ReadPhases(C, Def, Where, OutErrors);
		ReadSummon(C, TEXT("on_death_spawn"), Def.OnDeathSpawn, Where, OutErrors);
		const TSharedPtr<FJsonObject>* Surrender = nullptr;
		if (C->TryGetObjectField(TEXT("surrender"), Surrender))
		{
			Def.Surrender.At = FMath::Clamp(CreatureNum(*Surrender, TEXT("at"), 0.f), 0.f, 0.9f);
			Def.Surrender.Chance = FMath::Clamp(CreatureNum(*Surrender, TEXT("chance"), 1.f), 0.f, 1.f);
			(*Surrender)->TryGetBoolField(TEXT("stay"), Def.Surrender.bStay);
			Def.Surrender.Text = ReadCreatureLocText(*Surrender, TEXT("text"));
		}
		TArray<FString> Spells;
		C->TryGetStringArrayField(TEXT("spells"), Spells);
		FString Master;
		C->TryGetStringField(TEXT("master_spell"), Master);
		Def.MasterSpell = FName(*Master);
		for (const FString& Sp : Spells)
		{
			Def.Spells.Add(FName(*Sp));
		}
		const TSharedPtr<FJsonObject>* Mult = nullptr;
		if (C->TryGetObjectField(TEXT("element_mult"), Mult) && Mult)
		{
			for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : (*Mult)->Values)
			{
				double V = 1.0;
				if (Pair.Value->TryGetNumber(V))
				{
					Def.ElementMultipliers.Add(FName(*Pair.Key), static_cast<float>(V));
				}
			}
		}
		const TSharedPtr<FJsonObject>* Look = nullptr;
		if (C->TryGetObjectField(TEXT("look"), Look) && Look)
		{
			CreatureColor(*Look, TEXT("body"), Def.Look.Body, Where, OutErrors);
			CreatureColor(*Look, TEXT("accent"), Def.Look.Accent, Where, OutErrors);
			CreatureColor(*Look, TEXT("eyes"), Def.Look.Eyes, Where, OutErrors);
			Def.Look.Height = FMath::Clamp(CreatureNum(*Look, TEXT("height"), 1.f), 0.4f, 3.f);
			bool bHood = true;
			if ((*Look)->TryGetBoolField(TEXT("hood"), bHood)) { Def.Look.bHood = bHood; }
			if ((*Look)->TryGetStringField(TEXT("mesh"), S)) { Def.Look.Mesh = FSoftObjectPath(S); }
			if ((*Look)->TryGetStringField(TEXT("static_mesh"), S)) { Def.Look.StaticMesh = FSoftObjectPath(S); }
			if ((*Look)->TryGetStringField(TEXT("body_mesh"), S)) { Def.Look.BodyMesh = FSoftObjectPath(S); }
			if ((*Look)->TryGetStringField(TEXT("motion"), S)) { Def.Look.Motion = FName(*S); }
			if ((*Look)->TryGetStringField(TEXT("shield_mesh"), S)) { Def.Look.ShieldMesh = FSoftObjectPath(S); }
			if ((*Look)->TryGetStringField(TEXT("anim_set"), S))
			{
				if (const FEwigfelsAnimSet* Set = AnimSets.Find(S)) { Def.AnimSet = *Set; }
				else { OutErrors.Add(FString::Printf(TEXT("%s: anim_set '%s' fehlt"), *Where, *S)); }
			}
			if ((*Look)->TryGetStringField(TEXT("anim_class"), S)) { Def.Look.AnimClass = FSoftClassPath(S); }
		}
		Out.Add(MoveTemp(Def));
	}
	return true;
}

void UEwigfelsCreatureSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	ReloadDefinitions();
}

int32 UEwigfelsCreatureSubsystem::ReloadDefinitions()
{
	Creatures.Reset();
	LoadErrors.Reset();
	TArray<FString> Files;
	IFileManager::Get().FindFilesRecursive(Files, *CreatureDir(), TEXT("*.json"), true, false);
	Files.Sort();
	for (const FString& File : Files)
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *File))
		{
			continue;
		}
		TArray<FEwigfelsCreatureDef> Defs;
		EwigfelsCreatures::ParseCreatureFile(Text, FPaths::GetCleanFilename(File), Defs, LoadErrors);
		for (FEwigfelsCreatureDef& Def : Defs)
		{
			Creatures.Add(Def.Id, MoveTemp(Def));
		}
	}
	for (const FString& Error : LoadErrors)
	{
		UE_LOG(LogEwigfels, Error, TEXT("Kreaturen: %s"), *Error);
	}
	UE_LOG(LogEwigfels, Log, TEXT("Kreaturen: %d Typen geladen"), Creatures.Num());
	return Creatures.Num();
}

TArray<FName> UEwigfelsCreatureSubsystem::GetAllCreatureIds() const
{
	TArray<FName> Ids;
	Creatures.GetKeys(Ids);
	Ids.Sort(FNameLexicalLess());
	return Ids;
}

namespace
{
	FAutoConsoleCommandWithWorld GCreaturesList(
		TEXT("Ewigfels.Creatures.List"),
		TEXT("Listet alle Gegnertypen."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
			if (const UEwigfelsCreatureSubsystem* Sub = GI ? GI->GetSubsystem<UEwigfelsCreatureSubsystem>() : nullptr)
			{
				for (const FName Id : Sub->GetAllCreatureIds())
				{
					const FEwigfelsCreatureDef* Def = Sub->FindCreature(Id);
					UE_LOG(LogEwigfels, Display, TEXT("%-16s HP %4.0f  %s"), *Id.ToString(), Def->Health, *Def->Name.ToString());
				}
			}
		}));
}

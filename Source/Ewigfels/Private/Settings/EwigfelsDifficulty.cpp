// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Settings/EwigfelsDifficulty.h"
#include "Ewigfels.h"
#include "Settings/EwigfelsSettings.h"
#include "Dom/JsonObject.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static TAutoConsoleVariable<int32> CVarDifficulty(TEXT("Ewigfels.Schwierigkeit"), -1,
	TEXT("Stufe zum Testen erzwingen: 0 Geschichte, 1 Normal, 2 Schwer, 3 Meister. -1 = Einstellung."));

bool FEwigfelsDifficulty::Parse(const FString& Json, TArray<FEwigfelsDifficulty>& Out, FString& OutError)
{
	Out.Reset();
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* Levels = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid() || !Root->TryGetArrayField(TEXT("levels"), Levels))
	{
		OutError = TEXT("kein lesbares JSON mit \"levels\"");
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Levels)
	{
		const TSharedPtr<FJsonObject>* Entry = nullptr;
		FString Name;
		if (!Value->TryGetObject(Entry) || !(*Entry)->TryGetStringField(TEXT("id"), Name))
		{
			OutError = TEXT("Stufe ohne id");
			return false;
		}
		FEwigfelsDifficulty& D = Out.AddDefaulted_GetRef();
		D.Id = FName(*Name);
		auto Read = [Entry](const TCHAR* Field, float& Target)
		{
			double Number = 0.0;
			if ((*Entry)->TryGetNumberField(Field, Number)) { Target = FMath::Clamp(static_cast<float>(Number), 0.1f, 5.f); }
		};
		Read(TEXT("enemy_damage"), D.EnemyDamage);
		Read(TEXT("enemy_health"), D.EnemyHealth);
		Read(TEXT("boss_health"), D.BossHealth);
		Read(TEXT("warning"), D.Warning);
		Read(TEXT("boss_warning"), D.BossWarning);
		Read(TEXT("pause"), D.Pause);
		Read(TEXT("parry"), D.Parry);
		(*Entry)->TryGetNumberField(TEXT("melee_attackers"), D.MeleeAttackers);
		D.MeleeAttackers = FMath::Max(1, D.MeleeAttackers);
		(*Entry)->TryGetBoolField(TEXT("master_spells"), D.bMasterSpells);
	}
	if (Out.IsEmpty())
	{
		OutError = TEXT("keine Stufen");
	}
	return !Out.IsEmpty();
}

const TArray<FEwigfelsDifficulty>& FEwigfelsDifficulty::GetLevels()
{
	static const TArray<FEwigfelsDifficulty> Levels = []()
	{
		TArray<FEwigfelsDifficulty> Result;
		FString Text, Error;
		const FString File = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("World"), TEXT("Schwierigkeit.json"));
		if (!FFileHelper::LoadFileToString(Text, *File) || !Parse(Text, Result, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Schwierigkeit.json: %s"), *Error);
			Result.Reset();
			Result.AddDefaulted(); // überall Normal
		}
		return Result;
	}();
	return Levels;
}

FEwigfelsDifficulty FEwigfelsDifficulty::Get()
{
	const TArray<FEwigfelsDifficulty>& Levels = GetLevels();
	const int32 Forced = CVarDifficulty.GetValueOnGameThread();
	if (Levels.IsValidIndex(Forced))
	{
		return Levels[Forced];
	}
	if (GIsAutomationTesting)
	{
		return FEwigfelsDifficulty();
	}
	const UEwigfelsSettings* S = UEwigfelsSettings::Get();
	FEwigfelsDifficulty D = Levels.IsValidIndex(S->Difficulty) ? Levels[S->Difficulty] : FEwigfelsDifficulty();
	D.EnemyDamage *= S->EnemyDamageScale;
	D.Parry *= S->ParryTimeScale;
	return D;
}

float FEwigfelsDifficulty::WarningFor(float CastTime, bool bBoss) const
{
	return FMath::Max(CastTime * (bBoss ? BossWarning : Warning), FMath::Min(CastTime, MinWarning));
}

// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsSpellLessons.h"
#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

bool EwigfelsSpellLessons::Parse(const FString& Json, TArray<FEwigfelsSpellLesson>& Out, FString& OutError)
{
	Out.Reset();
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid() || !Root->TryGetArrayField(TEXT("lessons"), List))
	{
		OutError = TEXT("kein lesbares JSON mit \"lessons\"");
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject> O = Value->AsObject();
		FString Spell, Quest, Stage;
		if (!O.IsValid() || !O->TryGetStringField(TEXT("spell"), Spell) || !O->TryGetStringField(TEXT("quest"), Quest))
		{
			OutError = TEXT("lessons: jeder Eintrag braucht spell und quest");
			return false;
		}
		O->TryGetStringField(TEXT("stage"), Stage);
		FEwigfelsSpellLesson& Lesson = Out.AddDefaulted_GetRef();
		Lesson.Spell = FName(*Spell);
		Lesson.Quest = FName(*Quest);
		Lesson.Stage = FName(*Stage);
		Lesson.Who = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("who")));
	}
	return true;
}

const TArray<FEwigfelsSpellLesson>& EwigfelsSpellLessons::All()
{
	static const TArray<FEwigfelsSpellLesson> Lessons = []()
	{
		TArray<FEwigfelsSpellLesson> Result;
		FString Text, Error;
		if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/World/Zauber_Lernen.json"))) || !Parse(Text, Result, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Zauber_Lernen.json: %s"), *Error);
		}
		return Result;
	}();
	return Lessons;
}

namespace
{
	/** Hauptmissionen heißen M101, M102 … M510: der Vergleich der Kennungen ist die Reihenfolge der Geschichte. */
	bool IsMainId(const FString& Id)
	{
		return Id.Len() == 4 && Id[0] == TEXT('M') && Id.Mid(1).IsNumeric();
	}

	/** Die am weitesten fortgeschrittene Hauptmission, leer = Geschichte läuft nicht. */
	FString FurthestMission(const UEwigfelsQuestSubsystem& Quests)
	{
		FString Best;
		for (const FEwigfelsQuestProgress& Progress : Quests.GetSaveData().Quests)
		{
			const FString Id = Progress.QuestId.ToString();
			if (Progress.Status != EEwigfelsQuestStatus::NotStarted && IsMainId(Id) && Id > Best)
			{
				Best = Id;
			}
		}
		return Best;
	}
}

bool EwigfelsSpellLessons::IsStory(const UEwigfelsQuestSubsystem& Quests)
{
	return !FurthestMission(Quests).IsEmpty();
}

bool EwigfelsSpellLessons::IsLearned(const FEwigfelsSpellLesson& Lesson, const UEwigfelsQuestSubsystem& Quests)
{
	const FString Id = Lesson.Quest.ToString();
	if (IsMainId(Id) && FurthestMission(Quests) > Id)
	{
		return true; // auch, wenn eine spätere Mission zum Testen direkt gestartet wurde
	}
	const EEwigfelsQuestStatus Status = Quests.GetQuestStatus(Lesson.Quest);
	if (Status == EEwigfelsQuestStatus::Completed)
	{
		return true;
	}
	return Status == EEwigfelsQuestStatus::Active && !Lesson.Stage.IsNone() && Quests.HasReachedStage(Lesson.Quest, Lesson.Stage);
}

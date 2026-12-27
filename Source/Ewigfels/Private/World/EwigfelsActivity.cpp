// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsActivity.h"
#include "Ewigfels.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

const FName FEwigfelsActivity::Home(TEXT("Zuhause"));

bool FEwigfelsActivity::Parse(const FString& Json, TMap<FName, FEwigfelsActivity>& Out, FString& OutError)
{
	Out.Reset();
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid() || !Root->TryGetArrayField(TEXT("activities"), List))
	{
		OutError = TEXT("kein lesbares JSON mit \"activities\"");
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject> O = Value->AsObject();
		FString Id, Text;
		if (!O.IsValid() || !O->TryGetStringField(TEXT("id"), Id))
		{
			OutError = TEXT("activities: id fehlt");
			return false;
		}
		FEwigfelsActivity& A = Out.Add(FName(*Id));
		A.Id = FName(*Id);
		A.Clip = FSoftObjectPath(O->TryGetStringField(TEXT("clip"), Text) ? Text : FString::Printf(TEXT("/Game/Animations/Leute/A_Leute_%s.A_Leute_%s"), *Id, *Id));
		O->TryGetBoolField(TEXT("loop"), A.bLoop);
		if (O->TryGetStringField(TEXT("tool"), Text)) { A.Tool = FSoftObjectPath(Text); }
		if (O->TryGetStringField(TEXT("socket"), Text)) { A.Socket = FName(*Text); }
	}
	return true;
}

const FEwigfelsActivity* FEwigfelsActivity::Find(FName Id)
{
	static const TMap<FName, FEwigfelsActivity> All = []()
	{
		TMap<FName, FEwigfelsActivity> Result;
		FString Text, Error;
		if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/World/Taetigkeiten.json"))) || !Parse(Text, Result, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Taetigkeiten.json: %s"), *Error);
		}
		return Result;
	}();
	return All.Find(Id);
}

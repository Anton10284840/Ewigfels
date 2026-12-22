// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Settings/EwigfelsPreloadSubsystem.h"
#include "Ewigfels.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "HAL/FileManager.h"
#include "Internationalization/Regex.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

namespace
{
	/** Ordner, die der Code nach Namensregel anspricht (steht so in keiner JSON). */
	const TCHAR* PreloadFolders[] = { TEXT("/Game/VFX"), TEXT("/Game/Animations/Magic") };
	/** Alle /Game/-Pfade aus diesen Daten: Gegner, Zauber, Figurenteile. */
	const TCHAR* PreloadData[] = { TEXT("Data/Creatures"), TEXT("Data/Spells"), TEXT("Data/Appearance") };
}

void UEwigfelsPreloadSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (IsRunningCommandlet() || IsRunningDedicatedServer() || GIsAutomationTesting || FParse::Param(FCommandLine::Get(), TEXT("NoPreload")))
	{
		bDone = true;
		return;
	}
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	if (Registry.IsLoadingAssets())
	{
		Registry.OnFilesLoaded().AddUObject(this, &UEwigfelsPreloadSubsystem::Begin);
	}
	else
	{
		Begin();
	}
}

void UEwigfelsPreloadSubsystem::Begin()
{
	if (bStarted)
	{
		return;
	}
	bStarted = true;
	StartTime = FPlatformTime::Seconds();
	TSet<FSoftObjectPath> Paths;

	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	for (const TCHAR* Folder : PreloadFolders)
	{
		TArray<FAssetData> Assets;
		Registry.GetAssetsByPath(FName(Folder), Assets, true);
		for (const FAssetData& Asset : Assets)
		{
			Paths.Add(Asset.GetSoftObjectPath());
		}
	}
	for (const TCHAR* Folder : PreloadData)
	{
		TArray<FString> Files;
		IFileManager::Get().FindFilesRecursive(Files, *(FPaths::ProjectContentDir() / Folder), TEXT("*.json"), true, false);
		for (const FString& File : Files)
		{
			FString Text;
			FFileHelper::LoadFileToString(Text, *File);
			FRegexMatcher Match(FRegexPattern(TEXT("\"(/Game/[A-Za-z0-9_/]+)\\.([A-Za-z0-9_]+)\"")), Text);
			while (Match.FindNext())
			{
				const FString Package = Match.GetCaptureGroup(1);
				if (FPackageName::DoesPackageExist(Package))
				{
					Paths.Add(FSoftObjectPath(Package + TEXT(".") + Match.GetCaptureGroup(2)));
				}
			}
		}
	}
	const int32 Count = Paths.Num();
	Handle = Streamable.RequestAsyncLoad(Paths.Array(), FStreamableDelegate::CreateWeakLambda(this, [this, Count]()
	{
		bDone = true;
		UE_LOG(LogEwigfels, Log, TEXT("Vorladen: %d Dateien in %.1f s"), Count, FPlatformTime::Seconds() - StartTime);
	}), FStreamableManager::DefaultAsyncLoadPriority, true);
	if (!Handle)
	{
		bDone = true;
	}
}

void UEwigfelsPreloadSubsystem::Deinitialize()
{
	if (FAssetRegistryModule* Module = FModuleManager::GetModulePtr<FAssetRegistryModule>(TEXT("AssetRegistry")))
	{
		if (IAssetRegistry* Registry = Module->TryGet())
		{
			Registry->OnFilesLoaded().RemoveAll(this);
		}
	}
	if (Handle)
	{
		Handle->ReleaseHandle();
		Handle.Reset();
	}
	Super::Deinitialize();
}

float UEwigfelsPreloadSubsystem::GetProgress() const
{
	return bDone ? 1.f : Handle ? FMath::Min(Handle->GetProgress(), 0.99f) : 0.f;
}

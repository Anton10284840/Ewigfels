// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Sprache: JSON-Texte {"de","en"} → FText (Polyglot), Rückfall Deutsch.

#include "Misc/AutomationTest.h"
#include "Dom/JsonValue.h"
#include "EwigfelsLanguage.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	TSharedPtr<FJsonValue> ParseValue(const FString& Json)
	{
		TSharedPtr<FJsonValue> Out;
		FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Out);
		return Out;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsLanguageTest, "Ewigfels.Language.TextFromJson",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FEwigfelsLanguageTest::RunTest(const FString& Parameters)
{
	const FString Lang = EwigfelsLanguage::Get();
	TestTrue(TEXT("Sprache ist de oder en"), Lang == TEXT("de") || Lang == TEXT("en"));

	TestEqual(TEXT("Einfacher Text"), EwigfelsLanguage::TextFromJson(MakeShared<FJsonValueString>(TEXT("Hallo"))).ToString(), FString(TEXT("Hallo")));
	TestEqual(TEXT("Nur de"), EwigfelsLanguage::TextFromJson(ParseValue(TEXT("{\"de\":\"Nur Deutsch\"}"))).ToString(), FString(TEXT("Nur Deutsch")));
	TestTrue(TEXT("Leer bei null"), EwigfelsLanguage::TextFromJson(nullptr).IsEmpty());

	const FText Both = EwigfelsLanguage::TextFromJson(ParseValue(TEXT("{\"de\":\"Glutweise\",\"en\":\"Ember Air\"}")));
	TestEqual(TEXT("Beide Sprachen: passende Sprache"), Both.ToString(), Lang == TEXT("en") ? FString(TEXT("Ember Air")) : FString(TEXT("Glutweise")));
	return true;
}

#endif

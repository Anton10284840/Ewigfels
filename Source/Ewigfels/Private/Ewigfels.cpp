// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "Modules/ModuleManager.h"

DEFINE_LOG_CATEGORY(LogEwigfels);

class FEwigfelsModule : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
		EwigfelsLanguage::ApplyStartup();
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FEwigfelsModule, Ewigfels, "Ewigfels");

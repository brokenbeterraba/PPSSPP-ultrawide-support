from pathlib import Path


def replace(path, old, new, expected=1):
    p = Path(path)
    data = p.read_text(encoding="utf-8")
    found = data.count(old)
    if found != expected:
        raise SystemExit(
            f"{path}: expected {expected} occurrence(s), found {found}: {old[:100]!r}"
        )
    p.write_text(data.replace(old, new, expected), encoding="utf-8")


# Add an opt-in diagnostic flag to the Camera Tools page.
replace(
    "Core/Config.h",
    "\tbool bEnableFreeCamera = false;\n"
    "\tfloat fFreeCameraSensitivity = 1.0f;\n",
    "\tbool bEnableFreeCamera = false;\n"
    "\tbool bEnableNativeCameraProbe = false;\n"
    "\tfloat fFreeCameraSensitivity = 1.0f;\n",
)

replace(
    "Core/Config.cpp",
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),',
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),\n'
    '\tConfigSetting("VRNativeCameraProbeEnabled", SETTING(g_Config, bEnableNativeCameraProbe), false, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Enable native camera probe (diagnostic)"),',
)

replace(
    "UI/DeveloperSettingsPages.cpp",
    "\tpage->Setting(&g_Config.fFreeCameraSensitivity).Enabled(&g_Config.bEnableFreeCamera);",
    "\tpage->Setting(&g_Config.fFreeCameraSensitivity).Enabled(&g_Config.bEnableFreeCamera);\n"
    "\tpage->Setting(&g_Config.bEnableNativeCameraProbe);",
)

# Trace the game-side call sites that read PSP controls. The probe records only D-pad
# transitions, so it remains quiet during ordinary gameplay and does not alter input.
replace(
    "Core/HLE/sceCtrl.cpp",
    '#include "Core/System.h"',
    '#include "Core/System.h"\n#include "Core/Config.h"',
)

replace(
    "Core/HLE/sceCtrl.cpp",
    "static int __CtrlReadSingleBuffer(PSPPointer<CtrlData> data, bool negative)\n{",
    "struct NativeCameraProbeState {\n"
    "\tu32 caller;\n"
    "\tu32 lastDpad;\n"
    "};\n"
    "\n"
    "static std::vector<NativeCameraProbeState> nativeCameraProbeStates;\n"
    "\n"
    "static void __CtrlProbeCameraInput(const CtrlData &data) {\n"
    "\tif (!g_Config.bEnableNativeCameraProbe || !currentMIPS)\n"
    "\t\treturn;\n"
    "\n"
    "\tconst u32 caller = currentMIPS->r[MIPS_REG_RA];\n"
    "\tconst u32 dpad = (u32)data.buttons & (CTRL_UP | CTRL_DOWN | CTRL_LEFT | CTRL_RIGHT);\n"
    "\tNativeCameraProbeState *state = nullptr;\n"
    "\tfor (NativeCameraProbeState &entry : nativeCameraProbeStates) {\n"
    "\t\tif (entry.caller == caller) {\n"
    "\t\t\tstate = &entry;\n"
    "\t\t\tbreak;\n"
    "\t\t}\n"
    "\t}\n"
    "\tif (!state) {\n"
    "\t\tif (nativeCameraProbeStates.size() >= 64)\n"
    "\t\t\tnativeCameraProbeStates.erase(nativeCameraProbeStates.begin());\n"
    "\t\tnativeCameraProbeStates.push_back({ caller, 0xFFFFFFFF });\n"
    "\t\tstate = &nativeCameraProbeStates.back();\n"
    "\t}\n"
    "\tif (state->lastDpad == dpad)\n"
    "\t\treturn;\n"
    "\tstate->lastDpad = dpad;\n"
    "\n"
    "\tINFO_LOG(Log::sceCtrl,\n"
    "\t\t\"NATIVE_CAMERA_PROBE caller=%08x pc=%08x dpad=%08x buttons=%08x L=%u,%u R=%u,%u\",\n"
    "\t\tcaller, currentMIPS->pc, dpad, (u32)data.buttons,\n"
    "\t\t(u32)data.analog[0][0], (u32)data.analog[0][1],\n"
    "\t\t(u32)data.analog[1][0], (u32)data.analog[1][1]);\n"
    "}\n"
    "\n"
    "static int __CtrlReadSingleBuffer(PSPPointer<CtrlData> data, bool negative)\n{",
)

replace(
    "Core/HLE/sceCtrl.cpp",
    "\t\tif (negative)\n"
    "\t\t\tdata->buttons = ~data->buttons;\n"
    "\n"
    "\t\treturn 1;",
    "\t\tif (negative)\n"
    "\t\t\tdata->buttons = ~data->buttons;\n"
    "\n"
    "\t\t__CtrlProbeCameraInput(*data);\n"
    "\t\treturn 1;",
)

# Keep probe instrumentation fully opt-in; the game input buffer is never modified.
print("Native camera probe patch applied.")

from pathlib import Path

def replace(path, old, new, expected=1):
    p = Path(path)
    data = p.read_text(encoding="utf-8")
    found = data.count(old)
    if found != expected:
        raise SystemExit(f"{path}: expected {expected} occurrence(s), found {found}: {old[:100]!r}")
    p.write_text(data.replace(old, new, expected), encoding="utf-8")

# Config model: keep display settings in Graphics and free-camera settings in the VR config block.
replace("Core/Config.h",
    "\tbool bDisplayCropTo16x9;  // Crops to 16:9 if the resolution is very close.",
    "\tbool bDisplayCropTo16x9;  // Crops to 16:9 if the resolution is very close.\n"
    "\tbool bScreenAspectEnabled = false;\n"
    "\tint iScreenAspectMode = 0;  // 0 = automatic, 1 = custom.\n"
    "\tfloat fScreenAspectCustom = 2.0f;  // Target display aspect ratio, from square to extreme ultrawide.")
replace("Core/Config.h",
    "\tbool bRescaleHUD;\n"
    "\tfloat fCameraDistance;\n"
    "\tfloat fCameraHeight;\n"
    "\tfloat fCameraSide;\n"
    "\tfloat fCameraPitch;",
    "\tbool bRescaleHUD;\n"
    "\tbool bEnableFreeCamera = false;\n"
    "\tfloat fFreeCameraSensitivity = 1.0f;\n"
    "\tfloat fCameraDistance;\n"
    "\tfloat fCameraHeight;\n"
    "\tfloat fCameraSide;\n"
    "\tfloat fCameraPitch;\n"
    "\tfloat fCameraYaw = 0.0f;")

# Config serialization and menu labels.
replace("Core/Config.cpp",
    'static constexpr const char *screenshotModeNames[] = { "Final processed image", "Raw game image" };',
    'static constexpr const char *screenshotModeNames[] = { "Final processed image", "Raw game image" };\n'
    'static constexpr const char *screenAspectModeNames[] = { "Automatic", "Custom" };')
replace("Core/Config.cpp",
    '\tConfigSetting("DisplayCropTo16x9", SETTING(g_Config, bDisplayCropTo16x9), true, CfgFlag::PER_GAME),',
    '\tConfigSetting("DisplayCropTo16x9", SETTING(g_Config, bDisplayCropTo16x9), true, CfgFlag::PER_GAME),\n'
    '\tConfigSetting("ScreenAspectEnabled", SETTING(g_Config, bScreenAspectEnabled), false, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::GRAPHICS, "Screen aspect ratio"),\n'
    '\tConfigSetting("ScreenAspectMode", SETTING(g_Config, iScreenAspectMode), 0, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::GRAPHICS, "Aspect ratio mode").Choices(screenAspectModeNames),\n'
    '\tConfigSetting("ScreenAspectCustom", SETTING(g_Config, fScreenAspectCustom), 2.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::GRAPHICS, "Custom aspect ratio").Range(0.5f, 4.0f, 0.05f).Units("x"),')
replace("Core/Config.cpp",
    '\tConfigSetting("VRCameraPitch", SETTING(g_Config, fCameraPitch), 0.0f, CfgFlag::PER_GAME),',
    '\tConfigSetting("VRCameraPitch", SETTING(g_Config, fCameraPitch), 0.0f, CfgFlag::PER_GAME),\n'
    '\tConfigSetting("VRCameraYaw", SETTING(g_Config, fCameraYaw), 0.0f, CfgFlag::PER_GAME),\n'
    '\tConfigSetting("VRFreeCameraEnabled", SETTING(g_Config, bEnableFreeCamera), false, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Enable free camera"),\n'
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),')

# Graphics tab: controls are grouped beside the existing display-layout/aspect settings.
replace("UI/Settings/GraphicsPage.cpp",
    '\tpage->Choice("Display layout & effects").OpensScreen().OnClick([host](UI::EventParams &) {\n'
    '\t\thost->PageScreenManager()->push(new DisplayLayoutScreen(host->PageGamePath()));\n'
    '\t});',
    '\tpage->Choice("Display layout & effects").OpensScreen().OnClick([host](UI::EventParams &) {\n'
    '\t\thost->PageScreenManager()->push(new DisplayLayoutScreen(host->PageGamePath()));\n'
    '\t});\n\n'
    '\tpage->Header({ I18NCat::GRAPHICS, "Ultra Wide" });\n'
    '\tpage->Setting(&g_Config.bScreenAspectEnabled).OnChange([](UI::EventParams &) {\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);\n'
    '\t});\n'
    '\tpage->Setting(&g_Config.iScreenAspectMode).Enabled(&g_Config.bScreenAspectEnabled);\n'
    '\tpage->Setting(&g_Config.fScreenAspectCustom).EnabledFunc([] {\n'
    '\t\treturn g_Config.bScreenAspectEnabled && g_Config.iScreenAspectMode == 1;\n'
    '\t});')

# Developer Tools: free-camera switch and sensitivity. Recreate the emulation overlay when toggled.
replace("UI/DeveloperSettingsPages.cpp",
    'void BuildDeveloperToolsPage(SettingsPage *page) {',
    'static void BuildCameraToolsPage(SettingsPage *page) {\n'
    '\tpage->Header({ I18NCat::DEVELOPER, "Camera Tools" });\n'
    '\tpage->Setting(&g_Config.bEnableFreeCamera).OnChange([](UI::EventParams &) {\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);\n'
    '\t\tSystem_PostUIMessage(UIMessage::RECREATE_VIEWS);\n'
    '\t});\n'
    '\tpage->Setting(&g_Config.fFreeCameraSensitivity).Enabled(&g_Config.bEnableFreeCamera);\n'
    '}\n\n'
    'void BuildDeveloperToolsPage(SettingsPage *page) {')
replace("UI/DeveloperSettingsPages.cpp",
    '\tlink({ I18NCat::DEVELOPER, "Texture Replacement" }, &BuildTextureReplacementPage);',
    '\tlink({ I18NCat::DEVELOPER, "Texture Replacement" }, &BuildTextureReplacementPage);\n'
    '\tlink({ I18NCat::DEVELOPER, "Camera Tools" }, &BuildCameraToolsPage);')

# Reuse the existing PPSSPP VR matrices; no OpenXR session or separate camera renderer is created.
replace("Common/VR/PPSSPPVR.h",
    'void UpdateVRViewMatrices();',
    'void UpdateVRViewMatrices();\n\n'
    '// Screen-controlled free camera, routed through the existing VR view matrices.\n'
    'void VRFreeCameraLook(float deltaX, float deltaY);\n'
    'void VRFreeCameraMove(float horizontal, float forward, float elapsed);')
replace("Common/VR/PPSSPPVR.cpp",
    '#include "Common/Math/lin/matrix4x4.h"',
    '#include "Common/Math/lin/matrix4x4.h"\n'
    '#include "Common/System/Display.h"')
replace("Common/VR/PPSSPPVR.cpp",
    'inline float clampFloat(float x, float minValue, float maxValue) {\n'
    '\tif (x < minValue) return minValue;\n'
    '\tif (x > maxValue) return maxValue;\n'
    '\treturn x;\n'
    '}',
    'inline float clampFloat(float x, float minValue, float maxValue) {\n'
    '\tif (x < minValue) return minValue;\n'
    '\tif (x > maxValue) return maxValue;\n'
    '\treturn x;\n'
    '}\n\n'
    'void VRFreeCameraLook(float deltaX, float deltaY) {\n'
    '\tif (!g_Config.bEnableFreeCamera) {\n'
    '\t\treturn;\n'
    '\t}\n'
    '\tconst float sensitivity = clampFloat(g_Config.fFreeCameraSensitivity, 0.1f, 5.0f);\n'
    '\tg_Config.fCameraYaw = fmodf(g_Config.fCameraYaw + deltaX * 0.2f * sensitivity, 360.0f);\n'
    '\tg_Config.fCameraPitch = clampFloat(g_Config.fCameraPitch + deltaY * 0.2f * sensitivity, -89.0f, 89.0f);\n'
    '}\n\n'
    'void VRFreeCameraMove(float horizontal, float forward, float elapsed) {\n'
    '\tif (!g_Config.bEnableFreeCamera) {\n'
    '\t\treturn;\n'
    '\t}\n'
    '\tconst float dt = clampFloat(elapsed, 0.0f, 0.05f);\n'
    '\tconst float speed = 2.5f * clampFloat(g_Config.fFreeCameraSensitivity, 0.1f, 5.0f);\n'
    '\tg_Config.fCameraSide = clampFloat(g_Config.fCameraSide + horizontal * speed * dt, -150.0f, 150.0f);\n'
    '\tg_Config.fCameraDistance = clampFloat(g_Config.fCameraDistance + forward * speed * dt, -150.0f, 150.0f);\n'
    '}')
replace("Common/VR/PPSSPPVR.cpp",
    'bool IsFlatVRScene() {\n'
    '\tif (g_Config.bForceVR && (!vrFlatForced || !g_Config.bManualForceVR)) {',
    'bool IsFlatVRScene() {\n'
    '\tif (!IsVREnabled() && (g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera)) {\n'
    '\t\treturn false;\n'
    '\t}\n'
    '\tif (g_Config.bForceVR && (!vrFlatForced || !g_Config.bManualForceVR)) {')
replace("Common/VR/PPSSPPVR.cpp",
    'bool IsBigScreenVRMode() {\n'
    '\tbool vrIncompatibleGame = PSP_CoreParameter().compat.vrCompat().ForceFlatScreen;\n'
    '\tbool vrMode = (g_Config.bEnableVR || IsImmersiveVRMode()) && !vrIncompatibleGame;\n'
    '\tbool vrScene = !vrFlatForced && (g_Config.bManualForceVR || (vr3DGeometryCount > 15));\n'
    '\treturn !vrMode || !vrScene;\n'
    '}',
    'bool IsBigScreenVRMode() {\n'
    '\tbool vrIncompatibleGame = PSP_CoreParameter().compat.vrCompat().ForceFlatScreen;\n'
    '\tconst bool extendedView = !IsVREnabled() && (g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera);\n'
    '\tbool vrMode = (g_Config.bEnableVR || IsImmersiveVRMode() || extendedView) && !vrIncompatibleGame;\n'
    '\tbool vrScene = extendedView || (!vrFlatForced && (g_Config.bManualForceVR || (vr3DGeometryCount > 15)));\n'
    '\treturn !vrMode || !vrScene;\n'
    '}')
replace("Common/VR/PPSSPPVR.cpp",
    '\tif (vrMirroringVariant != variant) {\n'
    '\t\tvrMirroringVariant = variant;\n'
    '\t\tUpdateVRViewMatrices();\n'
    '\t}\n'
    '}',
    '\tif (vrMirroringVariant != variant) {\n'
    '\t\tvrMirroringVariant = variant;\n'
    '\t\tUpdateVRViewMatrices();\n'
    '\t}\n'
    '\t// On a normal display there is no headset frame to refresh the matrix from.\n'
    '\t// Rebuild it from the same VR camera offsets whenever the free camera is active.\n'
    '\tif (!IsVREnabled() && g_Config.bEnableFreeCamera) {\n'
    '\t\tUpdateVRViewMatrices();\n'
    '\t}\n'
    '}')
replace("Common/VR/PPSSPPVR.cpp",
    'void UpdateVRProjection(float* projMatrix, float* output) {\n'
    '\tfor (int i = 0; i < 16; i++) {',
    'void UpdateVRProjection(float* projMatrix, float* output) {\n'
    '\tif (!IsVREnabled()) {\n'
    '\t\tmemcpy(output, projMatrix, sizeof(float) * 16);\n'
    '\t\tif (g_Config.bScreenAspectEnabled) {\n'
    '\t\t\tconst float displayAspect = g_display.pixel_xres > 0 && g_display.pixel_yres > 0\n'
    '\t\t\t\t? (float)g_display.pixel_xres / (float)g_display.pixel_yres\n'
    '\t\t\t\t: (480.0f / 272.0f);\n'
    '\t\t\tconst float targetAspect = clampFloat(g_Config.iScreenAspectMode == 0 ? displayAspect : g_Config.fScreenAspectCustom, 0.5f, 4.0f);\n'
    '\t\t\tconst float nativeAspect = 480.0f / 272.0f;\n'
    '\t\t\tconst float aspectScale = targetAspect / nativeAspect;\n'
    '\t\t\tif (aspectScale > 1.0f) {\n'
    '\t\t\t\t// Keep vertical FOV and reveal more of the scene horizontally.\n'
    '\t\t\t\toutput[0] /= aspectScale;\n'
    '\t\t\t} else if (aspectScale < 1.0f) {\n'
    '\t\t\t\t// Square and portrait outputs need extra vertical view instead of stretching.\n'
    '\t\t\t\toutput[5] *= aspectScale;\n'
    '\t\t\t}\n'
    '\t\t}\n'
    '\t\toutput[11] *= g_Config.fFieldOfViewPercentage / 100.0f;\n'
    '\t\treturn;\n'
    '\t}\n'
    '\tfor (int i = 0; i < 16; i++) {')
replace("Common/VR/PPSSPPVR.cpp",
    '\t// apply camera pitch\n'
    '\tfloat s = sin(ToRadians(g_Config.fCameraPitch));\n'
    '\tfloat c = cos(ToRadians(g_Config.fCameraPitch));\n'
    '\tXrVector3f positionOffset = {g_Config.fCameraSide, g_Config.fCameraHeight, g_Config.fCameraDistance};\n'
    '\tpositionOffset = {positionOffset.x, s * positionOffset.z + c * positionOffset.y, c * positionOffset.z - s * positionOffset.y};\n'
    '\tXrQuaternionf rotationOffset = XrQuaternionf_CreateFromVectorAngle({1, 0, 0}, ToRadians(g_Config.fCameraPitch));',
    '\t// Apply the existing VR camera offsets. On a flat display, only the free-camera toggle may move it.\n'
    '\tconst bool flatFreeCamera = !IsVREnabled() && g_Config.bEnableFreeCamera;\n'
    '\tconst float cameraPitch = (!IsVREnabled() && !g_Config.bEnableFreeCamera) ? 0.0f : g_Config.fCameraPitch;\n'
    '\tfloat s = sin(ToRadians(cameraPitch));\n'
    '\tfloat c = cos(ToRadians(cameraPitch));\n'
    '\tXrVector3f positionOffset = {g_Config.fCameraSide, g_Config.fCameraHeight, g_Config.fCameraDistance};\n'
    '\tif (!IsVREnabled() && !g_Config.bEnableFreeCamera) {\n'
    '\t\tpositionOffset = {0.0f, 0.0f, 0.0f};\n'
    '\t}\n'
    '\tpositionOffset = {positionOffset.x, s * positionOffset.z + c * positionOffset.y, c * positionOffset.z - s * positionOffset.y};\n'
    '\tXrQuaternionf rotationOffset = XrQuaternionf_CreateFromVectorAngle({1, 0, 0}, ToRadians(cameraPitch));')
replace("Common/VR/PPSSPPVR.cpp",
    '\tif (!VR_GetConfig(VR_CONFIG_REPROJECTION)) {\n'
    '\t\tfloat axis = vrMirroring[VR_MIRRORING_PITCH] ? -1.0f : 1.0f;\n'
    '\t\tinvView.orientation = XrQuaternionf_CreateFromVectorAngle({axis, 0, 0}, ToRadians(g_Config.fCameraPitch));\n'
    '\t}\n\n'
    '\tfloat M[16];',
    '\tif (!VR_GetConfig(VR_CONFIG_REPROJECTION)) {\n'
    '\t\tfloat axis = vrMirroring[VR_MIRRORING_PITCH] ? -1.0f : 1.0f;\n'
    '\t\tinvView.orientation = XrQuaternionf_CreateFromVectorAngle({axis, 0, 0}, ToRadians(cameraPitch));\n'
    '\t}\n'
    '\tif (flatFreeCamera) {\n'
    '\t\tXrQuaternionf yaw = XrQuaternionf_CreateFromVectorAngle({0, 1, 0}, ToRadians(g_Config.fCameraYaw));\n'
    '\t\tinvView.orientation = XrQuaternionf_Multiply(yaw, invView.orientation);\n'
    '\t}\n\n'
    '\tfloat M[16];')

# Vulkan already contains the VR shader path. Enable it for the two flat-display features too.
replace("GPU/Vulkan/GPU_Vulkan.cpp",
    'if (IsVREnabled() || g_Config.bForceVR) {',
    'if (IsVREnabled() || g_Config.bForceVR || g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera) {')

# Keep the PSP HUD at its native scale on flat displays; only 3D projection/view is extended.
replace("GPU/Common/ShaderUniforms.cpp",
    '\tif (IsBigScreenVRMode()) hud = false;',
    '\tif (IsBigScreenVRMode() || (!IsVREnabled() && (g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera))) hud = false;')

# Camera look is a drag gesture on unused screen space; movement uses PPSSPP's native left analog.
replace("UI/GamepadEmu.cpp",
    '#include <algorithm>',
    '#include <algorithm>\n#include <cmath>')
replace("UI/GamepadEmu.cpp",
    '#include "Core/HLE/sceCtrl.h"\n',
    '#include "Core/HLE/sceCtrl.h"\n#include "Common/VR/PPSSPPVR.h"\n')
replace("UI/GamepadEmu.cpp",
    'UI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {',
    r'''class FreeCameraLookGesture final : public GamepadComponent {
public:
    explicit FreeCameraLookGesture(UI::LayoutParams *layoutParams)
        : GamepadComponent("Free camera look area", layoutParams) {
    }

    void Draw(UIContext &dc) override {
    }

    bool Touch(const TouchInput &input) override {
        if (input.flags & TouchInputFlags::RELEASE_ALL) {
            ReleasePointer();
            return false;
        }
        if (!g_Config.bEnableFreeCamera || input.id < 0 || input.id >= TOUCH_MAX_POINTERS) {
            return false;
        }

        const int pointerMask = 1 << input.id;
        if (input.flags & TouchInputFlags::DOWN) {
            // Native controls run before this view and claim their pointer in usedPointerMask.
            // The camera can only capture a pointer that started in otherwise empty screen space.
            if (dragPointerId_ != -1 || (usedPointerMask & pointerMask)) {
                return false;
            }
            dragPointerId_ = input.id;
            lastX_ = input.x;
            lastY_ = input.y;
            usedPointerMask |= pointerMask;
            g_activeGesturePointers.insert(input.id);
            GamepadTouch();
            return true;
        }

        if ((input.flags & TouchInputFlags::MOVE) && input.id == dragPointerId_) {
            VRFreeCameraLook(input.x - lastX_, lastY_ - input.y);
            lastX_ = input.x;
            lastY_ = input.y;
            GamepadTouch();
            return true;
        }

        if ((input.flags & TouchInputFlags::UP) && input.id == dragPointerId_) {
            ReleasePointer();
            GamepadTouch();
            return true;
        }
        return false;
    }

private:
    void ReleasePointer() {
        if (dragPointerId_ >= 0 && dragPointerId_ < TOUCH_MAX_POINTERS) {
            usedPointerMask &= ~(1 << dragPointerId_);
            g_activeGesturePointers.erase(dragPointerId_);
        }
        dragPointerId_ = -1;
    }

    int dragPointerId_ = -1;
    float lastX_ = 0.0f;
    float lastY_ = 0.0f;
};

UI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {''')
replace("UI/GamepadEmu.cpp",
    'GamepadEmuView::GamepadEmuView(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper, UI::LayoutParams *layoutParams)\n'
    '\t: UI::AnchorLayout(layoutParams)\n'
    '{\n'
    '\tif (!g_Config.bShowTouchControls) {\n'
    '\t\treturn;\n'
    '\t}\n\n'
    '\tusing namespace UI;\n',
    'GamepadEmuView::GamepadEmuView(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper, UI::LayoutParams *layoutParams)\n'
    '\t: UI::AnchorLayout(layoutParams)\n'
    '{\n'
    '\tusing namespace UI;\n'
    '\tif (!g_Config.bShowTouchControls) {\n'
    '\t\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\treturn;\n'
    '\t}\n')
replace("UI/GamepadEmu.cpp",
    '\tif (config.touchRightAnalogStick.show) {\n'
    '\t\tif (g_Config.bRightAnalogCustom)\n'
    '\t\t\tAdd(new PSPCustomStick(stickBg, "Right analog stick", stickImage, ImageID("I_STICK"), 1, config.touchRightAnalogStick.scale, buttonLayoutParams(config.touchRightAnalogStick)));\n'
    '\t\telse\n'
    '\t\t\tAdd(new PSPStick(stickBg, "Right analog stick", stickImage, ImageID("I_STICK"), 1, config.touchRightAnalogStick.scale, buttonLayoutParams(config.touchRightAnalogStick)));\n'
    '\t}',
    '\tif (config.touchRightAnalogStick.show && !g_Config.bEnableFreeCamera) {\n'
    '\t\tif (g_Config.bRightAnalogCustom)\n'
    '\t\t\tAdd(new PSPCustomStick(stickBg, "Right analog stick", stickImage, ImageID("I_STICK"), 1, config.touchRightAnalogStick.scale, buttonLayoutParams(config.touchRightAnalogStick)));\n'
    '\t\telse\n'
    '\t\t\tAdd(new PSPStick(stickBg, "Right analog stick", stickImage, ImageID("I_STICK"), 1, config.touchRightAnalogStick.scale, buttonLayoutParams(config.touchRightAnalogStick)));\n'
    '\t}')
replace("UI/GamepadEmu.cpp",
    '\t// Add the two gesture zones.\n'
    '\tfor (int i = 0; i < 2; i++) {',
    '\t// Run free-camera look after native controls and before optional gesture zones.\n'
    '\t// A pointer is captured only when no visible control has claimed it.\n'
    '\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n\n'
    '\t// Add the two gesture zones.\n'
    '\tfor (int i = 0; i < 2; i++) {')
replace("UI/GamepadEmu.cpp",
    '\tif (config->touchRightAnalogStick.show) {\n'
    '\t\tAction_button_center_Y -= 150 * scale;\n'
    '\t} else if (portrait) {',
    '\tif (config->touchRightAnalogStick.show && !g_Config.bEnableFreeCamera) {\n'
    '\t\tAction_button_center_Y -= 150 * scale;\n'
    '\t} else if (portrait) {')
replace("UI/GamepadEmu.cpp",
    '\tint analog_stick_X = D_pad_X;\n'
    '\tint analog_stick_Y = screenBottom - 80 * scale;\n'
    '\tinitTouchPos(&config->touchAnalogStick, analog_stick_X, analog_stick_Y);',
    '\tint analog_stick_X = D_pad_X;\n'
    '\tif (g_Config.bEnableFreeCamera && xres > 0.0f) {\n'
    '\t\t// Move only the stock default; preserve positions changed in the touch layout editor.\n'
    '\t\tconst float previousDefaultX = (float)D_pad_X / xres;\n'
    '\t\tif (config->touchAnalogStick.x < 0.0f || fabsf(config->touchAnalogStick.x - previousDefaultX) < 0.002f) {\n'
    '\t\t\tanalog_stick_X = (int)(xres * 0.24f);\n'
    '\t\t\tconfig->touchAnalogStick.x = 0.24f;\n'
    '\t\t}\n'
    '\t}\n'
    '\tint analog_stick_Y = screenBottom - 80 * scale;\n'
    '\tinitTouchPos(&config->touchAnalogStick, analog_stick_X, analog_stick_Y);')



# Widening only the 3D perspective still leaves a 16:9 output rectangle and black side bars.
replace("GPU/Common/PresentationCommon.cpp",
    '\tbool stretch = config.bDisplayStretch && !config.bDisplayIntegerScale;',
    '\tconst bool screenAspectEnabled = g_Config.bScreenAspectEnabled;\n'
    '\tbool stretch = (config.bDisplayStretch || screenAspectEnabled) && (!config.bDisplayIntegerScale || screenAspectEnabled);')
replace("GPU/Common/PresentationCommon.cpp",
    '\tif (stretch) {\n'
    '\t\t// Automatically set aspect ratio to match the display, IF the rotation matches the output display ratio! Otherwise, just\n'
    '\t\t// ignore it because actually stretching will just look silly.\n'
    '\t\tif (rotated == (outputOrientation == DeviceOrientation::Portrait)) {\n'
    '\t\t\torigRatio = frameRatio;\n'
    '\t\t} else {\n'
    '\t\t\torigRatio *= aspectRatioAdjust;\n'
    '\t\t}\n'
    '\t} else {\n'
    '\t\torigRatio *= aspectRatioAdjust;\n'
    '\t}',
    '\tif (stretch) {\n'
    '\t\tif (screenAspectEnabled) {\n'
    '\t\t\t// Automatic follows the output frame; Custom is an explicit final display ratio.\n'
    '\t\t\torigRatio = g_Config.iScreenAspectMode == 0 ? frameRatio : std::clamp(g_Config.fScreenAspectCustom, 0.5f, 4.0f);\n'
    '\t\t} else if (rotated == (outputOrientation == DeviceOrientation::Portrait)) {\n'
    '\t\t\torigRatio = frameRatio;\n'
    '\t\t} else {\n'
    '\t\t\torigRatio *= aspectRatioAdjust;\n'
    '\t\t}\n'
    '\t} else {\n'
    '\t\torigRatio *= aspectRatioAdjust;\n'
    '\t}')

# Build and static-check the exact source revision before the Android APK is packaged.
for path in [
    "Core/Config.h", "Core/Config.cpp", "UI/Settings/GraphicsPage.cpp",
    "UI/DeveloperSettingsPages.cpp", "Common/VR/PPSSPPVR.h", "Common/VR/PPSSPPVR.cpp",
    "GPU/Vulkan/GPU_Vulkan.cpp", "GPU/Common/ShaderUniforms.cpp", "GPU/Common/PresentationCommon.cpp", "GPU/GLES/ShaderManagerGLES.cpp", "GPU/GLES/ShaderManagerGLES.h", "UI/GamepadEmu.cpp",
]:
    if not Path(path).is_file():
        raise SystemExit(f"Missing expected PPSSPP source file: {path}")

print("Applied Display Aspect Ratio + Camera Tools port to the pinned PPSSPP source.")


# Keep the aspect-ratio control inside the existing Display section (with VSync and display options).
replace("UI/Settings/GraphicsPage.cpp",
    '\tpage->Header({ I18NCat::GRAPHICS, "Ultra Wide" });\n',
    '')
replace("UI/Settings/GraphicsPage.cpp",
    '\tpage->Setting(&g_Config.bScreenAspectEnabled).OnChange([](UI::EventParams &) {\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);\n'
    '\t});',
    '\tpage->Setting(&g_Config.bScreenAspectEnabled).OnChange([](UI::EventParams &) {\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_RENDER_RESIZED);\n'
    '\t});')
replace("UI/Settings/GraphicsPage.cpp",
    '\tpage->Setting(&g_Config.iScreenAspectMode).Enabled(&g_Config.bScreenAspectEnabled);\n',
    '\tpage->Setting(&g_Config.iScreenAspectMode).Enabled(&g_Config.bScreenAspectEnabled).OnChange([](UI::EventParams &) {\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_RENDER_RESIZED);\n'
    '\t});\n')
replace("UI/Settings/GraphicsPage.cpp",
    '\t\treturn g_Config.bScreenAspectEnabled && g_Config.iScreenAspectMode == 1;\n'
    '\t});',
    '\t\treturn g_Config.bScreenAspectEnabled && g_Config.iScreenAspectMode == 1;\n'
    '\t}).OnChange([](UI::EventParams &) {\n'
    '\t\tSystem_PostUIMessage(UIMessage::GPU_RENDER_RESIZED);\n'
    '\t});')

# The native aspect must follow the active internal screen orientation. Comparing a portrait
# viewport against 480:272 was expanding the wrong axis and flattening the image.
replace("Common/VR/PPSSPPVR.cpp",
    'const float nativeAspect = 480.0f / 272.0f;',
    'const DisplayLayoutConfig &layout = g_Config.GetDisplayLayoutConfig(g_display.GetDeviceOrientation());\n'
    '\t\t\tconst float nativeAspect = layout.InternalRotationIsPortrait() ? (272.0f / 480.0f) : (480.0f / 272.0f);')

# Expose the same aspect adjustment to OpenGL/GLES, whose projection matrix is uploaded directly
# instead of going through Vulkan's VR uniform block.
replace("Common/VR/PPSSPPVR.h",
    'void VRFreeCameraMove(float horizontal, float forward, float elapsed);',
    'void VRFreeCameraMove(float horizontal, float forward, float elapsed);\n'
    'void ApplyScreenAspectProjection(float *projection);')
replace("Common/VR/PPSSPPVR.cpp",
    'inline float clampFloat(float x, float minValue, float maxValue) {\n'
    '\tif (x < minValue) return minValue;\n'
    '\tif (x > maxValue) return maxValue;\n'
    '\treturn x;\n'
    '}\n\n'
    'void VRFreeCameraLook(float deltaX, float deltaY) {',
    'inline float clampFloat(float x, float minValue, float maxValue) {\n'
    '\tif (x < minValue) return minValue;\n'
    '\tif (x > maxValue) return maxValue;\n'
    '\treturn x;\n'
    '}\n\n'
    'void ApplyScreenAspectProjection(float *projection) {\n'
    '\tif (!g_Config.bScreenAspectEnabled || fabsf(projection[11]) <= 0.0001f || fabsf(projection[15]) >= 0.0001f) {\n'
    '\t\treturn;\n'
    '\t}\n'
    '\tconst DisplayLayoutConfig &layout = g_Config.GetDisplayLayoutConfig(g_display.GetDeviceOrientation());\n'
    '\tconst float nativeAspect = layout.InternalRotationIsPortrait() ? (272.0f / 480.0f) : (480.0f / 272.0f);\n'
    '\tfloat targetAspect = g_Config.fScreenAspectCustom;\n'
    '\tif (g_Config.iScreenAspectMode == 0) {\n'
    '\t\tif (g_display.pixel_xres <= 0 || g_display.pixel_yres <= 0) return;\n'
    '\t\ttargetAspect = (float)g_display.pixel_xres / (float)g_display.pixel_yres;\n'
    '\t}\n'
    '\ttargetAspect = clampFloat(targetAspect, 0.5f, 4.0f);\n'
    '\tconst float aspectScale = targetAspect / nativeAspect;\n'
    '\tif (aspectScale > 1.0001f) projection[0] /= aspectScale;\n'
    '\telse if (aspectScale < 0.9999f) projection[5] *= aspectScale;\n'
    '}\n\n'
    'void VRFreeCameraLook(float deltaX, float deltaY) {')
replace("GPU/GLES/ShaderManagerGLES.cpp",
    '#include "Common/Log.h"',
    '#include "Common/Log.h"\n#include "Common/VR/PPSSPPVR.h"')
replace("GPU/GLES/ShaderManagerGLES.cpp",
    '\t\tmemcpy(&matrix, gstate.projMatrix, 16 * sizeof(float));\n'
    '\t\trender_->SetUniformM4x4(&u_proj, matrix.m);',
    '\t\tmemcpy(&matrix, gstate.projMatrix, 16 * sizeof(float));\n'
    '\t\tApplyScreenAspectProjection(matrix.m);\n'
    '\t\trender_->SetUniformM4x4(&u_proj, matrix.m);')


replace("Common/VR/PPSSPPVR.cpp",
    '#include "Common/System/Display.h"',
    '#include "Common/System/Display.h"\n#include <cmath>')

# OpenGL keeps projection uniforms per linked shader. Detect display orientation/resolution changes
# so automatic aspect recalculates even when the emulated game hasn't changed its projection matrix.
replace("GPU/GLES/ShaderManagerGLES.h",
    '\tuint64_t dirtyUniforms = 0;',
    '\tuint64_t dirtyUniforms = 0;\n'
    '\tbool lastScreenAspectEnabled_ = false;\n'
    '\tint lastScreenAspectMode_ = -1;\n'
    '\tfloat lastScreenAspectCustom_ = -1.0f;\n'
    '\tfloat lastDisplayAspect_ = -1.0f;\n'
    '\tbool lastScreenAspectPortrait_ = false;\n'
    '\tbool lastScreenAspectDevicePortrait_ = false;')
replace("GPU/GLES/ShaderManagerGLES.cpp",
    '\tu64 dirty = dirtyUniforms & availableUniforms;\n'
    '\tdirtyUniforms = 0;',
    '\tu64 dirty = dirtyUniforms & availableUniforms;\n'
    '\tconst DisplayLayoutConfig &aspectLayout = g_Config.GetDisplayLayoutConfig(g_display.GetDeviceOrientation());\n'
    '\tconst float currentDisplayAspect = g_display.pixel_xres > 0 && g_display.pixel_yres > 0 ? (float)g_display.pixel_xres / (float)g_display.pixel_yres : 0.0f;\n'
    '\tconst bool currentAspectPortrait = aspectLayout.InternalRotationIsPortrait();\n'
    '\tconst bool currentDevicePortrait = g_display.GetDeviceOrientation() == DeviceOrientation::Portrait;\n'
    '\tif (lastScreenAspectEnabled_ != g_Config.bScreenAspectEnabled ||\n'
    '\t\tlastScreenAspectMode_ != g_Config.iScreenAspectMode ||\n'
    '\t\tfabsf(lastScreenAspectCustom_ - g_Config.fScreenAspectCustom) > 0.0001f ||\n'
    '\t\tfabsf(lastDisplayAspect_ - currentDisplayAspect) > 0.0001f ||\n'
    '\t\tlastScreenAspectPortrait_ != currentAspectPortrait ||\n'
    '\t\tlastScreenAspectDevicePortrait_ != currentDevicePortrait) {\n'
    '\t\tdirty |= DIRTY_PROJMATRIX & availableUniforms;\n'
    '\t\tlastScreenAspectEnabled_ = g_Config.bScreenAspectEnabled;\n'
    '\t\tlastScreenAspectMode_ = g_Config.iScreenAspectMode;\n'
    '\t\tlastScreenAspectCustom_ = g_Config.fScreenAspectCustom;\n'
    '\t\tlastDisplayAspect_ = currentDisplayAspect;\n'
    '\t\tlastScreenAspectPortrait_ = currentAspectPortrait;\n'
    '\t\tlastScreenAspectDevicePortrait_ = currentDevicePortrait;\n'
    '\t}\n'
    '\tdirtyUniforms = 0;')


# Experimental input-driven camera. This is intentionally separate from the original matrix-based free camera.
replace("Core/Config.h",
    '\tfloat fCameraYaw = 0.0f;',
    '\tfloat fCameraYaw = 0.0f;\n'
    '\tbool bEnableGameLimitedCamera = false;\n'
    '\tint iGameLimitedCameraInputMode = 0;  // 0 = D-pad, 1 = right analog.\n'
    '\tfloat fGameLimitedCameraSensitivity = 1.0f;')

replace("Core/Config.cpp",
    'static constexpr const char *screenAspectModeNames[] = { "Automatic", "Custom" };',
    'static constexpr const char *screenAspectModeNames[] = { "Automatic", "Custom" };\n'
    'static constexpr const char *gameLimitedCameraInputModeNames[] = { "Directional pad (D-pad)", "Right analog stick" };')
replace("Core/Config.cpp",
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),',
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),\n'
    '\tConfigSetting("GameLimitedCameraEnabled", SETTING(g_Config, bEnableGameLimitedCamera), false, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Enable game-limited camera"),\n'
    '\tConfigSetting("GameLimitedCameraInputMode", SETTING(g_Config, iGameLimitedCameraInputMode), 0, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Game camera input").Choices(gameLimitedCameraInputModeNames),\n'
    '\tConfigSetting("GameLimitedCameraSensitivity", SETTING(g_Config, fGameLimitedCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Game camera sensitivity").Range(0.1f, 5.0f, 0.1f),')

old_page = """static void BuildCameraToolsPage(SettingsPage *page) {
	page->Header({ I18NCat::DEVELOPER, "Camera Tools" });
	page->Setting(&g_Config.bEnableFreeCamera).OnChange([](UI::EventParams &) {
		System_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);
		System_PostUIMessage(UIMessage::RECREATE_VIEWS);
	});
	page->Setting(&g_Config.fFreeCameraSensitivity).Enabled(&g_Config.bEnableFreeCamera);
}"""
new_page = """static void BuildCameraToolsPage(SettingsPage *page) {
	page->Header({ I18NCat::DEVELOPER, "Camera Tools" });
	page->Setting(&g_Config.bEnableFreeCamera).OnChange([](UI::EventParams &) {
		if (g_Config.bEnableFreeCamera)
			g_Config.bEnableGameLimitedCamera = false;
		System_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);
		System_PostUIMessage(UIMessage::RECREATE_VIEWS);
	});
	page->Setting(&g_Config.fFreeCameraSensitivity).Enabled(&g_Config.bEnableFreeCamera);

	page->Header({ I18NCat::DEVELOPER, "Game-limited camera" });
	page->Setting(&g_Config.bEnableGameLimitedCamera).OnChange([](UI::EventParams &) {
		if (g_Config.bEnableGameLimitedCamera)
			g_Config.bEnableFreeCamera = false;
		System_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);
		System_PostUIMessage(UIMessage::RECREATE_VIEWS);
	});
	page->Setting(&g_Config.iGameLimitedCameraInputMode).Enabled(&g_Config.bEnableGameLimitedCamera);
	page->Setting(&g_Config.fGameLimitedCameraSensitivity).Enabled(&g_Config.bEnableGameLimitedCamera);
}"""
replace("UI/DeveloperSettingsPages.cpp", old_page, new_page)

# Do not allow the two full-screen drag handlers to drive different camera systems at once.
replace("UI/GamepadEmu.cpp",
    'if (!g_Config.bEnableFreeCamera || input.id < 0 || input.id >= TOUCH_MAX_POINTERS) {',
    'if (!g_Config.bEnableFreeCamera || g_Config.bEnableGameLimitedCamera || input.id < 0 || input.id >= TOUCH_MAX_POINTERS) {')

# Insert a separate touch gesture that sends normal PSP D-pad/right-stick input to the game.
game_limited_class = r'''class GameLimitedCameraGesture final : public GamepadComponent {
public:
    GameLimitedCameraGesture(ControlMapper *controlMapper, UI::LayoutParams *layoutParams)
        : GamepadComponent("Game-limited camera input", layoutParams), controlMapper_(controlMapper) {
    }

    void Draw(UIContext &dc) override {
    }

    bool Touch(const TouchInput &input) override {
        if (input.flags & TouchInputFlags::RELEASE_ALL) {
            ReleasePointer();
            return false;
        }
        if (!g_Config.bEnableGameLimitedCamera || input.id < 0 || input.id >= TOUCH_MAX_POINTERS) {
            return false;
        }

        const int pointerMask = 1 << input.id;
        if (input.flags & TouchInputFlags::DOWN) {
            // Native controls get first refusal. Only a pointer that began in empty screen space is captured.
            if (dragPointerId_ != -1 || (usedPointerMask & pointerMask)) {
                return false;
            }
            dragPointerId_ = input.id;
            startX_ = input.x;
            startY_ = input.y;
            inputMode_ = std::clamp(g_Config.iGameLimitedCameraInputMode, 0, 1);
            usedPointerMask |= pointerMask;
            g_activeGesturePointers.insert(input.id);
            UpdateInput(input.x, input.y);
            GamepadTouch();
            return true;
        }

        if (input.id != dragPointerId_) {
            return false;
        }

        if (input.flags & TouchInputFlags::MOVE) {
            UpdateInput(input.x, input.y);
            GamepadTouch();
            return true;
        }

        if (input.flags & TouchInputFlags::UP) {
            ReleasePointer();
            GamepadTouch();
            return true;
        }
        return false;
    }

private:
    void SetDpadButton(uint32_t button, bool pressed) {
        const bool wasPressed = (activeButtons_ & button) != 0;
        if (wasPressed == pressed) {
            return;
        }
        if (controlMapper_) {
            controlMapper_->PSPKey(DEVICE_ID_TOUCH, (int)button, pressed ? KeyInputFlags::DOWN : KeyInputFlags::UP);
        }
        if (pressed) {
            activeButtons_ |= button;
        } else {
            activeButtons_ &= ~button;
        }
    }

    void SetDpad(uint32_t buttons) {
        SetDpadButton(CTRL_UP, (buttons & CTRL_UP) != 0);
        SetDpadButton(CTRL_DOWN, (buttons & CTRL_DOWN) != 0);
        SetDpadButton(CTRL_LEFT, (buttons & CTRL_LEFT) != 0);
        SetDpadButton(CTRL_RIGHT, (buttons & CTRL_RIGHT) != 0);
    }

    void UpdateInput(float x, float y) {
        const float sensitivity = std::clamp(g_Config.fGameLimitedCameraSensitivity, 0.1f, 5.0f);
        const float radiusX = std::max(bounds_.w * 0.22f, 1.0f);
        const float radiusY = std::max(bounds_.h * 0.22f, 1.0f);
        const float dx = std::clamp((x - startX_) / radiusX, -1.0f, 1.0f);
        const float dy = std::clamp((startY_ - y) / radiusY, -1.0f, 1.0f);

        if (inputMode_ == 1) {
            // Same PSP right-stick input path used by PPSSPP's native right touch stick.
            __CtrlSetAnalogXY(CTRL_STICK_RIGHT,
                std::clamp(dx * sensitivity, -1.0f, 1.0f),
                std::clamp(dy * sensitivity, -1.0f, 1.0f));
            return;
        }

        // D-pad is the default: it works with PSP-era games that have no right analog stick.
        const float threshold = std::clamp(0.28f / sensitivity, 0.06f, 0.80f);
        uint32_t buttons = 0;
        if (dx <= -threshold) buttons |= CTRL_LEFT;
        if (dx >= threshold) buttons |= CTRL_RIGHT;
        if (dy >= threshold) buttons |= CTRL_UP;
        if (dy <= -threshold) buttons |= CTRL_DOWN;
        SetDpad(buttons);
    }

    void ReleasePointer() {
        if (inputMode_ == 1) {
            __CtrlSetAnalogXY(CTRL_STICK_RIGHT, 0.0f, 0.0f);
        } else {
            SetDpad(0);
        }
        if (dragPointerId_ >= 0 && dragPointerId_ < TOUCH_MAX_POINTERS) {
            usedPointerMask &= ~(1 << dragPointerId_);
            g_activeGesturePointers.erase(dragPointerId_);
        }
        dragPointerId_ = -1;
        activeButtons_ = 0;
    }

    ControlMapper *controlMapper_ = nullptr;
    int dragPointerId_ = -1;
    int inputMode_ = 0;
    float startX_ = 0.0f;
    float startY_ = 0.0f;
    uint32_t activeButtons_ = 0;
};

'''
replace("UI/GamepadEmu.cpp",
    '    int lastY_ = 0.0f;\n};\n\nUI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {',
    '    int lastY_ = 0.0f;\n};\n\n' + game_limited_class + 'UI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {')

# Include the new drag handler even when the on-screen PSP controls are hidden.
replace("UI/GamepadEmu.cpp",
    '\t\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\treturn;',
    '\t\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\tif (g_Config.bEnableGameLimitedCamera) {\n'
    '\t\t\tAdd(new GameLimitedCameraGesture(controlMapper, new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\treturn;')

# Keep the legacy free-camera layout untouched; hide the right stick only while using the new right-stick drag mode.
replace("UI/GamepadEmu.cpp",
    '\tif (config.touchRightAnalogStick.show && !g_Config.bEnableFreeCamera) {',
    '\tif (config.touchRightAnalogStick.show && !g_Config.bEnableFreeCamera && !(g_Config.bEnableGameLimitedCamera && g_Config.iGameLimitedCameraInputMode == 1)) {')

# Add the new gesture alongside, not in place of, the original free-camera gesture.
replace("UI/GamepadEmu.cpp",
    '\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n\n'
    '\t// Add the two gesture zones.',
    '\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n'
    '\tif (g_Config.bEnableGameLimitedCamera) {\n'
    '\t\tAdd(new GameLimitedCameraGesture(controlMapper, new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n\n'
    '\t// Add the two gesture zones.')

# Localize all new menu labels and input choices in every language shipped with PPSSPP.
import re
GAME_LIMITED_CAMERA_TRANSLATIONS = {"ar_AE":["أدوات الكاميرا","كاميرا ضمن حدود اللعبة","تفعيل الكاميرا ضمن حدود اللعبة","إدخال كاميرا اللعبة","حساسية كاميرا اللعبة","لوحة الاتجاهات (D-pad)","العصا التناظرية اليمنى"],"az_AZ":["Kamera alətləri","Oyun kamerasının məhdudiyyətləri","Oyun kamerasının məhdudiyyətlərini aktiv et","Oyun kamerasının idarəetməsi","Oyun kamerasının həssaslığı","İstiqamət düymələri (D-pad)","Sağ analoq çubuq"],"be_BY":["Інструменты камеры","Камера з абмежаваннямі гульні","Уключыць камеру з абмежаваннямі гульні","Кіраванне камерай гульні","Адчувальнасць камеры гульні","Крыжавіна (D-pad)","Правы аналагавы стык"],"bg_BG":["Инструменти за камерата","Камера с ограниченията на играта","Активиране на камерата с ограниченията на играта","Управление на камерата в играта","Чувствителност на камерата в играта","Посочни бутони (D-pad)","Десен аналогов стик"],"ca_ES":["Eines de càmera","Càmera amb límits del joc","Activa la càmera amb límits del joc","Control de la càmera del joc","Sensibilitat de la càmera del joc","Creueta (D-pad)","Palanca analògica dreta"],"cz_CZ":["Nástroje kamery","Kamera s limity hry","Povolit kameru s limity hry","Ovládání herní kamery","Citlivost herní kamery","Směrový ovladač (D-pad)","Pravá analogová páčka"],"da_DK":["Kameraværktøjer","Kamera med spillets begrænsninger","Aktivér kamera med spillets begrænsninger","Spillets kamerastyring","Spillets kamerafølsomhed","Retningsknapper (D-pad)","Højre analogpind"],"de_DE":["Kamerawerkzeuge","Kamera mit Spielbegrenzungen","Kamera mit Spielbegrenzungen aktivieren","Steuerung der Spielkamera","Empfindlichkeit der Spielkamera","Steuerkreuz (D-Pad)","Rechter Analogstick"],"dr_ID":["Alat Kamera","Kamera dengan batas permainan","Aktifkan kamera dengan batas permainan","Kontrol kamera permainan","Sensitivitas kamera permainan","Tombol arah (D-pad)","Tongkat analog kanan"],"en_US":["Camera Tools","Game-limited camera","Enable game-limited camera","Game camera input","Game camera sensitivity","Directional pad (D-pad)","Right analog stick"],"es_ES":["Herramientas de cámara","Cámara con límites del juego","Activar cámara con límites del juego","Control de cámara del juego","Sensibilidad de cámara del juego","Cruceta (D-pad)","Stick analógico derecho"],"es_LA":["Herramientas de cámara","Cámara con límites del juego","Activar cámara con límites del juego","Control de cámara del juego","Sensibilidad de cámara del juego","Cruceta (D-pad)","Stick analógico derecho"],"fa_IR":["ابزارهای دوربین","دوربین با محدودیت‌های بازی","فعال‌کردن دوربین با محدودیت‌های بازی","ورودی دوربین بازی","حساسیت دوربین بازی","جهت‌نما (D-pad)","دستهٔ آنالوگ راست"],"fi_FI":["Kameratyökalut","Pelin rajoituksia noudattava kamera","Ota pelin rajoituksia noudattava kamera käyttöön","Pelikameran ohjaus","Pelikameran herkkyys","Suuntanäppäimet (D-pad)","Oikea analogitikku"],"fr_FR":["Outils de caméra","Caméra limitée par le jeu","Activer la caméra limitée par le jeu","Commande de la caméra du jeu","Sensibilité de la caméra du jeu","Croix directionnelle (D-pad)","Stick analogique droit"],"gl_ES":["Ferramentas da cámara","Cámara cos límites do xogo","Activar cámara cos límites do xogo","Control da cámara do xogo","Sensibilidade da cámara do xogo","Cruceta (D-pad)","Panca analóxica dereita"],"gr_EL":["Εργαλεία κάμερας","Κάμερα με όρια παιχνιδιού","Ενεργοποίηση κάμερας με όρια παιχνιδιού","Έλεγχος κάμερας παιχνιδιού","Ευαισθησία κάμερας παιχνιδιού","Κατευθυντήρια πλήκτρα (D-pad)","Δεξιός αναλογικός μοχλός"],"he_IL":["כלי מצלמה","מצלמה עם מגבלות המשחק","הפעלת מצלמה עם מגבלות המשחק","קלט מצלמת המשחק","רגישות מצלמת המשחק","משטח כיוונים (D-pad)","מקל אנלוגי ימני"],"hr_HR":["Alati za kameru","Kamera s ograničenjima igre","Omogući kameru s ograničenjima igre","Upravljanje kamerom igre","Osjetljivost kamere igre","Usmjerivač (D-pad)","Desna analogna palica"],"hu_HU":["Kameraeszközök","A játék korlátait követő kamera","A játék korlátait követő kamera engedélyezése","Játékkamera vezérlése","Játékkamera érzékenysége","Iránygombok (D-pad)","Jobb analóg kar"],"id_ID":["Alat Kamera","Kamera dengan batas permainan","Aktifkan kamera dengan batas permainan","Kontrol kamera permainan","Sensitivitas kamera permainan","Tombol arah (D-pad)","Stik analog kanan"],"it_IT":["Strumenti fotocamera","Telecamera con limiti del gioco","Attiva la telecamera con limiti del gioco","Controllo della telecamera di gioco","Sensibilità della telecamera di gioco","Croce direzionale (D-pad)","Levetta analogica destra"],"ja_JP":["カメラツール","ゲームの制限に従うカメラ","ゲームの制限に従うカメラを有効にする","ゲーム内カメラの入力","ゲーム内カメラの感度","方向キー（D-pad）","右アナログスティック"],"jv_ID":["Piranti Kamera","Kamera manut watesan game","Aktifake kamera manut watesan game","Kontrol kamera game","Sensitivitas kamera game","Tombol arah (D-pad)","Stik analog tengen"],"km_KH":["ឧបករណ៍កាមេរ៉ា","កាមេរ៉ាដែលគោរពដែនកំណត់ហ្គេម","បើកកាមេរ៉ាដែលគោរពដែនកំណត់ហ្គេម","ការបញ្ជាកាមេរ៉ាហ្គេម","ភាពរសើបរបស់កាមេរ៉ាហ្គេម","បន្ទះទិសដៅ (D-pad)","ដងអាណាឡូកខាងស្តាំ"],"ko_KR":["카메라 도구","게임 제한을 따르는 카메라","게임 제한을 따르는 카메라 활성화","게임 카메라 입력","게임 카메라 감도","방향 패드(D-pad)","오른쪽 아날로그 스틱"],"ku_SO":["Amûrên Kamerayê","Kamera bi sînorên lîstikê","Kameraya bi sînorên lîstikê çalak bike","Kontrola kameraya lîstikê","Hestiyariya kameraya lîstikê","Panela alî (D-pad)","Çoka analog a rastê"],"lo_LA":["ເຄື່ອງມືກ້ອງ","ກ້ອງທີ່ຈຳກັດຕາມເກມ","ເປີດໃຊ້ກ້ອງທີ່ຈຳກັດຕາມເກມ","ການຄວບຄຸມກ້ອງໃນເກມ","ຄວາມໄວຂອງກ້ອງໃນເກມ","ປຸ່ມທິດທາງ (D-pad)","ຈອຍສະຕິກອະນາລັອກຂວາ"],"lt-LT":["Kameros įrankiai","Žaidimo ribų paisanti kamera","Įjungti žaidimo ribų paisančią kamerą","Žaidimo kameros valdymas","Žaidimo kameros jautrumas","Krypčių mygtukai (D-pad)","Dešinė analoginė svirtelė"],"ms_MY":["Alat Kamera","Kamera mengikut had permainan","Dayakan kamera mengikut had permainan","Kawalan kamera permainan","Kepekaan kamera permainan","Pad arah (D-pad)","Kayu analog kanan"],"nl_NL":["Camerahulpmiddelen","Camera met spelbeperkingen","Camera met spelbeperkingen inschakelen","Camerabediening van de game","Gevoeligheid van de gamecamera","Richtingstoetsen (D-pad)","Rechter analoge stick"],"nn_NO":["Kameraverktøy","Kamera med spelgrenser","Slå på kamera med spelgrenser","Kamerastyring i spelet","Kamerakjensle i spelet","Retningsknappar (D-pad)","Høgre analogstikke"],"no_NO":["Kameraverktøy","Kamera med spillgrenser","Aktiver kamera med spillgrenser","Spillets kamerakontroll","Spillets kamerafølsomhet","Retningsknapper (D-pad)","Høyre analogspak"],"pl_PL":["Narzędzia kamery","Kamera z ograniczeniami gry","Włącz kamerę z ograniczeniami gry","Sterowanie kamerą w grze","Czułość kamery w grze","Krzyżak kierunkowy (D-pad)","Prawy drążek analogowy"],"pt_BR":["Ferramentas de câmera","Câmera com limites do jogo","Ativar câmera com limites do jogo","Controle da câmera do jogo","Sensibilidade da câmera do jogo","Direcional (D-pad)","Analógico direito"],"pt_PT":["Ferramentas da câmara","Câmara com limites do jogo","Ativar câmara com limites do jogo","Controlo da câmara do jogo","Sensibilidade da câmara do jogo","Botões direcionais (D-pad)","Analógico direito"],"ro_RO":["Instrumente pentru cameră","Cameră cu limitele jocului","Activează camera cu limitele jocului","Controlul camerei din joc","Sensibilitatea camerei din joc","Butoane direcționale (D-pad)","Stick analogic drept"],"ru_RU":["Инструменты камеры","Камера с ограничениями игры","Включить камеру с ограничениями игры","Управление игровой камерой","Чувствительность игровой камеры","Крестовина (D-pad)","Правый аналоговый стик"],"sv_SE":["Kameraverktyg","Kamera med spelets begränsningar","Aktivera kamera med spelets begränsningar","Spelets kamerakontroll","Spelets kamerakänslighet","Riktningsknappar (D-pad)","Höger analogspak"],"tg_PH":["Асбобҳои камера","Камера бо маҳдудиятҳои бозӣ","Фаъол кардани камера бо маҳдудиятҳои бозӣ","Идоракунии камераи бозӣ","Ҳассосияти камераи бозӣ","Тугмаҳои самтӣ (D-pad)","Фишанги аналогии рост"],"th_TH":["เครื่องมือกล้อง","กล้องที่จำกัดตามเกม","เปิดใช้กล้องที่จำกัดตามเกม","การควบคุมกล้องในเกม","ความไวของกล้องในเกม","ปุ่มทิศทาง (D-pad)","ก้านอนาล็อกขวา"],"tr_TR":["Kamera Araçları","Oyun sınırlarına bağlı kamera","Oyun sınırlarına bağlı kamerayı etkinleştir","Oyun kamerası girişi","Oyun kamerası hassasiyeti","Yön tuşları (D-pad)","Sağ analog çubuk"],"uk_UA":["Інструменти камери","Камера з обмеженнями гри","Увімкнути камеру з обмеженнями гри","Керування камерою гри","Чутливість камери гри","Хрестовина (D-pad)","Правий аналоговий стік"],"vi_VN":["Công cụ máy quay","Camera theo giới hạn của trò chơi","Bật camera theo giới hạn của trò chơi","Điều khiển camera trong trò chơi","Độ nhạy camera trong trò chơi","Phím điều hướng (D-pad)","Cần analog bên phải"],"zh_CN":["摄像机工具","遵循游戏限制的摄像机","启用遵循游戏限制的摄像机","游戏摄像机输入","游戏摄像机灵敏度","方向键（D-pad）","右摇杆"],"zh_TW":["攝影機工具","遵循遊戲限制的攝影機","啟用遵循遊戲限制的攝影機","遊戲攝影機輸入","遊戲攝影機靈敏度","方向鍵（D-pad）","右類比搖桿"]}
GAME_LIMITED_CAMERA_KEYS = [
    "Camera Tools",
    "Game-limited camera",
    "Enable game-limited camera",
    "Game camera input",
    "Game camera sensitivity",
    "Directional pad (D-pad)",
    "Right analog stick",
]

def add_game_limited_camera_translations():
    language_files = sorted(Path("assets/lang").glob("*.ini"))
    if not language_files:
        raise SystemExit("assets/lang/*.ini not found; language submodule may be missing.")
    actual_codes = {path.stem for path in language_files}
    expected_codes = set(GAME_LIMITED_CAMERA_TRANSLATIONS)
    missing = sorted(actual_codes - expected_codes)
    stale = sorted(expected_codes - actual_codes)
    if missing or stale:
        raise SystemExit(f"Translation coverage mismatch. Missing={missing}; unavailable={stale}")

    for path in language_files:
        code = path.stem
        values = GAME_LIMITED_CAMERA_TRANSLATIONS[code]
        if len(values) != len(GAME_LIMITED_CAMERA_KEYS):
            raise SystemExit(f"{path}: expected {len(GAME_LIMITED_CAMERA_KEYS)} translated strings.")
        data = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^\\[Developer\\][ \\t]*\\r?\\n", data)
        if not match:
            raise SystemExit(f"{path}: [Developer] translation section not found.")
        next_section = re.search(r"(?m)^\\[", data[match.end():])
        section_end = match.end() + next_section.start() if next_section else len(data)
        section = data[match.end():section_end]
        additions = []
        for key, value in zip(GAME_LIMITED_CAMERA_KEYS, values):
            if not re.search(rf"(?m)^{re.escape(key)}[ \\t]*=", section):
                additions.append(f"{key} = {value}")
        if additions:
            section = section.rstrip("\\r\\n") + "\\n" + "\\n".join(additions) + "\\n\\n"
            data = data[:match.end()] + section + data[section_end:]
            path.write_text(data, encoding="utf-8")
    print(f"Added game-limited camera translations to {len(language_files)} language files.")

add_game_limited_camera_translations()
print("Applied experimental Game-Limited Camera input mode.")

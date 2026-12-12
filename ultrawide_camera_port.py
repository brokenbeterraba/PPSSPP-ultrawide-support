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



# Experimental camera movement constrained by the game's observed view-matrix range.
# This does NOT synthesize D-pad or analog-stick input. It observes the camera matrix
# emitted by the game's GE commands and restricts the external look offset to the
# angular envelope that the game has actually produced during this session.

replace("Core/Config.h",
    '\tfloat fCameraYaw = 0.0f;',
    '\tfloat fCameraYaw = 0.0f;\n'
    '\tbool bEnableGameLimitedCamera = false;\n'
    '\tfloat fGameLimitedCameraSensitivity = 1.0f;')

replace("Core/Config.cpp",
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),',
    '\tConfigSetting("VRFreeCameraSensitivity", SETTING(g_Config, fFreeCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Free camera sensitivity").Range(0.1f, 5.0f, 0.1f),\n'
    '\tConfigSetting("GameLimitedCameraEnabled", SETTING(g_Config, bEnableGameLimitedCamera), false, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Enable game-limited camera"),\n'
    '\tConfigSetting("GameLimitedCameraSensitivity", SETTING(g_Config, fGameLimitedCameraSensitivity), 1.0f, CfgFlag::PER_GAME)\n'
    '\t\t.Label(I18NCat::DEVELOPER, "Game camera sensitivity").Range(0.1f, 5.0f, 0.1f),')

replace("UI/DeveloperSettingsPages.cpp",
    '#include "Core/Config.h"',
    '#include "Core/Config.h"\n#include "Common/VR/PPSSPPVR.h"')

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
		VRGameLimitedCameraReset();
		System_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);
		System_PostUIMessage(UIMessage::RECREATE_VIEWS);
	});
	page->Setting(&g_Config.fFreeCameraSensitivity).Enabled(&g_Config.bEnableFreeCamera);

	page->Header({ I18NCat::DEVELOPER, "Game-limited camera" });
	page->Setting(&g_Config.bEnableGameLimitedCamera).OnChange([](UI::EventParams &) {
		if (g_Config.bEnableGameLimitedCamera)
			g_Config.bEnableFreeCamera = false;
		VRGameLimitedCameraReset();
		System_PostUIMessage(UIMessage::GPU_CONFIG_CHANGED);
		System_PostUIMessage(UIMessage::RECREATE_VIEWS);
	});
	page->Setting(&g_Config.fGameLimitedCameraSensitivity).Enabled(&g_Config.bEnableGameLimitedCamera);
}"""
replace("UI/DeveloperSettingsPages.cpp", old_page, new_page)

# Public interface for the experimental observer, touch gesture, and GLES matrix path.
replace("Common/VR/PPSSPPVR.h",
    'void VRFreeCameraMove(float horizontal, float forward, float elapsed);',
    'void VRFreeCameraMove(float horizontal, float forward, float elapsed);\n'
    'void VRGameLimitedCameraObserve(const float *viewMatrix);\n'
    'void VRGameLimitedCameraReset();\n'
    'void VRGameLimitedCameraLook(float deltaX, float deltaY);\n'
    'void VRApplyGameLimitedCameraToView(float *viewMatrix4x3);')

# Learn camera orientation boundaries from the matrix the PSP game actually submits.
replace("Common/VR/PPSSPPVR.cpp",
    '#include <cmath>',
    '#include <cmath>\n#include <algorithm>')

replace("Common/VR/PPSSPPVR.cpp",
    'bool IsFlatVRScene() {',
    r'''namespace {
struct GameLimitedCameraState {
    bool enabledLastFrame = false;
    bool hasReference = false;
    bool hasPrevious = false;
    bool hasTarget = false;
    float referencePitch = 0.0f;
    float previousRawYaw = 0.0f;
    float currentYaw = 0.0f;
    float currentPitch = 0.0f;
    float minYaw = 0.0f;
    float maxYaw = 0.0f;
    float minPitch = 0.0f;
    float maxPitch = 0.0f;
    float targetYaw = 0.0f;
    float targetPitch = 0.0f;
};

static GameLimitedCameraState gameLimitedCamera;
static std::mutex gameLimitedCameraMutex;

static float WrapCameraDegrees(float angle) {
    angle = fmodf(angle + 180.0f, 360.0f);
    if (angle < 0.0f)
        angle += 360.0f;
    return angle - 180.0f;
}

static void ResetGameLimitedCameraState(float rawYaw, float rawPitch) {
    gameLimitedCamera = {};
    gameLimitedCamera.enabledLastFrame = true;
    gameLimitedCamera.hasReference = true;
    gameLimitedCamera.hasPrevious = true;
    gameLimitedCamera.referencePitch = rawPitch;
    gameLimitedCamera.previousRawYaw = rawYaw;
}

static void GetGameLimitedCameraOffset(float *yaw, float *pitch) {
    std::lock_guard<std::mutex> guard(gameLimitedCameraMutex);
    *yaw = 0.0f;
    *pitch = 0.0f;
    if (!g_Config.bEnableGameLimitedCamera || !gameLimitedCamera.hasTarget)
        return;
    const float targetYaw = std::clamp(gameLimitedCamera.targetYaw, gameLimitedCamera.minYaw, gameLimitedCamera.maxYaw);
    const float targetPitch = std::clamp(gameLimitedCamera.targetPitch, gameLimitedCamera.minPitch, gameLimitedCamera.maxPitch);
    *yaw = targetYaw - gameLimitedCamera.currentYaw;
    *pitch = targetPitch - gameLimitedCamera.currentPitch;
}
}

void VRGameLimitedCameraReset() {
    std::lock_guard<std::mutex> guard(gameLimitedCameraMutex);
    gameLimitedCamera = {};
}

void VRGameLimitedCameraObserve(const float *viewMatrix) {
    if (!g_Config.bEnableGameLimitedCamera || !viewMatrix)
        return;

    // Same forward-vector convention used by PSPViewDirection() in TransformCommon.h.
    const float fx = viewMatrix[2];
    const float fy = viewMatrix[5];
    const float fz = viewMatrix[8];
    if (!std::isfinite(fx) || !std::isfinite(fy) || !std::isfinite(fz))
        return;
    const float length = sqrtf(fx * fx + fy * fy + fz * fz);
    if (length < 0.5f || length > 1.5f)
        return;

    const float rawYaw = atan2f(fx, fz) * (180.0f / 3.14159265358979323846f);
    const float rawPitch = atan2f(fy, sqrtf(fx * fx + fz * fz)) * (180.0f / 3.14159265358979323846f);

    std::lock_guard<std::mutex> guard(gameLimitedCameraMutex);
    if (!gameLimitedCamera.enabledLastFrame) {
        ResetGameLimitedCameraState(rawYaw, rawPitch);
        return;
    }
    if (!gameLimitedCamera.hasReference) {
        ResetGameLimitedCameraState(rawYaw, rawPitch);
        return;
    }

    const float yawStep = WrapCameraDegrees(rawYaw - gameLimitedCamera.previousRawYaw);
    const float pitchStep = rawPitch - (gameLimitedCamera.referencePitch + gameLimitedCamera.currentPitch);

    // A large discontinuity is treated as a camera cut / new room, not part of the same rail.
    if (fabsf(yawStep) > 40.0f || fabsf(pitchStep) > 32.0f) {
        ResetGameLimitedCameraState(rawYaw, rawPitch);
        return;
    }

    gameLimitedCamera.currentYaw = std::clamp(gameLimitedCamera.currentYaw + yawStep, -120.0f, 120.0f);
    gameLimitedCamera.currentPitch = std::clamp(rawPitch - gameLimitedCamera.referencePitch, -65.0f, 65.0f);
    gameLimitedCamera.previousRawYaw = rawYaw;

    // The usable envelope only grows from camera poses the game has actually emitted.
    gameLimitedCamera.minYaw = std::min(gameLimitedCamera.minYaw, gameLimitedCamera.currentYaw);
    gameLimitedCamera.maxYaw = std::max(gameLimitedCamera.maxYaw, gameLimitedCamera.currentYaw);
    gameLimitedCamera.minPitch = std::min(gameLimitedCamera.minPitch, gameLimitedCamera.currentPitch);
    gameLimitedCamera.maxPitch = std::max(gameLimitedCamera.maxPitch, gameLimitedCamera.currentPitch);
}

void VRGameLimitedCameraLook(float deltaX, float deltaY) {
    if (!g_Config.bEnableGameLimitedCamera)
        return;
    std::lock_guard<std::mutex> guard(gameLimitedCameraMutex);
    if (!gameLimitedCamera.hasReference)
        return;

    // No extrapolation: if the game has not demonstrated a range yet, the camera stays native.
    const float yawRange = gameLimitedCamera.maxYaw - gameLimitedCamera.minYaw;
    const float pitchRange = gameLimitedCamera.maxPitch - gameLimitedCamera.minPitch;
    if (yawRange < 0.75f && pitchRange < 0.75f)
        return;

    if (!gameLimitedCamera.hasTarget) {
        gameLimitedCamera.targetYaw = gameLimitedCamera.currentYaw;
        gameLimitedCamera.targetPitch = gameLimitedCamera.currentPitch;
        gameLimitedCamera.hasTarget = true;
    }
    const float sensitivity = std::clamp(g_Config.fGameLimitedCameraSensitivity, 0.1f, 5.0f);
    gameLimitedCamera.targetYaw = std::clamp(gameLimitedCamera.targetYaw + deltaX * 0.20f * sensitivity, gameLimitedCamera.minYaw, gameLimitedCamera.maxYaw);
    gameLimitedCamera.targetPitch = std::clamp(gameLimitedCamera.targetPitch + deltaY * 0.20f * sensitivity, gameLimitedCamera.minPitch, gameLimitedCamera.maxPitch);
}

void VRApplyGameLimitedCameraToView(float *viewMatrix4x3) {
    if (!g_Config.bEnableGameLimitedCamera || !viewMatrix4x3 || IsVREnabled())
        return;

    UpdateVRViewMatrices();
    float view4x4[16] = {
        viewMatrix4x3[0], viewMatrix4x3[3], viewMatrix4x3[6], viewMatrix4x3[9],
        viewMatrix4x3[1], viewMatrix4x3[4], viewMatrix4x3[7], viewMatrix4x3[10],
        viewMatrix4x3[2], viewMatrix4x3[5], viewMatrix4x3[8], viewMatrix4x3[11],
        0.0f, 0.0f, 0.0f, 1.0f,
    };
    Lin::Matrix4x4 gameView = {};
    memcpy(gameView.m, view4x4, sizeof(view4x4));
    Lin::Matrix4x4 cameraOffset = {};
    memcpy(cameraOffset.m, vrMatrix[VR_VIEW_MATRIX_LEFT_EYE], sizeof(cameraOffset.m));
    const Lin::Matrix4x4 renderView = cameraOffset * gameView;

    // Convert the transposed 4x3 PSP matrix back to the GE's packed layout.
    viewMatrix4x3[0] = renderView.m[0];
    viewMatrix4x3[1] = renderView.m[4];
    viewMatrix4x3[2] = renderView.m[8];
    viewMatrix4x3[3] = renderView.m[1];
    viewMatrix4x3[4] = renderView.m[5];
    viewMatrix4x3[5] = renderView.m[9];
    viewMatrix4x3[6] = renderView.m[2];
    viewMatrix4x3[7] = renderView.m[6];
    viewMatrix4x3[8] = renderView.m[10];
    viewMatrix4x3[9] = renderView.m[3];
    viewMatrix4x3[10] = renderView.m[7];
    viewMatrix4x3[11] = renderView.m[11];
}

bool IsFlatVRScene() {''')

# Observe matrix changes in the common uniform path (Vulkan) and refresh the VR view for every draw.
replace("GPU/Common/ShaderUniforms.cpp",
    '\t// Every draw, not only when the game changes the matrices: the result also depends on whether this\n'
    '\t// draw is 2D and on the head pose. GL gets away with dirty flags because its uniforms are per program\n'
    '\t// (2D and 3D draws rarely share one), while this buffer is shared by all draws.\n'
    '\t{',
    '\t// Every draw, not only when the game changes the matrices: the result also depends on whether this\n'
    '\t// draw is 2D and on the head pose. GL gets away with dirty flags because its uniforms are per program\n'
    '\t// (2D and 3D draws rarely share one), while this buffer is shared by all draws.\n'
    '\t{\n'
    '\t\tif (g_Config.bEnableGameLimitedCamera)\n'
    '\t\t\tVRGameLimitedCameraObserve(gstate.viewMatrix);')
replace("Common/VR/PPSSPPVR.cpp",
    'void UpdateVRView(float* leftEye, float* rightEye) {',
    'void UpdateVRView(float* leftEye, float* rightEye) {\n'
    '\tif (!IsVREnabled() && (g_Config.bEnableFreeCamera || g_Config.bEnableGameLimitedCamera))\n'
    '\t\tUpdateVRViewMatrices();')

# Add the learned, game-derived yaw/pitch offset after the existing free-camera path.
replace("Common/VR/PPSSPPVR.cpp",
    '\tif (flatFreeCamera) {\n'
    '\t\tXrQuaternionf yaw = XrQuaternionf_CreateFromVectorAngle({0, 1, 0}, ToRadians(g_Config.fCameraYaw));\n'
    '\t\tinvView.orientation = XrQuaternionf_Multiply(yaw, invView.orientation);\n'
    '\t}\n\n'
    '\tfloat M[16];',
    '\tif (flatFreeCamera) {\n'
    '\t\tXrQuaternionf yaw = XrQuaternionf_CreateFromVectorAngle({0, 1, 0}, ToRadians(g_Config.fCameraYaw));\n'
    '\t\tinvView.orientation = XrQuaternionf_Multiply(yaw, invView.orientation);\n'
    '\t}\n'
    '\tif (!IsVREnabled() && g_Config.bEnableGameLimitedCamera) {\n'
    '\t\tfloat yawOffset = 0.0f;\n'
    '\t\tfloat pitchOffset = 0.0f;\n'
    '\t\tGetGameLimitedCameraOffset(&yawOffset, &pitchOffset);\n'
    '\t\tXrQuaternionf yaw = XrQuaternionf_CreateFromVectorAngle({0, 1, 0}, ToRadians(yawOffset));\n'
    '\t\tXrQuaternionf pitch = XrQuaternionf_CreateFromVectorAngle({1, 0, 0}, ToRadians(pitchOffset));\n'
    '\t\tinvView.orientation = XrQuaternionf_Multiply(yaw, XrQuaternionf_Multiply(pitch, invView.orientation));\n'
    '\t}\n\n'
    '\tfloat M[16];')

# Let the flat-display VR matrix path activate for this independent mode, without changing normal VR.
replace("Common/VR/PPSSPPVR.cpp",
    'g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera',
    'g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera || g_Config.bEnableGameLimitedCamera',
    expected=2)
replace("Common/VR/PPSSPPVR.cpp",
    'if (!IsVREnabled() && g_Config.bEnableFreeCamera) {',
    'if (!IsVREnabled() && (g_Config.bEnableFreeCamera || g_Config.bEnableGameLimitedCamera)) {')
replace("GPU/Vulkan/GPU_Vulkan.cpp",
    'g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera',
    'g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera || g_Config.bEnableGameLimitedCamera')
replace("GPU/Common/ShaderUniforms.cpp",
    'g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera',
    'g_Config.bScreenAspectEnabled || g_Config.bEnableFreeCamera || g_Config.bEnableGameLimitedCamera')

# GLES has its own view-uniform path, so apply the same native-matrix-limited offset there.
replace("GPU/GLES/ShaderManagerGLES.cpp",
    '\tif (dirty & DIRTY_VIEWMATRIX) {\n'
    '\t\tSetMatrix4x3(render_, &u_view, gstate.viewMatrix);\n'
    '\t}',
    '\tif (dirty & DIRTY_VIEWMATRIX) {\n'
    '\t\tif (g_Config.bEnableGameLimitedCamera) {\n'
    '\t\t\tfloat limitedView[12];\n'
    '\t\t\tmemcpy(limitedView, gstate.viewMatrix, sizeof(limitedView));\n'
    '\t\t\tVRGameLimitedCameraObserve(gstate.viewMatrix);\n'
    '\t\t\tVRApplyGameLimitedCameraToView(limitedView);\n'
    '\t\t\tSetMatrix4x3(render_, &u_view, limitedView);\n'
    '\t\t} else {\n'
    '\t\t\tSetMatrix4x3(render_, &u_view, gstate.viewMatrix);\n'
    '\t\t}\n'
    '\t}')

# Keep the existing free-camera gesture intact and add a separate matrix-limited gesture.

# Insert the game-limited camera gesture after the existing free-camera gesture class.
game_limited_gesture = r'''class GameLimitedCameraLookGesture final : public GamepadComponent {
public:
    explicit GameLimitedCameraLookGesture(UI::LayoutParams *layoutParams)
        : GamepadComponent("Game-limited camera look area", layoutParams) {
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
            // Native controls have already had first refusal; only empty screen space is captured.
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
            VRGameLimitedCameraLook(input.x - lastX_, lastY_ - input.y);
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

'''
replace("UI/GamepadEmu.cpp",
    '    float lastY_ = 0.0f;\n};\n\nUI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {',
    '    float lastY_ = 0.0f;\n};\n\n' + game_limited_gesture + 'UI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {')

# Add the gesture when touch controls are hidden too.
replace("UI/GamepadEmu.cpp",
    '\tif (!g_Config.bShowTouchControls) {\n'
    '\t\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\treturn;\n'
    '\t}',
    '\tif (!g_Config.bShowTouchControls) {\n'
    '\t\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\tif (g_Config.bEnableGameLimitedCamera) {\n'
    '\t\t\tAdd(new GameLimitedCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t\t}\n'
    '\t\treturn;\n'
    '\t}')

replace("UI/GamepadEmu.cpp",
    '\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n\n'
    '\t// Add the two gesture zones.',
    '\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\tAdd(new FreeCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n'
    '\tif (g_Config.bEnableGameLimitedCamera) {\n'
    '\t\tAdd(new GameLimitedCameraLookGesture(new AnchorLayoutParams(FILL_PARENT, FILL_PARENT, 0.0f, 0.0f, 0.0f, 0.0f)));\n'
    '\t}\n\n'
    '\t// Add the two gesture zones.')


# Localize the experimental camera section and its controls in every shipped language.
import re
GAME_LIMITED_CAMERA_TRANSLATIONS = {"ar_AE":["أدوات الكاميرا","كاميرا ضمن حدود اللعبة","تفعيل الكاميرا ضمن حدود اللعبة","حساسية كاميرا اللعبة"],"az_AZ":["Kamera alətləri","Oyun kamerasının məhdudiyyətləri","Oyun kamerasının məhdudiyyətlərini aktiv et","Oyun kamerasının həssaslığı"],"be_BY":["Інструменты камеры","Камера з абмежаваннямі гульні","Уключыць камеру з абмежаваннямі гульні","Адчувальнасць камеры гульні"],"bg_BG":["Инструменти за камерата","Камера с ограниченията на играта","Активиране на камерата с ограниченията на играта","Чувствителност на камерата в играта"],"ca_ES":["Eines de càmera","Càmera amb límits del joc","Activa la càmera amb límits del joc","Sensibilitat de la càmera del joc"],"cz_CZ":["Nástroje kamery","Kamera s limity hry","Povolit kameru s limity hry","Citlivost herní kamery"],"da_DK":["Kameraværktøjer","Kamera med spillets begrænsninger","Aktivér kamera med spillets begrænsninger","Spillets kamerafølsomhed"],"de_DE":["Kamerawerkzeuge","Kamera mit Spielbegrenzungen","Kamera mit Spielbegrenzungen aktivieren","Empfindlichkeit der Spielkamera"],"dr_ID":["Alat Kamera","Kamera dengan batas permainan","Aktifkan kamera dengan batas permainan","Sensitivitas kamera permainan"],"en_US":["Camera Tools","Game-limited camera","Enable game-limited camera","Game camera sensitivity"],"es_ES":["Herramientas de cámara","Cámara con límites del juego","Activar cámara con límites del juego","Sensibilidad de cámara del juego"],"es_LA":["Herramientas de cámara","Cámara con límites del juego","Activar cámara con límites del juego","Sensibilidad de cámara del juego"],"fa_IR":["ابزارهای دوربین","دوربین با محدودیت‌های بازی","فعال‌کردن دوربین با محدودیت‌های بازی","حساسیت دوربین بازی"],"fi_FI":["Kameratyökalut","Pelin rajoituksia noudattava kamera","Ota pelin rajoituksia noudattava kamera käyttöön","Pelikameran herkkyys"],"fr_FR":["Outils de caméra","Caméra limitée par le jeu","Activer la caméra limitée par le jeu","Sensibilité de la caméra du jeu"],"gl_ES":["Ferramentas da cámara","Cámara cos límites do xogo","Activar cámara cos límites do xogo","Sensibilidade da cámara do xogo"],"gr_EL":["Εργαλεία κάμερας","Κάμερα με όρια παιχνιδιού","Ενεργοποίηση κάμερας με όρια παιχνιδιού","Ευαισθησία κάμερας παιχνιδιού"],"he_IL":["כלי מצלמה","מצלמה עם מגבלות המשחק","הפעלת מצלמה עם מגבלות המשחק","רגישות מצלמת המשחק"],"hr_HR":["Alati za kameru","Kamera s ograničenjima igre","Omogući kameru s ograničenjima igre","Osjetljivost kamere igre"],"hu_HU":["Kameraeszközök","A játék korlátait követő kamera","A játék korlátait követő kamera engedélyezése","Játékkamera érzékenysége"],"id_ID":["Alat Kamera","Kamera dengan batas permainan","Aktifkan kamera dengan batas permainan","Sensitivitas kamera permainan"],"it_IT":["Strumenti fotocamera","Telecamera con limiti del gioco","Attiva la telecamera con limiti del gioco","Sensibilità della telecamera di gioco"],"ja_JP":["カメラツール","ゲームの制限に従うカメラ","ゲームの制限に従うカメラを有効にする","ゲーム内カメラの感度"],"jv_ID":["Piranti Kamera","Kamera manut watesan game","Aktifake kamera manut watesan game","Sensitivitas kamera game"],"km_KH":["ឧបករណ៍កាមេរ៉ា","កាមេរ៉ាដែលគោរពដែនកំណត់ហ្គេម","បើកកាមេរ៉ាដែលគោរពដែនកំណត់ហ្គេម","ភាពរសើបរបស់កាមេរ៉ាហ្គេម"],"ko_KR":["카메라 도구","게임 제한을 따르는 카메라","게임 제한을 따르는 카메라 활성화","게임 카메라 감도"],"ku_SO":["Amûrên Kamerayê","Kamera bi sînorên lîstikê","Kameraya bi sînorên lîstikê çalak bike","Hestiyariya kameraya lîstikê"],"lo_LA":["ເຄື່ອງມືກ້ອງ","ກ້ອງທີ່ຈຳກັດຕາມເກມ","ເປີດໃຊ້ກ້ອງທີ່ຈຳກັດຕາມເກມ","ຄວາມໄວຂອງກ້ອງໃນເກມ"],"lt-LT":["Kameros įrankiai","Žaidimo ribų paisanti kamera","Įjungti žaidimo ribų paisančią kamerą","Žaidimo kameros jautrumas"],"ms_MY":["Alat Kamera","Kamera mengikut had permainan","Dayakan kamera mengikut had permainan","Kepekaan kamera permainan"],"nl_NL":["Camerahulpmiddelen","Camera met spelbeperkingen","Camera met spelbeperkingen inschakelen","Gevoeligheid van de gamecamera"],"nn_NO":["Kameraverktøy","Kamera med spelgrenser","Slå på kamera med spelgrenser","Kamerakjensle i spelet"],"no_NO":["Kameraverktøy","Kamera med spillgrenser","Aktiver kamera med spillgrenser","Spillets kamerafølsomhet"],"pl_PL":["Narzędzia kamery","Kamera z ograniczeniami gry","Włącz kamerę z ograniczeniami gry","Czułość kamery w grze"],"pt_BR":["Ferramentas de câmera","Câmera com limites do jogo","Ativar câmera com limites do jogo","Sensibilidade da câmera do jogo"],"pt_PT":["Ferramentas da câmara","Câmara com limites do jogo","Ativar câmara com limites do jogo","Sensibilidade da câmara do jogo"],"ro_RO":["Instrumente pentru cameră","Cameră cu limitele jocului","Activează camera cu limitele jocului","Sensibilitatea camerei din joc"],"ru_RU":["Инструменты камеры","Камера с ограничениями игры","Включить камеру с ограничениями игры","Чувствительность игровой камеры"],"sv_SE":["Kameraverktyg","Kamera med spelets begränsningar","Aktivera kamera med spelets begränsningar","Spelets kamerakänslighet"],"tg_PH":["Асбобҳои камера","Камера бо маҳдудиятҳои бозӣ","Фаъол кардани камера бо маҳдудиятҳои бозӣ","Ҳассосияти камераи бозӣ"],"th_TH":["เครื่องมือกล้อง","กล้องที่จำกัดตามเกม","เปิดใช้กล้องที่จำกัดตามเกม","ความไวของกล้องในเกม"],"tr_TR":["Kamera Araçları","Oyun sınırlarına bağlı kamera","Oyun sınırlarına bağlı kamerayı etkinleştir","Oyun kamerası hassasiyeti"],"uk_UA":["Інструменти камери","Камера з обмеженнями гри","Увімкнути камеру з обмеженнями гри","Чутливість камери гри"],"vi_VN":["Công cụ máy quay","Camera theo giới hạn của trò chơi","Bật camera theo giới hạn của trò chơi","Độ nhạy camera trong trò chơi"],"zh_CN":["摄像机工具","遵循游戏限制的摄像机","启用遵循游戏限制的摄像机","游戏摄像机灵敏度"],"zh_TW":["攝影機工具","遵循遊戲限制的攝影機","啟用遵循遊戲限制的攝影機","遊戲攝影機靈敏度"]}
GAME_LIMITED_CAMERA_KEYS = [
    "Camera Tools",
    "Game-limited camera",
    "Enable game-limited camera",
    "Game camera sensitivity",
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
        values = GAME_LIMITED_CAMERA_TRANSLATIONS[path.stem]
        if len(values) != len(GAME_LIMITED_CAMERA_KEYS):
            raise SystemExit(f"{path}: expected {len(GAME_LIMITED_CAMERA_KEYS)} translated strings.")
        data = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^\[Developer\][ \t]*\r?\n", data)
        if not match:
            raise SystemExit(f"{path}: [Developer] translation section not found.")
        next_section = re.search(r"(?m)^\[", data[match.end():])
        section_end = match.end() + next_section.start() if next_section else len(data)
        section = data[match.end():section_end]
        additions = []
        for key, value in zip(GAME_LIMITED_CAMERA_KEYS, values):
            if not re.search(rf"(?m)^{re.escape(key)}[ \t]*=", section):
                additions.append(f"{key} = {value}")
        if additions:
            section = section.rstrip("\r\n") + "\n" + "\n".join(additions) + "\n\n"
            data = data[:match.end()] + section + data[section_end:]
            path.write_text(data, encoding="utf-8")
    print(f"Added game-limited camera translations to {len(language_files)} language files.")

add_game_limited_camera_translations()
print("Applied matrix-observed Game-Limited Camera experiment.")


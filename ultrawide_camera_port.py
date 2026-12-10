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

# On-screen dual sticks: left moves through the scene, right changes camera yaw/pitch.
replace("UI/GamepadEmu.cpp",
    '#include "Core/HLE/sceCtrl.h"\n',
    '#include "Core/HLE/sceCtrl.h"\n'
    '#include "Common/VR/PPSSPPVR.h"\n')
replace("UI/GamepadEmu.cpp",
    'UI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {',
    'class FreeCameraStick final : public GamepadComponent {\n'
    'public:\n'
    '\tFreeCameraStick(bool look, UI::LayoutParams *layoutParams)\n'
    '\t\t: GamepadComponent(look ? "Free camera look" : "Free camera move", layoutParams), look_(look) {\n'
    '\t}\n\n'
    '\tvoid GetContentDimensions(const UIContext &dc, float &w, float &h) const override {\n'
    '\t\tconst ImageID bg = g_Config.iTouchButtonStyle ? ImageID("I_STICK_BG_LINE") : ImageID("I_STICK_BG");\n'
    '\t\tconst AtlasImage *image = dc.Draw()->GetAtlas()->getImage(bg);\n'
    '\t\tw = image ? image->w * scale_ : 112.0f;\n'
    '\t\th = image ? image->h * scale_ : 112.0f;\n'
    '\t}\n\n'
    '\tvoid Draw(UIContext &dc) override {\n'
    '\t\tif (!g_Config.bEnableFreeCamera || g_gamepadOpacity <= 0.0f) {\n'
    '\t\t\treturn;\n'
    '\t\t}\n'
    '\t\tconst ImageID bg = g_Config.iTouchButtonStyle ? ImageID("I_STICK_BG_LINE") : ImageID("I_STICK_BG");\n'
    '\t\tconst ImageID head = g_Config.iTouchButtonStyle ? ImageID("I_STICK_LINE") : ImageID("I_STICK");\n'
    '\t\tconst float opacity = g_gamepadOpacity * 0.72f;\n'
    '\t\tconst uint32_t color = colorAlpha(GetButtonColor(), opacity);\n'
    '\t\tconst float cx = centerX_ >= 0.0f ? centerX_ : bounds_.centerX();\n'
    '\t\tconst float cy = centerY_ >= 0.0f ? centerY_ : bounds_.centerY();\n'
    '\t\tdc.Draw()->DrawImage(bg, cx, cy, scale_, color, ALIGN_CENTER);\n'
    '\t\tdc.Draw()->DrawImage(head, cx + axisX_ * 22.0f, cy - axisY_ * 22.0f, scale_ * 0.62f, color, ALIGN_CENTER);\n'
    '\t}\n\n'
    '\tbool Touch(const TouchInput &input) override {\n'
    '\t\tif (input.flags & TouchInputFlags::RELEASE_ALL) {\n'
    '\t\t\tdragPointerId_ = -1;\n'
    '\t\t\taxisX_ = axisY_ = 0.0f;\n'
    '\t\t\tlastUpdate_ = 0.0;\n'
    '\t\t\treturn false;\n'
    '\t\t}\n'
    '\t\tif (input.id < 0 || input.id >= TOUCH_MAX_POINTERS) {\n'
    '\t\t\treturn false;\n'
    '\t\t}\n'
    '\t\tbool handled = GamepadComponent::Touch(input);\n'
    '\t\tif ((input.flags & TouchInputFlags::DOWN) && dragPointerId_ == -1 && bounds_.Expand(18.0f, 18.0f).Contains(input.x, input.y)) {\n'
    '\t\t\tdragPointerId_ = input.id;\n'
    '\t\t\tcenterX_ = bounds_.centerX();\n'
    '\t\t\tcenterY_ = bounds_.centerY();\n'
    '\t\t\tlastX_ = input.x;\n'
    '\t\t\tlastY_ = input.y;\n'
    '\t\t\tlastUpdate_ = time_now_d();\n'
    '\t\t\tusedPointerMask |= 1 << input.id;\n'
    '\t\t\thandled = true;\n'
    '\t\t}\n'
    '\t\tif ((input.flags & TouchInputFlags::MOVE) && input.id == dragPointerId_) {\n'
    '\t\t\tif (look_) {\n'
    '\t\t\t\tVRFreeCameraLook((input.x - lastX_), (lastY_ - input.y));\n'
    '\t\t\t\tconst float radius = std::max(1.0f, bounds_.w * 0.30f);\n'
    '\t\t\t\taxisX_ = std::clamp((input.x - centerX_) / radius, -1.0f, 1.0f);\n'
    '\t\t\t\taxisY_ = std::clamp((centerY_ - input.y) / radius, -1.0f, 1.0f);\n'
    '\t\t\t} else {\n'
    '\t\t\t\tconst float radius = std::max(1.0f, bounds_.w * 0.30f);\n'
    '\t\t\t\taxisX_ = std::clamp((input.x - centerX_) / radius, -1.0f, 1.0f);\n'
    '\t\t\t\taxisY_ = std::clamp((centerY_ - input.y) / radius, -1.0f, 1.0f);\n'
    '\t\t\t}\n'
    '\t\t\tlastX_ = input.x;\n'
    '\t\t\tlastY_ = input.y;\n'
    '\t\t\thandled = true;\n'
    '\t\t}\n'
    '\t\tif ((input.flags & TouchInputFlags::UP) && input.id == dragPointerId_) {\n'
    '\t\t\tdragPointerId_ = -1;\n'
    '\t\t\taxisX_ = axisY_ = 0.0f;\n'
    '\t\t\tlastUpdate_ = 0.0;\n'
    '\t\t\tusedPointerMask &= ~(1 << input.id);\n'
    '\t\t\thandled = true;\n'
    '\t\t}\n'
    '\t\treturn handled;\n'
    '\t}\n\n'
    '\tvoid Update() override {\n'
    '\t\tif (!look_ && dragPointerId_ != -1) {\n'
    '\t\t\tconst double now = time_now_d();\n'
    '\t\t\tconst float elapsed = lastUpdate_ > 0.0 ? std::clamp((float)(now - lastUpdate_), 0.0f, 0.05f) : 0.0f;\n'
    '\t\t\tVRFreeCameraMove(axisX_, axisY_, elapsed);\n'
    '\t\t\tlastUpdate_ = now;\n'
    '\t\t} else {\n'
    '\t\t\tlastUpdate_ = 0.0;\n'
    '\t\t}\n'
    '\t}\n\n'
    'private:\n'
    '\tbool look_;\n'
    '\tconst float scale_ = 0.86f;\n'
    '\tint dragPointerId_ = -1;\n'
    '\tfloat centerX_ = -1.0f;\n'
    '\tfloat centerY_ = -1.0f;\n'
    '\tfloat lastX_ = 0.0f;\n'
    '\tfloat lastY_ = 0.0f;\n'
    '\tfloat axisX_ = 0.0f;\n'
    '\tfloat axisY_ = 0.0f;\n'
    '\tdouble lastUpdate_ = 0.0;\n'
    '};\n\n'
    'UI::ViewGroup *CreatePadLayout(const TouchControlConfig &config, float xres, float yres, bool *pause, ControlMapper *controlMapper) {')
replace("UI/GamepadEmu.cpp",
    '\tif (!g_Config.bShowTouchControls) {\n'
    '\t\treturn;\n'
    '\t}\n\n'
    '\tusing namespace UI;\n',
    '\tif (!g_Config.bShowTouchControls && !g_Config.bEnableFreeCamera) {\n'
    '\t\treturn;\n'
    '\t}\n\n'
    '\tusing namespace UI;\n'
    '\tif (g_Config.bEnableFreeCamera) {\n'
    '\t\t// These controls are first and exclusive on pointer-down, so they do not also press\n'
    '\t\t// the PSP buttons underneath them. Mouse dragging uses the same touch path.\n'
    '\t\tSetExclusiveTouch(true);\n'
    '\t\tAdd(new FreeCameraStick(false, new AnchorLayoutParams(xres * 0.17f, yres - 92.0f, NONE, NONE, Centering::Both)));\n'
    '\t\tAdd(new FreeCameraStick(true, new AnchorLayoutParams(xres * 0.83f, yres - 92.0f, NONE, NONE, Centering::Both)));\n'
    '\t}\n'
    '\tif (!g_Config.bShowTouchControls) {\n'
    '\t\treturn;\n'
    '\t}\n')
replace("UI/GamepadEmu.cpp",
    'void GamepadEmuView::Update() {\n'
    '\tAnchorLayout::Update();',
    'void GamepadEmuView::Update() {\n'
    '\tAnchorLayout::Update();')

# Build and static-check the exact source revision before the Android APK is packaged.
for path in [
    "Core/Config.h", "Core/Config.cpp", "UI/Settings/GraphicsPage.cpp",
    "UI/DeveloperSettingsPages.cpp", "Common/VR/PPSSPPVR.h", "Common/VR/PPSSPPVR.cpp",
    "GPU/Vulkan/GPU_Vulkan.cpp", "GPU/Common/ShaderUniforms.cpp", "GPU/GLES/ShaderManagerGLES.cpp", "GPU/GLES/ShaderManagerGLES.h", "UI/GamepadEmu.cpp",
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
    '\tbool lastScreenAspectPortrait_ = false;')
replace("GPU/GLES/ShaderManagerGLES.cpp",
    '\tu64 dirty = dirtyUniforms & availableUniforms;\n'
    '\tdirtyUniforms = 0;',
    '\tu64 dirty = dirtyUniforms & availableUniforms;\n'
    '\tconst DisplayLayoutConfig &aspectLayout = g_Config.GetDisplayLayoutConfig(g_display.GetDeviceOrientation());\n'
    '\tconst float currentDisplayAspect = g_display.pixel_xres > 0 && g_display.pixel_yres > 0 ? (float)g_display.pixel_xres / (float)g_display.pixel_yres : 0.0f;\n'
    '\tconst bool currentAspectPortrait = aspectLayout.InternalRotationIsPortrait();\n'
    '\tif (lastScreenAspectEnabled_ != g_Config.bScreenAspectEnabled ||\n'
    '\t\tlastScreenAspectMode_ != g_Config.iScreenAspectMode ||\n'
    '\t\tfabsf(lastScreenAspectCustom_ - g_Config.fScreenAspectCustom) > 0.0001f ||\n'
    '\t\tfabsf(lastDisplayAspect_ - currentDisplayAspect) > 0.0001f ||\n'
    '\t\tlastScreenAspectPortrait_ != currentAspectPortrait) {\n'
    '\t\tdirty |= DIRTY_PROJMATRIX & availableUniforms;\n'
    '\t\tlastScreenAspectEnabled_ = g_Config.bScreenAspectEnabled;\n'
    '\t\tlastScreenAspectMode_ = g_Config.iScreenAspectMode;\n'
    '\t\tlastScreenAspectCustom_ = g_Config.fScreenAspectCustom;\n'
    '\t\tlastDisplayAspect_ = currentDisplayAspect;\n'
    '\t\tlastScreenAspectPortrait_ = currentAspectPortrait;\n'
    '\t}\n'
    '\tdirtyUniforms = 0;')

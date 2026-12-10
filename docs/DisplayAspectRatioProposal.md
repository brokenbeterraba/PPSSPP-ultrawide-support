# Display aspect ratio — implementation note for PPSSPP

## Status

Implementation is in the fork and is being rebuilt against the current upstream source. The Android build and the runtime behavior on real devices are not yet fully validated. This is a proposal for review, not a claim that the feature is ready to merge.

- Upstream base: `hrydgard/ppsspp` commit `9df234450ea58f1505a5b73f4efa79b4202ebd04`
- Feature label: **Screen aspect ratio**
- UI location: **Graphics → Display**, alongside the existing display options (including VSync)
- Modes: Automatic and Custom
- Custom target aspect range: 0.5–4.0

## Goal

Adjust the 3D perspective projection to use the active display aspect ratio. The feature should reveal more of the scene rather than stretch or crop the rendered image. Perspective-only checks keep 2D drawing and HUD projection unchanged.

## Automatic aspect calculation

The automatic mode reads the current output dimensions from `g_display.pixel_xres` and `g_display.pixel_yres`. It chooses the PSP's native aspect from the active `DisplayLayoutConfig`:

- Landscape internal rotation: 480:272
- Portrait internal rotation: 272:480

This distinction matters: comparing a portrait viewport against the landscape 480:272 ratio applies expansion to the wrong axis and can make the scene appear flattened. The projection is adjusted horizontally for wider targets and vertically for narrower targets.

## Rendering backends

### Vulkan

The implementation reuses PPSSPP's existing VR projection/uniform path. It does not create a new VR camera, OpenXR session, or headset dependency for ordinary 2D display use.

### OpenGL / GLES

The current PPSSPP source uploads the projection matrix directly in `ShaderManagerGLES::UpdateUniforms`. The port applies the same perspective adjustment to that matrix before it is uploaded as `u_proj`. This path does not depend on Vulkan's `GPU_USE_VIRTUAL_REALITY` uniform block.

OpenGL also tracks the aspect setting, output ratio, and portrait/landscape layout per linked shader. When one changes, it marks `DIRTY_PROJMATRIX` so automatic mode can respond to display resizing and rotation even if the game has not changed its projection matrix.

## Main source files touched

- `Core/Config.h`, `Core/Config.cpp` — persisted settings
- `UI/Settings/GraphicsPage.cpp` — setting inside the existing Display section
- `Common/VR/PPSSPPVR.h`, `Common/VR/PPSSPPVR.cpp` — shared projection helper and existing VR-path integration
- `GPU/Vulkan/GPU_Vulkan.cpp`, `GPU/Common/ShaderUniforms.cpp` — Vulkan path and HUD handling
- `GPU/GLES/ShaderManagerGLES.cpp`, `GPU/GLES/ShaderManagerGLES.h` — OpenGL/GLES projection upload and dynamic refresh
- `UI/DeveloperSettingsPages.cpp`, `UI/GamepadEmu.cpp` — separate Camera Tools feature; not part of the aspect-ratio control

## Historical OpenGL investigation

The historical fork revision inspected for the earlier Extended View implementation explicitly gated that implementation to Vulkan. The current OpenGL/GLES integration therefore uses the backend's direct projection-uniform upload point instead of assuming the Vulkan VR uniform block exists.

## Validation still required

1. Build Android with the updated upstream base.
2. Test Automatic and Custom in Vulkan on landscape and portrait layouts.
3. Test the same cases in OpenGL/GLES.
4. Confirm that 2D UI/HUD remains stable and that no image stretching or cropping is introduced.
5. Test at least one 3D game on the Moto G60 and one lower-end device.

Translations are pending confirmation of the English UI wording. No real-device runtime result is claimed in this note.

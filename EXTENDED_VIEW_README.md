# PPSSPP Extended View (experimental)

Base: the PPSSPP source snapshot uploaded for Buildbot `v1.20.4-5631` (`g35d5a3a11c52`).

## What changed

- Added a game-settings page named **Proporção de tela**. Its temporary icon reuses the Graphics/display icon.
- Added an experimental perspective-frustum expansion path for the **Vulkan** renderer. It adjusts the projection matrix instead of stretching the rendered image.
- Added automatic aspect matching for landscape screens and a manual aspect-ratio multiplier. On wider landscape screens the visible horizontal field expands; on narrower landscape screens the vertical field expands.
- Added a 100–200% additional horizontal-view control.
- Added optional touch free-camera rotation: start a one-finger drag on an empty part of the game view. A touch that begins on a virtual gamepad control or clickable UI element stays with that control and does not rotate the camera.
- Renamed the existing maximum command-buffer choice to **Triple buffering (3 frames)**. PPSSPP already supports at most three frames in flight; this change does not add a fourth frame slot.

## How to try it

1. Select **Vulkan** as the Graphics backend and restart PPSSPP if it asks.
2. Open a game's settings and select **Proporção de tela**.
3. Enable **Ativar campo de visão ampliado**.
4. Leave **Preencher a tela automaticamente** enabled for automatic landscape aspect matching, or disable it and adjust the manual ratio. For a 21:9 viewport, the relative multiplier is about `1.32`.
5. Adjust **Ampliação horizontal adicional** from 100% to 200% to taste.
6. To rotate the view, enable **Câmera livre por toque**, then drag on an empty area away from virtual controls. Adjust sensitivity if needed.

Settings are per game. The free-camera yaw/pitch offsets reset when a game screen is constructed.

## Limitations and validation status

- This is an experimental camera/projection modification, not a reuse of the VR runtime or its swapchain. It applies a comparable frustum-expansion idea to normal Vulkan rendering.
- It only changes perspective 3D draws. 2D/orthographic draws are left alone. Game-specific projection hacks, unusual camera systems, and culling/pop-in can still produce artifacts or reveal missing objects.
- Free camera rotates the game's view matrix; it does not translate the camera or override game scripts. Some titles may immediately reset their view matrix or use custom camera logic.
- Automatic filling is currently intended for landscape display layouts. Portrait-oriented PSP games retain their original projection.
- C++ syntax-only checks passed for all modified C++ translation units. `git diff --check` passed.
- A full CMake configure/build could not complete because the uploaded source archive omits required git submodule contents (`ext/armips`, `ext/glslang`, and `ext/cpu_features`). Network access was unavailable to fetch them. Android SDK/NDK were also absent in the build environment, so no APK was produced and runtime behavior has not yet been tested.

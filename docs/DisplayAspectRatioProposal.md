# Display aspect ratio and free-camera input

## Status

The port is based on the official PPSSPP v2.0 release (`30ac244e064748164c2ea4a135a597761aa1ab63`). Android and Windows builds are automated; runtime validation on physical devices is still required.

## Display behavior

- **Graphics → Screen aspect ratio:** disabled, Automatic, or Custom.
- **Automatic:** follows the current output frame and orientation (phone, tablet, foldable phone, or PC monitor). Rotation and window-size changes must invalidate the projection so the next frame uses the new aspect ratio.
- **Custom:** uses the selected final display ratio.
- The output rectangle and 3D perspective are adjusted together. Automatic mode fills the available display area, including the former 16:9 side bars.
- The perspective reveals more of the 3D scene instead of stretching the rendered image.

## Camera and touch layout

- Free-camera look is a drag gesture on an unused area of the screen. The gesture view is inserted after PPSSPP's native touch controls, so it only captures pointers they have not claimed.
- Player movement reuses PPSSPP's native left analog. The extra right analog is hidden while free camera is enabled; no second virtual stick is drawn over the original controls.
- The default left analog position moves closer to the center (24% of screen width). Existing user-customized positions are preserved. The stick remains editable through PPSSPP's touch-control layout editor.
- Camera sensitivity remains configurable in **Developer Tools → Camera Tools**.

## Rendering integration

- **Vulkan:** reuses PPSSPP's existing VR view/projection matrix and uniform path. No new VR camera, headset runtime, or OpenXR session is created.
- **OpenGL/GLES:** applies the same perspective adjustment at the existing projection-uniform upload point in `GPU/GLES/ShaderManagerGLES.cpp`. The cache tracks both the output aspect and the physical device orientation, so portrait/landscape transitions and foldable-window changes refresh the projection even when the ratio itself is unchanged.
- **All display backends:** `GPU/Common/PresentationCommon.cpp` adjusts the final output rectangle so the rendered area and perspective use the same aspect ratio.

## Main files

- `Core/Config.h`, `Core/Config.cpp` — persisted aspect and camera settings.
- `UI/Settings/GraphicsPage.cpp`, `UI/DeveloperSettingsPages.cpp` — settings pages.
- `Common/VR/PPSSPPVR.h/.cpp` — common aspect helper and reused VR camera matrices.
- `GPU/Vulkan/GPU_Vulkan.cpp`, `GPU/GLES/ShaderManagerGLES.cpp/.h`, `GPU/Common/PresentationCommon.cpp` — renderer and final output rectangle.
- `UI/GamepadEmu.cpp` — empty-area look gesture and native analog layout.

## Attribution

The initial implementation was developed with assistance from Claude and ChatGPT, then reworked to remove duplicate analog controls, reuse PPSSPP's own touch and VR-matrix systems, and follow the project's existing source organization. Implementation notes and subsequent changes are maintained here and in the commit history on `main`.

## Validation still required

A successful Android build proves compilation, not runtime behavior. Test Automatic and Custom in Vulkan and OpenGL/GLES, portrait and landscape, the touch-control editor, and at least one game on a mid-range and a low-end Android device. No physical-device test is claimed yet.

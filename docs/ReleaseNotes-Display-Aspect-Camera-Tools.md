# PPSSPP — Screen Aspect Ratio & Camera Tools

## What changed

- Added **Screen aspect ratio** to Graphics settings.
- **Automatic** mode follows the current display aspect and orientation, including phones, tablets, foldables, and PC displays.
- Portrait/landscape changes explicitly invalidate the OpenGL/GLES projection cache, including orientation changes where the measured aspect ratio remains the same.
- **Custom** mode lets the player choose a target aspect ratio.
- Adjusts the 3D projection together with the final presentation area, revealing more of the scene rather than simply stretching the image.
- Added **Developer Tools → Camera Tools** with free-camera enable and sensitivity controls.
- Free-camera look uses drag gestures on unused screen space; existing native touch controls keep priority.
- Player movement continues to use PPSSPP's native left analog. The duplicate right-side camera stick is hidden while free camera is enabled.
- The default left analog is moved closer to the center only when it still has its stock position; customized layouts are preserved.
- Rendering reuses PPSSPP's existing camera/projection paths. No separate OpenXR session or headset runtime is introduced.

## Build targets

This repository's CI workflow builds from official PPSSPP v2.0-186-186:
- Android NormalOptimized APK (ARM64).
- Android LegacyOptimized APK (legacy ARM build).
- Windows x64 Release package.

The exact binaries and SHA-256 checksums are published as GitHub Actions artifacts for the corresponding successful workflow run.

## Base and validation

The port is applied to upstream PPSSPP commit `3df406eb02f10f593c234a93031108dc2fd05dc6`.

A successful compile/package validates build integrity, not gameplay behavior on physical devices. Vulkan and OpenGL/GLES, portrait/landscape, custom touch layouts, and representative games still require runtime testing.

## Credits

Implementation and iteration were assisted by Claude and ChatGPT. The port and its integration notes are maintained in this repository.

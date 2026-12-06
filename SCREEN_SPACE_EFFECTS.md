# Screen-space effects development

This branch adds independent PPSSPP post-processing entries intended to be combinable in the Shaders list.

## Added effects

- `TAA-ScreenSpace`: simple previous-presented-frame accumulation. It is intentionally not motion-vector TAA; ghosting is expected.
- `MotionBlur-Temporal`: five weighted samples from the previous presented frame along a local screen-space edge tangent. This is a lightweight image-space trail effect, not object motion-vector blur.
- `Snapdragon-GSR1`: GLSL 1.00 compatibility adaptation of Qualcomm's GSR1 mobile shader. The source's texture-gather operations are represented by ordinary texture2D samples so the PPSSPP post-shader translator can process it. This is not a byte-for-byte upstream Qualcomm shader and needs runtime visual/performance validation on Adreno.
- `FSR-RCAS`: now exposed as the combined FSR 1 chain, with EASU hidden as its parent stage.
- Spline36 and Sharp Bilinear now expose a strength slider.

## Temporal chain behavior

Temporal shaders are moved to the end of the selected post-shader chain while preserving their relative order. They share the existing previous-presented-frame texture. The current PPSSPP implementation retains one previous frame; the effects therefore do not provide independent multi-frame histories.

## Important limitations and validation

- TAA is frame accumulation without motion vectors, depth rejection, or disocclusion handling.
- Motion blur uses five spatial taps from one previous frame; it is not true per-object motion blur.
- The GSR1 compatibility shader replaces native textureGather with four texture2D samples. Validate its shader compilation, edge quality, and GPU cost on Vulkan/Adreno before treating it as production-ready.
- Verify temporal-history reset behavior on game changes, orientation changes, pause/resume, and graphics-device/context recreation.
- Compare output at 1x PSP internal rendering with native display output and the selectable 2x/3x output targets.
- Keep the ultrawide/extended-view implementation unchanged during these tests.

# PPSSPP post-processing pipeline

## Where effects run

Effects run inside PPSSPP's presentation path on the PSP game image, before PPSSPP's foreground overlay and UI are composed. This is not an Android screen-capture overlay. In-game HUD elements that belong to the PSP framebuffer are included.

## Effect ordering and coexistence

Passes are ordered as depth-dependent effects, spatial filters, then temporal filters. TAA and Motion Blur use independent two-frame histories, so both can be selected together. AO and screen-space shadows read the original game depth attachment when the active backend exposes it as a sampleable, non-multisampled texture.

## Temporal AA

TAA reconstructs the source image with a compact four-bilinear-fetch Catmull-Rom approximation, clips previous history against a 3x3 current-frame neighborhood in output-pixel space and rejects history using luminance and chroma difference. Its history buffer is separate from Motion Blur's history.

**Important limitation:** the final-image presentation API does not currently provide per-frame camera projection jitter or reliable per-object motion vectors. This is an image-space temporal stabilizer/upscale (TAAU-lite), not a full motion-vector TAA implementation. It can stabilize temporal shimmer and improve reconstruction, but cannot guarantee correct reprojection of rapidly moving objects. True TAA requires changes earlier in the GE render pipeline to inject subpixel jitter and provide motion data.

## Motion Blur

The active Motion Blur is the earlier frame-difference mask plus global directional eight-tap blur. The Lucas-Kanade experiment is not used. The existing controls retain their meanings: radius in output pixels, direction in degrees and strength. Slider limits are deliberately high for aggressive racing-game tests; extreme values can smear nearly the entire frame and increase GPU cost. The algorithm remains a global directional approximation, not per-object velocity blur.

The raw history is captured from the image immediately before the Motion Blur pass and allocated at that input image's dimensions. TAA history is allocated separately at its resolved output dimensions. This keeps both previous-frame textures aligned with the corresponding current pass when TAA and Motion Blur are chained.

## Ambient Occlusion

AO samples neighboring depth values when depth is available, then adds a color-cavity term. The fourth control independently adjusts edge darkness; depth orientation is passed in a separate uniform instead of consuming that slider. If the backend cannot expose the depth attachment, AO falls back to color-only cavity shading. That fallback darkens image creases but is not physically correct SSAO and cannot infer hidden geometry.

## Screen-space shadows (experimental)

The optional screen-space shadow pass ray-marches depth samples along a user-selected screen-space angle. Ray sample count controls quality/cost, while perpendicular samples soften the result. It passes the image through unchanged when depth sampling is unavailable.

This is **not a true 3D shadow map**. It is a depth-discontinuity/contact-shadow approximation limited to information visible in the current frame. It cannot correctly cast long shadows from arbitrary geometry, handle off-screen occluders, infer game light sources or reproduce shadows that require world-space normals and transforms. A generic, accurate shadow-map system for every PSP game would require interception of geometry draws and per-game lighting/transform interpretation; the final-image shader stage alone cannot provide that. The quality control is sample count, not a literal 64-pixel-to-8K shadow-map resolution.

## Internal and output resolution

Manual internal resolution (1x/2x/3x/4x) remains authoritative. Output-resolution reconstruction passes use source dimensions from `u_texelDelta` and destination viewport dimensions from `u_pixelDelta`. Upscalers use linear sampling; nearest sampling on an upscaler was a likely source of the previously reported pixelation.

## Validation

CI validates every selectable custom shader as GLSL ES 1.00 and as the Vulkan GLSL 4.50 translation, then builds and packages the Android APK and checksum. This catches shader syntax, C++ integration and packaging errors. It does not prove runtime depth-texture availability or visual quality on a physical GPU; those require on-device testing.

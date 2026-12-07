# PPSSPP post-processing pipeline

## Where effects run

Effects run inside PPSSPP's presentation path on the PSP game image, before PPSSPP's foreground overlay and UI are composed. This is not an Android screen-capture overlay. In-game HUD elements that belong to the PSP framebuffer are included.

## Effect ordering and coexistence

Passes are ordered as depth-dependent effects, spatial filters, then temporal filters. TAA and Motion Blur use independent two-frame histories, so both can be selected together. AO and the legacy screen-space shadow approximation read the original game depth attachment when the active backend exposes it as a sampleable, non-multisampled texture.

## Temporal AA

The current TAA path reconstructs with a compact four-fetch Catmull-Rom approximation, applies an edge-directed spatial smoothing pass, clips previous history against a 3x3 current-frame neighborhood in output-pixel space and rejects history using luminance/chroma difference.

**Important limitation:** this remains TAAU-lite. The final-image presentation stage does not provide per-frame camera projection jitter or reliable per-object motion vectors. Without subpixel jitter, repeated static frames do not contain new geometric coverage samples, so history accumulation alone cannot remove all static polygon-edge aliasing. The spatial edge filter is a practical mitigation, not a substitute for full TAA. A true solution needs jitter injection and motion/reprojection data earlier in the GE render pipeline.

## FXAA Edge

FXAA Edge estimates the local luma edge normal, then filters along the perpendicular edge tangent. It uses the output-pixel delta because it is an output-resolution pass. This corrects the earlier shader's tendency to sample directly across the edge normal, which could soften the wrong direction.

## Screen Edge Blur

Screen Edge Blur uses a gradual edge mask and a multi-radius weighted blur kernel. It changes sharpness, not brightness; it is not a dark vignette. The radius is measured in output pixels and the falloff controls how gradually the effect enters the edges.

## Motion Blur

The active Motion Blur remains the earlier frame-difference mask plus global directional eight-tap blur. The Lucas-Kanade experiment is not used. The existing controls retain their meanings: radius in output pixels, direction in degrees and strength. This remains a lightweight global approximation, not per-object velocity blur. Camera pitch/roll and objects moving in different directions cannot be reconstructed reliably from a single global angle. A proper per-object implementation needs motion vectors or a robust optical-flow stage, both of which are separate, higher-cost work.

## Ambient Occlusion

AO now has a direct 0..1 opacity control so the user can lower total darkening independently of radius and edge-darkness gain. The defaults are based on the user's preferred values: opacity 0.35, radius 9.88, cavity threshold 0.001 and edge darkness 2.92. Depth AO uses a small bilateral smoothing step: neighboring occlusion is averaged only when nearby depth values are similar, limiting blur bleed across walls and object silhouettes. The color-only fallback remains a cavity approximation, not physically correct SSAO.

## Shadow mapping research

The previous screen-space shadow shader is retained only as the legacy Speed approximation. It is not a true 3D shadow system and must not be presented as equivalent to MakeUp's shadow maps.

The MakeUp Ultra Fast source uses a dedicated shadow geometry pass. Its shadow vertex shader consumes engine-provided shadow projection/model-view matrices and per-entity metadata; its fragment shader writes the caster geometry into a shadow target. The lighting/deferred stage later samples that target. This relies on Minecraft/Iris/OptiFine interfaces that PPSSPP does not expose directly.

PPSSPP's PSP GE does have a transform-and-lighting stage with world, view and projection matrices, fixed-function lighting and a through mode that bypasses transform/lighting. However, this information is handled during GE draw processing. The presentation stage used by these post effects receives a color framebuffer and, on supported backends, its depth attachment; it does not receive each object's geometry, transform, material category or caster/receiver classification.

A robust shadow-map implementation therefore requires an earlier GE integration:
1. Capture/replay eligible geometry using the same vertex data, skinning and transforms as the original draw.
2. Render a depth-only shadow map from a configurable directional light; initially support one cascade and one manual light direction.
3. Reconstruct or carry receiver coordinates so the scene depth can be compared against that shadow map.
4. Add cascade splitting for longer view distances after a stable single-map path works.
5. Add PCF for baseline filtering, then PCSS for contact-hardening softness. VSM/EVSM are alternatives but require moment render targets and filtering, and need checks for light bleeding.
6. Expose light direction, shadow-map center/coverage, distance, map resolution, bias, softness/light size, strength and opacity. Clamp resolution to device limits and a memory budget.

An 8192x8192 32-bit depth image alone is about 256 MiB before additional buffers or multiple cascades; mobile devices may not support that texture size or memory budget. The UI may offer a 64-to-8192 target range only after the renderer can safely clamp to the actual device capability. 8K must remain an optional high-end setting, not a mobile guarantee.

## Internal and output resolution

Manual internal resolution (1x/2x/3x/4x) remains authoritative. Output-resolution reconstruction passes use source dimensions from u_texelDelta and destination viewport dimensions from u_pixelDelta. Upscalers use linear sampling; nearest sampling on an upscaler was a likely source of the previously reported pixelation.

## Validation

CI validates every selectable custom shader as GLSL ES 1.00 and as the Vulkan GLSL 4.50 translation, then builds and packages the Android APK and checksum. This catches shader syntax, C++ integration and packaging errors. It does not prove runtime depth-texture availability or visual quality on a physical GPU; those require on-device testing.

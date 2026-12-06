# Render pipeline and screen-space effects

## Output location

The effects run inside PPSSPP's presentation path, on the game image before the foreground overlay and PPSSPP-owned UI are composed. This avoids capturing or filtering the Android screen and keeps menus outside the effect path. In-game menus that are part of the PSP framebuffer are naturally included.

## Independent filters

- **FSR-EASU**: spatial upscaler. Input dimensions come from `u_texelDelta`; output viewport dimensions come from `u_pixelDelta`.
- **Snapdragon GSR 1**: Qualcomm's single-pass, 12-tap Lanczos-like edge-adaptive spatial upscaler. The GLSL ES 1.00 compatibility shader replaces `textureGather` with four regular texture samples so it can pass through PPSSPP's post-shader translator. Qualcomm's BSD-3-Clause notice is in `licenses/Snapdragon-GSR1-BSD-3-Clause.txt`.
- **FSR-RCAS**: the AMD RCAS 5-tap robust contrast-adaptive sharpening pass, now ported from the official `ffx_fsr1.h` 32-bit implementation to GLSL ES 1.00. It does not scale and should be chained after EASU/GSR. Its control is expressed in sharpness-reduction stops.
- **Temporal AA (screen-space)**: a history resolve with 3x3 neighborhood clipping and luminance-based rejection. It is deliberately separate from motion blur.
- **Motion Blur (temporal screen directional)**: compares the current image with the previous raw frame to build a changed-pixel mask, then samples symmetrically along a user-selected global shutter direction only in changed regions. The radius is measured in destination pixels. It does not estimate per-object vectors or infer the actual direction of each object's movement; it is a screen-space approximation, not true velocity-buffer motion blur.
- **Ambient Occlusion (depth-assisted)**: samples the displayed PSP framebuffer depth attachment when the active backend can expose it as a texture, estimates local occlusion from neighboring depth values, and adds a smaller color-crease term. It falls back to color-only cavity shading for RAM-displayed frames or backends without sampleable depth. It is screen-space depth AO, not full GTAO/HBAO, because normals and world-space reconstruction are not supplied.

Only one temporal effect can be active at a time because the current PPSSPP presentation manager owns one two-frame history ring. TAA and Motion Blur are separate choices; selecting both does not create a combined preset. Spatial filters such as AO and EASU/RCAS can be chained before the selected temporal effect.

## Temporal limitations

The current PPSSPP final-image interface does not provide camera jitter or a complete motion-vector buffer to presentation shaders. As a result, the TAA filter in this branch is an image-space temporal stabilizer, not a full motion-vector TAA implementation. It clips history to current neighborhood colors to reduce trails, but moving objects can still ghost. A true high-quality TAA would require injecting per-frame subpixel jitter before game rendering and supplying motion vectors or a reliable reprojection stage. The AO pass can sample source-frame depth when available, but it does not receive normals or world-space reconstruction data.

MakeUp Ultra Fast's motion blur and AO implementations were inspected as references. Its motion blur relies on velocity and depth inputs, which PPSSPP's final-image path does not provide as motion vectors. Its depth-based AO informed this pass: the PPSSPP source framebuffer depth attachment is sampled when the active renderer supports depth textures, with a color-only fallback for RAM frames or unsupported backends. The implementation remains screen-space and does not reconstruct normals. No MakeUp shader source code is copied into this branch.

## Internal and output resolution

Manual internal resolution is respected when an upscaler is enabled, including when a spatial filter precedes it. The render-resolution calculation only falls back to native 1x for an automatically selected resolution with a leading upscaler; explicit 2x/3x/4x selections remain intact. The post-shader builder no longer forces a preceding pass back to native 1x. EASU receives the real destination viewport size instead of incorrectly reusing source dimensions. GSR1's output coordinates are also declared before first use.

## Validation

The CI now runs glslangValidator against the six selectable screen-space filters in GLSL ES 1.00 and against a Vulkan GLSL 4.50 translation matching PPSSPP's line-based converter, linking each fragment shader with the standard fullscreen vertex shader. Android APK compilation then verifies C++ integration and packaging. This catches portable shader syntax and translation errors, but does not prove that every mobile driver accepts the shaders; runtime logs and on-device visual tests are still required.

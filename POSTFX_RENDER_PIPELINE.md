# Render pipeline and screen-space effects

## Output location

The effects run inside PPSSPP's presentation path, on the game image before the foreground overlay and PPSSPP-owned UI are composed. This avoids capturing or filtering the Android screen and keeps menus outside the effect path. In-game menus that are part of the PSP framebuffer are naturally included.

## Independent filters

- **FSR-EASU**: spatial upscaler. Input dimensions come from `u_texelDelta`; output viewport dimensions come from `u_pixelDelta`.
- **Snapdragon GSR 1**: Qualcomm's single-pass, 12-tap Lanczos-like edge-adaptive spatial upscaler. The GLSL ES 1.00 compatibility shader replaces `textureGather` with four regular texture samples so it can pass through PPSSPP's post-shader translator. Qualcomm's BSD-3-Clause notice is in `licenses/Snapdragon-GSR1-BSD-3-Clause.txt`.
- **FSR-RCAS**: the AMD RCAS 5-tap robust contrast-adaptive sharpening pass, now ported from the official `ffx_fsr1.h` 32-bit implementation to GLSL ES 1.00. It does not scale and should be chained after EASU/GSR. Its control is expressed in sharpness-reduction stops.
- **Temporal AA (screen-space)**: a history resolve with 3x3 neighborhood clipping and luminance-based rejection. It is deliberately separate from motion blur.
- **Motion Blur (Lucas-Kanade smooth)**: estimates a local 2D motion field from the current and previous raw game frames with a 3x3 Lucas-Kanade least-squares window, solves a regularized flow vector, rejects weak/occluded estimates using texture, residual and warp confidence, then integrates 4-8 samples symmetrically along the estimated local motion direction. Shutter strength and maximum radius are independent controls; radius is measured in output pixels. This removes the old global-angle blur and the flickering raw frame-difference mask. It is still screen-space optical flow, not engine-provided object velocity, so it can struggle with disocclusion, low-texture surfaces and large camera cuts.
- **Ambient Occlusion (depth-assisted)**: samples the displayed PSP framebuffer depth attachment when the active backend can expose it as a texture, estimates local occlusion from neighboring depth values, and adds a smaller color-crease term. It falls back to color-only cavity shading for RAM-displayed frames or backends without sampleable depth. It is screen-space depth AO, not full GTAO/HBAO, because normals and world-space reconstruction are not supplied.

Only one temporal effect can be active at a time because the current PPSSPP presentation manager owns one two-frame history ring. TAA and Motion Blur are separate choices; selecting both does not create a combined preset. Spatial filters such as AO and EASU/RCAS can be chained before the selected temporal effect.

## Temporal limitations

The current PPSSPP final-image interface does not provide camera jitter or a complete motion-vector buffer to presentation shaders. As a result, the TAA filter in this branch is an image-space temporal stabilizer, not a full motion-vector TAA implementation. It clips history to current neighborhood colors to reduce trails, but moving objects can still ghost. A true high-quality TAA would require injecting per-frame subpixel jitter before game rendering and supplying motion vectors or a reliable reprojection stage. The AO pass can sample source-frame depth when available, but it does not receive normals or world-space reconstruction data.

MakeUp Ultra Fast's motion blur, temporal AA and AO implementations were inspected as references. Its motion blur integrates samples along a velocity vector and uses depth to protect the hand/foreground; its TAA clips history to a current-frame neighborhood. PPSSPP's final-image path does not expose engine motion vectors or object IDs, so this branch estimates local optical flow from two color frames instead. CShade's hierarchical Lucas-Kanade pipeline was also studied for its motion estimation, temporal smoothing, frame-rate-aware blur and debug views. This branch uses a compact single-pass 3x3 Lucas-Kanade approximation rather than copying either project's shader source. MakeUp Ultra Fast is LGPL-3.0-or-later; CShade is BSD-3-Clause. Their code is not copied into this implementation. MakeUp informed the sample-along-velocity approach; CShade informed the optical-flow and confidence approach.

## Internal and output resolution

Manual internal resolution is respected when an upscaler is enabled, including when a spatial filter precedes it. The render-resolution calculation only falls back to native 1x for an automatically selected resolution with a leading upscaler; explicit 2x/3x/4x selections remain intact. The post-shader builder no longer forces a preceding pass back to native 1x. EASU receives the real destination viewport size instead of incorrectly reusing source dimensions. GSR1's output coordinates are also declared before first use.

## Validation

The CI now runs glslangValidator against the six selectable screen-space filters in GLSL ES 1.00 and against a Vulkan GLSL 4.50 translation matching PPSSPP's line-based converter, linking each fragment shader with the standard fullscreen vertex shader. Android APK compilation then verifies C++ integration and packaging. This catches portable shader syntax and translation errors, but does not prove that every mobile driver accepts the shaders; runtime logs and on-device visual tests are still required.

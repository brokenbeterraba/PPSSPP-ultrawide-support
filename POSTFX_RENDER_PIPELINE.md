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


## December 7 follow-up corrections

- Render-resolution selection now scans the entire chain for spatial upscalers. This matters when depth-based AO is reordered ahead of GSR/FSR: an upscaler later in the chain still requires native-resolution input in automatic mode. Explicit manual internal-resolution choices remain untouched.
- Runtime pass construction applies the same depth → spatial → temporal ordering used by render-resolution calculation.
- Temporal passes force linear source sampling instead of inheriting a nearest-neighbor output flag. This allows the current image to be reconstructed at output resolution before temporal history is blended. The current TAA remains image-space only; it still has no camera jitter or engine motion vectors.
- Snapdragon GSR1 now uses PPSSPP's interpolated source UV directly, matching Qualcomm's source-space coordinate calculation rather than quantizing the UV a second time to an output-pixel grid. Official SGSR1 recommends Edge Sharpness in the 1-2 range and Edge Threshold around 8/255; the settings remain exposed for controlled testing.
- AO controls have a larger radius and strength range. Depth comparison uses a smaller bias/falloff to make host-depth discontinuities visible; if depth cannot be sampled, a stronger color-cavity approximation remains available. This fallback is not physically correct SSAO.
- Bicubic, Spline36, and Sharp Bilinear are now tagged as upscaling filters so automatic internal resolution is native when they are selected.
- Motion blur shutter range is now 0-6, radius up to 128 output pixels, and sample count up to 16. High values are experimental and can cause visible streaking or a significant GPU cost.
- A one-time Android log snapshot records source/output dimensions, the available game depth attachment, and the selected pass metadata. This helps separate missing depth/input data from shader quality problems.


## Motion blur compatibility rollback

The experimental Lucas-Kanade flow estimator is removed from the active MotionBlurScreen shader after device testing reported no visible effect. The previous frame-difference mask plus directional multi-tap blur is restored because it was already confirmed to produce a visible effect on the user's device. The three controls retain that implementation's original meanings: radius in output pixels, global blur angle in degrees, and blend strength. Test-oriented ranges are expanded to radius 0-256 (default 48) and strength 0-8 (default 2). This is a global directional approximation gated by frame differences, not per-object motion vectors; high values can blur moving regions aggressively and may create trails.


## December 7 reconstruction and temporal-history correction

### Internal resolution versus output resolution

- The PSP game framebuffer remains the source image. Manual internal resolution 1x/2x/3x/4x is retained in `renderWidth_`/`renderHeight_`; enabling an upscaler does not overwrite a manually selected multiplier.
- Each output-resolution upscaler reads the actual source dimensions through `u_texelDelta = 1 / sourceSize` and writes to the active game viewport dimensions through `u_pixelDelta = 1 / destinationSize`. The destination is the game image rectangle in the Android window, not the full phone surface including unused margins.
- Automatic resolution chooses native 1x when any spatial upscaler or TAAU pass is present. Manual 2x/3x/4x stays authoritative.
- Upscaler classification is no longer used to force nearest-neighbor sampling. EASU/GSR/Bicubic/Spline reconstruction requires fractional source coordinates; forcing NEAREST was a likely direct cause of the reported blocky output. The ordinary nearest-output flag is still honored for non-upscaler passes.

### TAA image-space upscaler

- The TAA pass now has a compact four-bilinear-fetch Catmull-Rom reconstruction for the source-to-output scale, followed by history validation and clipping in YCoCg.
- The 3x3 validation neighborhood is measured in output pixels, matching the resolved output and history dimensions.
- TAA now stores its resolved output in the ping-pong history ring. Motion Blur continues to store the unprocessed input frame, so blur trails are not recursively fed back into themselves.
- This is a practical image-space TAAU approximation, not full engine TAA: PPSSPP's final presentation path still has no camera projection jitter or per-object motion vectors. Moving objects may therefore reject history rather than being accurately reprojected.

### Motion Blur restored

- The previously confirmed frame-difference mask and symmetric global-direction 8-tap blur are restored; Lucas-Kanade is no longer active.
- The old mask thresholds are retained. Radius is exposed up to 512 output pixels and strength up to 32. Strength is clamped as blend coverage, so high values amplify weak motion without extrapolating colors beyond the blur result.

### Ambient Occlusion

- AO remains depth-assisted when the game framebuffer depth attachment is sampleable and uses a stronger color-cavity fallback otherwise.
- Radius is exposed up to 32 source pixels and strength up to 8 with an exponential gain curve to make large test values useful without unbounded output.
- Depth passes are ordered before spatial upscalers; TAA remains last. If the runtime log reports `depthSampleable=no`, the result is necessarily the color-cavity approximation, not depth-based SSAO.

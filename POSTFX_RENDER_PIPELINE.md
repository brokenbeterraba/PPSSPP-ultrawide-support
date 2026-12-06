# Render pipeline and screen-space effects

## Output location

The effects run inside PPSSPP's presentation path, on the game image before the foreground overlay and PPSSPP-owned UI are composed. This avoids capturing or filtering the Android screen and keeps menus outside the effect path. In-game menus that are part of the PSP framebuffer are naturally included.

## Independent filters

- **FSR-EASU**: spatial upscaler. Input dimensions come from `u_texelDelta`; output viewport dimensions come from `u_pixelDelta`.
- **Snapdragon GSR 1**: Qualcomm's single-pass, 12-tap Lanczos-like edge-adaptive spatial upscaler. The GLSL ES 1.00 compatibility shader replaces `textureGather` with four regular texture samples so it can pass through PPSSPP's post-shader translator. Qualcomm's BSD-3-Clause notice is in `licenses/Snapdragon-GSR1-BSD-3-Clause.txt`.
- **FSR-RCAS**: output-resolution sharpening. It can be chained after a spatial upscaler.
- **Temporal AA (screen-space)**: a history resolve with 3x3 neighborhood clipping and luminance-based rejection. It is deliberately separate from motion blur.
- **Motion Blur (screen directional)**: symmetric taps along a user-selected screen direction. It does not need game depth or per-pixel velocity, so it blurs the whole game image and is not true object-velocity motion blur.
- **Ambient Occlusion (image approximation)**: dark-crease enhancement estimated from local color/luminance contrast. It is not SSAO/GTAO and cannot infer real scene contact from color alone.

## Temporal limitations

The current PPSSPP final-image interface does not provide camera jitter, a complete motion-vector buffer, or a depth/normal buffer to presentation shaders. As a result, the TAA filter in this branch is an image-space temporal stabilizer, not a full motion-vector TAA implementation. It clips history to current neighborhood colors to reduce trails, but moving objects can still ghost. A true high-quality TAA would require injecting per-frame subpixel jitter before game rendering and supplying motion/depth information or a reliable reprojection stage.

MakeUp Ultra Fast's motion blur and AO implementations were inspected as references. Its motion blur relies on velocity and depth inputs, while its AO relies on Minecraft's depth texture and camera parameters; those inputs are not available to the PPSSPP final-image shader path. No MakeUp shader source code is copied into this branch.

## Internal and output resolution

Manual internal resolution is respected when an upscaler is enabled. Auto mode can still select native 1x before EASU/GSR. EASU receives the real destination viewport size instead of incorrectly reusing source dimensions.

## Validation

Building the Android APK verifies C++ integration and packaging. Post shaders are compiled by the active graphics backend at runtime, so the Android build alone does not prove that every effect initializes on both OpenGL and Vulkan. Runtime logs and on-device visual tests are still required.

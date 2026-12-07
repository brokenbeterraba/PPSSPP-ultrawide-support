# Shadow Mapping Integration Study for PPSSPP

Status: research and architecture proposal; no real 3D shadow-map implementation is claimed yet.

## Visual reference: MakeUp Ultra Fast

Repository: https://github.com/javiergcim/MakeUpUltraFast  
Modrinth: https://modrinth.com/shader/makeup-ultra-fast-shaders/  
License: LGPL-3.0-or-later.

Relevant source files:
- `shaders/common/shadow_vertex.glsl`
- `shaders/common/shadow_fragment.glsl`
- `shaders/lib/shadow_frag.glsl`
- `shaders/world0/shadow.vsh`
- `shaders/world0/shadow.fsh`
- `shaders/world0/deferred.vsh`
- `shaders/world0/deferred.fsh`

The reference is useful because it performs a separate shadow-caster geometry pass. The vertex stage uses engine-provided `shadowProjection`, `shadowProjectionInverse`, `shadowModelView` and `shadowModelViewInverse` matrices. It also uses `mc_Entity` metadata to reject selected categories from casting shadows. The fragment stage samples the scene texture and writes caster geometry into a shadow render target. Later lighting/deferred shaders sample the shadow map.

Its soft-shadow helper uses multiple depth comparisons around the projected shadow coordinate, offset by the configured shadow blur and the shadow-map resolution. The important design lesson is not a shader that blurs the final image: it is a geometry-aware depth map rendered from the light's point of view, then filtered when receivers are shaded.

Because MakeUp depends on Minecraft/Iris/OptiFine uniforms, entity tags, render targets and pass scheduling, its GLSL cannot simply be copied into PPSSPP and expected to work. Any direct code adaptation must preserve LGPL-3.0-or-later obligations and attribution. This study uses it as a visual/architectural reference first.

## What PPSSPP exposes

The PSP GE includes a transform-and-lighting pipeline with world, view and projection matrices and fixed-function lighting. The GE supports up to four lights; through mode can bypass the transform/lighting pipeline and send coordinates directly to rasterization.

The current PPSSPP post-processing stage is later in the frame. `PresentationCommon` receives a source color framebuffer/texture and can bind the original depth attachment on backends that report it sampleable and non-multisampled. It does not receive the original list of draw calls, per-object geometry/material metadata or each object's world transform.

Therefore a final-image shader cannot create correct arbitrary cast shadows on walls and floors by itself. It sees screen pixels and depth discontinuities, not the full world scene. This explains why the old screen-space approximation could look acceptable in one title and float or darken incorrectly in another.

## Proposed implementation phases

### Phase 0 — Instrumentation and capability checks

- Trace the GE draw submission path from display-list command processing through vertex decoding/transform and backend draw submission.
- Identify exactly which coordinate stage each backend receives: raw GE vertices, CPU-transformed vertices, GPU-transformed vertices, or through-mode screen coordinates.
- Trace PSP world/view/projection matrices, skinning matrices, viewport/depth range, and lighting state as they change during display lists.
- Add diagnostic counters/logs for candidate caster draws, vertex formats, through-mode draws, depth target availability and device texture-size limits.
- Do not alter normal rendering when shadow mapping is disabled.

### Phase 1 — Minimal true directional shadow map

- Add an opt-in shadow render pass at the GE draw layer, where geometry and transforms still exist.
- Reuse the exact vertex stream, transform/skinning path and clipping rules used by the original draw.
- Start with one manually positioned directional light and one orthographic depth map.
- Include only eligible 3D geometry; exclude through-mode/UI and obvious 2D overlays. Avoid game-specific assumptions until instrumentation supports them.
- Add a debug mode that displays the shadow map directly and a receiver-comparison view, so failures can be diagnosed before visual tuning.
- Composite only where receiver depth and light-space projection are valid.

### Phase 2 — Fit and stabilize the shadow area

- Add controls for light azimuth/elevation and shadow-camera center offset (moving the covered area).
- Fit the orthographic frustum to a configurable world/view-space coverage region.
- Expose a maximum shadow distance. Do not extend the frustum farther than needed, because a larger covered area reduces texel density.
- Add configurable constant and slope-scaled depth bias to control acne and peter-panning.
- Test indoor titles separately: the shadow frustum should not make distant exterior geometry affect a small room.

### Phase 3 — Filtering and quality

- Use PCF as the first robust filtering mode; expose tap count and filter radius.
- Investigate PCSS for contact-hardening shadows. It performs a blocker search, estimates penumbra width, then performs variable-radius percentage-closer filtering.
- Evaluate VSM/EVSM only if the backend can support moment render targets and blur passes with acceptable precision and memory use. Test for light bleeding.
- Add independent strength/opacity, softness/light-size, bias, and resolution controls.
- Add a lower-cost Speed preset based on the preserved legacy screen-space effect only as a separate mode, never silently mix it with the true shadow-map result.

### Phase 4 — Long distances and advanced coverage

- Add 2–4 cascaded shadow maps only after Phase 1 is visually correct. CSM allocates resolution by camera distance and avoids spending one enormous texture on the entire world.
- Stabilize cascade projection to prevent shimmering when the camera moves.
- Add optional cascade blending and per-cascade debug views.
- Evaluate atlas/array allocation against GLES/Vulkan backend support in PPSSPP.

## Resolution and memory policy

Desired user range: 64x64 through 8192x8192.

This range must be clamped at runtime using the backend's maximum texture dimension and a memory budget. A single 8192x8192 32-bit depth map uses 256 MiB (8192 × 8192 × 4 bytes) before framebuffers, auxiliary maps, temporary filters or cascades. A four-cascade arrangement multiplies the raw storage. This is not a safe default on mobile and 8K may not be supported by the GPU or driver.

Recommended initial selectable tiers for a first mobile-capable prototype: 256, 512, 1024 and 2048; allow 4096/8192 only when both device limits and an explicit memory budget permit them. The lower 64/128 tiers can be useful for stress/performance comparisons, but they will produce visibly coarse shadows.

The "shadow length" control should be expressed as directional-light/area-light behavior (light elevation/size and caster-receiver separation), not as a screen-space smear. The visible range and movable coverage area should remain independent.

## Open-source implementation references

- MakeUp Ultra Fast (LGPL-3.0-or-later): real shader-pack architecture and intended visual target. https://github.com/javiergcim/MakeUpUltraFast
- VulkanCppExamples (MIT): stepwise examples of directional shadow maps, PCF, ESM, VSM, EVSM, PCSS, Gaussian blur, cascaded maps, atlases and layered maps. https://github.com/myemural/VulkanCppExamples
- AdvancedSoftShadows: compact comparison/demo of hard shadows, PCF, VSM, ESM and PCSS with adjustable bias/filter/light size. https://github.com/kai-z99/AdvancedSoftShadows
- NVIDIA PCSS paper: blocker search + penumbra estimation + variable-radius PCF. https://developer.download.nvidia.com/shaderlibrary/docs/shadow_PCSS.pdf

The examples are learning/algorithm references, not drop-in PPSSPP patches. Backend APIs and render-graph integration must be adapted to PPSSPP's thin3d abstraction and both GLES/Vulkan implementations.

## Acceptance checklist before calling it working

- A standing character casts a grounded shadow onto the floor, not a floating duplicate.
- A wall receives a shadow when an eligible object blocks the configured light.
- Rotating light direction changes which side is lit/shadowed.
- Shadow coverage can be moved without changing the game camera.
- Shadow distance limits the pass and prevents out-of-area geometry from darkening enclosed rooms.
- Softness changes penumbra width without making the entire image blurry.
- Opacity/strength has a predictable linear control.
- Resolution changes map texel density and is reported after device-limit clamping.
- The effect is off by default and leaves original rendering unchanged when disabled.
- GTA, Ben 10 and Obscure 2 are all tested; a single successful game is not enough.
- GLES and Vulkan builds are both checked, but physical-device visual testing remains mandatory.

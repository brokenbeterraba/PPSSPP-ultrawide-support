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


## Follow-up: temporal chain safety

The first experimental version allowed several temporal shaders in one chain even though PresentationCommon owns a single shared previous-frame history. That was unsafe: temporal passes could consume the same history while feeding one another's output, multiplying trails and softening the entire result.

The follow-up branch restores the original PPSSPP safety rule: only one selected shader with `UsePreviousFrame=True` is retained, and it runs last. This is a temporary guard, not the final multi-effect architecture.

## Correct direction for a shader-pack-style system

- Keep ordinary spatial effects independent: they sample the current color image only.
- Treat temporal effects as a separate stage with explicit history ownership and reset rules.
- Never update history by running the temporal shader a second time. History should be captured from a well-defined pre-temporal or resolved output, depending on the algorithm.
- Add effect metadata for required inputs (color, history, depth, velocity), resolution domain, and stage.
- Add profile/preset support so a group of compatible effects can be enabled together.
- Use a spatial AA implementation such as SMAA 1x as a no-history baseline. A true TAA needs reprojection; the current PSP presentation path does not provide per-object motion vectors.

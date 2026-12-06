# PPSSPP Ultra Wide — migration to Buildbot 5649

## Base
This source tree is based on the official PPSSPP Buildbot snapshot `v1.20.4-5649`.
Commit: `ad7d2994573f1778f20d14fb0f503e4a87c9015d`.

## Migrated custom features
- Vulkan perspective-frustum expansion for Extended View.
- The existing automatic aspect behavior is preserved.
- Manual aspect ratio remains available and its range is now 0.5–5.0.
- `Screen Scale` is placed at the bottom of the Graphics settings page; the duplicate legacy aspect slider is hidden from Display Layout while Extended View is enabled.
- The old separate aspect-ratio settings page is not added.
- Touch free camera is available under Developer Tools → Camera Tools.
- One-finger drag rotates the view; two-finger spread moves forward and pinch-in moves backward.
- Optional gyro control uses PPSSPP's existing Android gyroscope callback.
- Camera control is gated to Vulkan + Extended View, and VR mode is excluded.

## Buffer option
The official 5649 source already uses the upstream choices `No buffer`, `Up to 1`, and `Up to 2`. The fork's custom `Triple buffering (3 frames)` label was not carried forward. No extra frame-buffer slots or buffering behavior were implemented by this migration.

## Deliberately not migrated
Unrelated old-fork differences were not copied: changes to Vulkan workarounds/pipeline flags, the Store start screen, TopBar, HLE replacement tables, and MIPS analysis. The newer 5649 versions of these files remain intact.

## Important validation status
This is a source migration package, not a compiled APK. The uploaded source ZIPs do not contain Git metadata or populated Git submodules. Before building from the user's GitHub fork, align its gitlinks and `.gitmodules` to the exact 5649 commit. The Android build and runtime behavior (especially pinch direction, camera forward axis, and gyro axis/orientation) still require testing on a device.

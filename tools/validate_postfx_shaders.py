#!/usr/bin/env python3
"""Validate the PPSSPP screen-space effect shaders on GLES 2.0 and Vulkan.

The Vulkan conversion below intentionally mirrors ConvertToVulkanGLSL() in
Common/GPU/ShaderTranslation.cpp for the GLSL 1.00 constructs used by these
post shaders. This catches shader syntax/translation errors before packaging
an Android APK; it does not replace testing on real GPU drivers.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SHADERS = ROOT / "assets" / "shaders"
VERTEX_NAME = "fxaa.vsh"
FRAGMENTS = {
    "FSR-EASU": "fsr_easu.fsh",
    "FSR-RCAS": "fsr_rcas.fsh",
    "SnapdragonGSR1": "snapdragon_gsr1_compat.fsh",
    "TAAImageOnly": "taa_image_only.fsh",
    "MotionBlurScreen": "motion_blur_screen.fsh",
    "AmbientOcclusionScreen": "ao_screen_approx.fsh",
    "FXAANatural": "fxaa_natural.fsh",
    "ScreenEdgeBlur": "screen_edge_blur.fsh",
    "ScreenSpaceShadows": "screen_space_shadows.fsh",
}

# Guard against malformed text prefixes in generated or edited shader assets.
for shader_name, shader_file in FRAGMENTS.items():
    shader_path = SHADERS / shader_file
    if not shader_path.is_file():
        fail(f"{shader_name}: shader file not found: {shader_file}")
    shader_source = shader_path.read_text(encoding="utf-8")
    if shader_source.startswith("undefined") or "\\x00" in shader_source:
        fail(f"{shader_name}: malformed shader source prefix or embedded NUL")

VULKAN_HEADER = """#version 450
#extension GL_ARB_separate_shader_objects : enable
#extension GL_ARB_shading_language_420pack : enable
"""
VULKAN_UBO = """
layout (std140, set = 0, binding = 0) uniform Data {
    vec2 u_texelDelta;
    vec2 u_pixelDelta;
    vec4 u_time;
    vec4 u_timeDelta;
    vec4 u_setting;
    float u_video;
    float u_vr;
    float u_depthMode;
};
"""

def fail(message: str) -> None:
    print(f"POSTFX SHADER VALIDATION ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)

def run(command: list[str]) -> None:
    print("+", " ".join(command))
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.stdout:
        print(result.stdout, end="")
    if result.returncode:
        fail(f"command failed ({result.returncode}): {' '.join(command)}")

def convert_to_vulkan(source: str, stage: str) -> str:
    output = [VULKAN_HEADER]
    if stage == "frag":
        output.append("layout (location = 0) out vec4 fragColor0;\n")
    output.append(VULKAN_UBO)

    for line in source.splitlines():
        if line.startswith("uniform sampler2D"):
            # Match PPSSPP's sscanf("uniform sampler2D sampler%d"): FSR-RCAS
            # also has a Direct3D-only register(s0) declaration.
            match = re.search(r"uniform\s+sampler2D\s+(sampler(\d+))", line)
            if not match:
                fail(f"unsupported sampler declaration: {line}")
            binding = int(match.group(2)) + 1
            line = f"layout(set = 0, binding = {binding}) " + line
        elif line.startswith("uniform "):
            # Built-in PPSSPP post-shader uniforms are moved into Data above.
            continue
        elif line.startswith("attribute vec4 a_position;") and stage == "vert":
            line = "layout(location = 0) in vec4 a_position;"
        elif line.startswith("attribute vec2 a_texcoord0;") and stage == "vert":
            line = "layout(location = 3) in vec2 a_texcoord0;"
        else:
            varying = re.match(r"varying\s+vec(\d)\s+(v_texcoord\d);", line)
            if varying:
                direction = "in" if stage == "frag" else "out"
                line = f"layout(location = {varying.group(2)[-1]}) {direction} vec{varying.group(1)} {varying.group(2)};"
        if stage == "frag":
            line = line.replace("texture2D(", "texture(").replace("gl_FragColor", "fragColor0")
        output.append(line + "\n")
    return "".join(output)

def main() -> None:
    validator = subprocess.run(["bash", "-lc", "command -v glslangValidator"], text=True, capture_output=True)
    if validator.returncode:
        fail("glslangValidator is not installed")
    compiler = validator.stdout.strip()
    vertex_source = (SHADERS / VERTEX_NAME).read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="ppsspp-postfx-") as temp_dir:
        temp = Path(temp_dir)
        es_vertex = temp / "fxaa_es.vert"
        vk_vertex = temp / "fxaa_vk.vert"
        es_vertex.write_text(vertex_source, encoding="utf-8")
        vk_vertex.write_text(convert_to_vulkan(vertex_source, "vert"), encoding="utf-8")

        # Validate the exact GLSL ES 1.00 sources and link them to PPSSPP's
        # standard full-screen vertex shader.
        for section, fragment_name in FRAGMENTS.items():
            source_path = SHADERS / fragment_name
            if not source_path.is_file():
                fail(f"{section}: missing shader {source_path}")
            fragment_source = source_path.read_text(encoding="utf-8")
            es_fragment = temp / f"{section}_es.frag"
            es_fragment.write_text(fragment_source, encoding="utf-8")
            print(f"\n[GLES 2.0] {section}")
            run([compiler, "-l", str(es_vertex), str(es_fragment)])

            # Mirror PPSSPP's GLSL 1.00 -> Vulkan GLSL 4.50 conversion and
            # validate/link both stages under Vulkan 1.0 rules.
            vk_fragment = temp / f"{section}_vk.frag"
            vk_fragment.write_text(convert_to_vulkan(fragment_source, "frag"), encoding="utf-8")
            print(f"\n[VULKAN 1.0] {section}")
            run([compiler, "-V", "--target-env", "vulkan1.0", "-l", str(vk_vertex), str(vk_fragment)])

    print("\nAll selected post-processing shaders passed GLES and Vulkan source validation.")
    print("Runtime driver behavior still requires testing on physical OpenGL ES and Vulkan devices.")

if __name__ == "__main__":
    main()

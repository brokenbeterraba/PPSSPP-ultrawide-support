// AMD FidelityFX FSR 1 - RCAS (Robust Contrast Adaptive Sharpening).
// Adapted from GPUOpen-Effects/FidelityFX-FSR ffx-fsr/ffx_fsr1.h.
// Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT
//
// The 32-bit RCAS kernel is ported to a GLSL ES 1.00 fragment pass.
// Unlike EASU, RCAS does not scale; it sharpens the already-upscaled image.
// The slider is expressed in stops: 0 = maximum sharpening, higher = less.

#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform vec2 u_texelDelta;
uniform vec4 u_setting;  // x = RCAS sharpness in stops.
varying vec2 v_texcoord0;

const float FSR_RCAS_LIMIT = 0.25 - (1.0 / 16.0);
const float EPSILON = 0.000001;

float SafeRcp(float value) {
  return abs(value) > EPSILON ? 1.0 / value : 0.0;
}

vec3 LoadColor(vec2 uv) {
  return texture2D(sampler0, clamp(uv, vec2(0.001), vec2(0.999))).rgb;
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec2 dx = vec2(u_texelDelta.x, 0.0);
  vec2 dy = vec2(0.0, u_texelDelta.y);

  // Minimal 3x3 neighborhood, cross pattern:
  //       b
  //     d e f
  //       h
  vec3 b = LoadColor(uv - dy);
  vec3 d = LoadColor(uv - dx);
  vec3 e = LoadColor(uv);
  vec3 f = LoadColor(uv + dx);
  vec3 h = LoadColor(uv + dy);

  // AMD RCAS green-weighted luma x2.
  float bL = b.b * 0.5 + (b.r * 0.5 + b.g);
  float dL = d.b * 0.5 + (d.r * 0.5 + d.g);
  float eL = e.b * 0.5 + (e.r * 0.5 + e.g);
  float fL = f.b * 0.5 + (f.r * 0.5 + f.g);
  float hL = h.b * 0.5 + (h.r * 0.5 + h.g);

  // RCAS noise detection and denoise weighting.
  float noise = 0.25 * (bL + dL + fL + hL) - eL;
  float lumaMax = max(max(max(bL, dL), eL), max(fL, hL));
  float lumaMin = min(min(min(bL, dL), eL), min(fL, hL));
  noise = clamp(abs(noise) * SafeRcp(lumaMax - lumaMin), 0.0, 1.0);
  noise = 1.0 - 0.5 * noise;

  // Min and max of the four surrounding taps.
  vec3 min4 = min(min(b, d), min(f, h));
  vec3 max4 = max(max(b, d), max(f, h));

  // Per-channel limiters prevent overshoot beyond the local [0,1] range.
  vec3 hitMin = min(min4, e) * vec3(
    SafeRcp(4.0 * max4.r),
    SafeRcp(4.0 * max4.g),
    SafeRcp(4.0 * max4.b));
  vec3 hitMax = (vec3(1.0) - max(max4, e)) * vec3(
    SafeRcp(4.0 * min4.r - 4.0),
    SafeRcp(4.0 * min4.g - 4.0),
    SafeRcp(4.0 * min4.b - 4.0));

  vec3 lobeRGB = max(-hitMin, hitMax);
  float lobe = max(-FSR_RCAS_LIMIT, min(max(lobeRGB.r, max(lobeRGB.g, lobeRGB.b)), 0.0));

  // FsrRcasCon(): linear sharpness = exp2(-stops).
  float sharpnessStops = clamp(u_setting.x, 0.0, 2.0);
  float sharpnessScale = exp2(-sharpnessStops);
  lobe *= sharpnessScale;

  // Enable AMD's optional noise suppression to avoid amplifying grain.
  lobe *= noise;

  // Resolve the 5-tap cross filter.
  float resolve = SafeRcp(4.0 * lobe + 1.0);
  vec3 result = (lobe * (b + d + f + h) + e) * resolve;
  gl_FragColor = vec4(clamp(result, 0.0, 1.0), 1.0);
}

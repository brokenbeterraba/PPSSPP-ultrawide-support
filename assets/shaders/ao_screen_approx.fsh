// Depth-assisted screen-space ambient occlusion with a stronger cavity fallback.
// This pass runs before spatial upscaling so the source color and depth grids match.
// The fallback is deliberately described as cavity shading: color-only input cannot
// recover real world-space occlusion or reliable surface normals.

#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;  // Current game color.
uniform sampler2D sampler2;  // Sampleable game depth, or color fallback.
uniform vec2 u_texelDelta;
uniform vec4 u_setting;       // x=AO strength, y=radius, z=cavity threshold, w=edge darkness.
uniform float u_depthMode;     // 0=color-only fallback, 1=near at low depth, 2=near at high depth.
varying vec2 v_texcoord0;

float Luma(vec3 color) {
  return dot(color, vec3(0.299, 0.587, 0.114));
}

vec2 ClampUV(vec2 uv) {
  return clamp(uv, vec2(0.001), vec2(0.999));
}

float ColorCavity(vec2 uv, float centerLuma, float radius, float threshold) {
  vec2 px = u_texelDelta * radius;
  float sum = 0.0;
  float minLuma = centerLuma;
  float maxLuma = centerLuma;

  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      if (x == 0 && y == 0) continue;
      float sampleLuma = Luma(texture2D(sampler0,
        ClampUV(uv + vec2(float(x), float(y)) * px)).rgb);
      sum += sampleLuma;
      minLuma = min(minLuma, sampleLuma);
      maxLuma = max(maxLuma, sampleLuma);
    }
  }

  float neighborAverage = sum * 0.125;
  float localRange = maxLuma - minLuma;
  float darkerThanNeighbors = max(neighborAverage - centerLuma, 0.0);
  float edgeGate = smoothstep(threshold, threshold * 3.0 + 0.001, localRange);
  return clamp(darkerThanNeighbors * 5.0 * edgeGate, 0.0, 0.70);
}

float DepthOcclusion(vec2 uv, float centerDepth, float radius) {
  vec2 px = u_texelDelta * radius;
  float occlusion = 0.0;

  // Games can invert the PSP viewport Z scale, so near/far is not always
  // low/high in the sampled host depth texture.
  float depthDirection = u_depthMode > 1.5 ? -1.0 : 1.0;
  float bias = 0.00035 + centerDepth * 0.00065;
  float falloff = 0.0025 + radius * 0.00055;

  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      if (x == 0 && y == 0) continue;
      float sampleDepth = texture2D(sampler2, ClampUV(
        uv + vec2(float(x), float(y)) * px)).r;
      float closer = max((centerDepth - sampleDepth) * depthDirection, 0.0);
      occlusion += smoothstep(bias, bias + falloff, closer);
    }
  }

  float foreground = depthDirection < 0.0
    ? smoothstep(0.0, 0.015, centerDepth)
    : 1.0 - smoothstep(0.985, 1.0, centerDepth);
  return clamp((occlusion * 0.125) * foreground, 0.0, 1.0);
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 color = texture2D(sampler0, uv).rgb;
  float centerLuma = Luma(color);

  float strength = clamp(u_setting.x, 0.0, 8.0);
  float radius = clamp(u_setting.y, 1.0, 32.0);
  float threshold = clamp(u_setting.z, 0.001, 0.12);

  float cavity = ColorCavity(uv, centerLuma, radius, threshold);
  float ao = cavity;

  if (u_depthMode > 0.5) {
    float centerDepth = texture2D(sampler2, uv).r;
    float depthAO = DepthOcclusion(uv, centerDepth, radius);
    ao = clamp(depthAO * 0.88 + cavity * 0.30, 0.0, 0.80);
  }

  // Exponential gain keeps large slider values useful without allowing
  // arithmetic overshoot or invalid framebuffer colors.
  float edgeDarkness = clamp(u_setting.w, 0.0, 4.0);
  ao = 1.0 - exp(-clamp(ao, 0.0, 0.95) * strength * 0.8 * edgeDarkness);
  ao = clamp(ao, 0.0, 0.95);
  gl_FragColor = vec4(color * (1.0 - ao), 1.0);
}

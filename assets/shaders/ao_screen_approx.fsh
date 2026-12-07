// Depth-assisted screen-space ambient occlusion with a color-cavity fallback.
// A small bilateral filter softens the AO signal while reducing bleeding across
// depth discontinuities. It remains an approximation, not geometry-aware SSAO.
#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform sampler2D sampler2;
uniform vec2 u_texelDelta;
uniform vec4 u_setting;       // x=AO opacity, y=radius, z=cavity threshold, w=edge darkness.
uniform float u_depthMode;    // 0=color-only fallback, 1=near at low depth, 2=near at high depth.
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

float DepthOcclusionAt(vec2 uv, float centerDepth, float radius) {
  vec2 px = u_texelDelta * radius;
  float depthDirection = u_depthMode > 1.5 ? -1.0 : 1.0;
  float bias = 0.00035 + centerDepth * 0.00065;
  float falloff = 0.0025 + radius * 0.00055;

  float d0 = texture2D(sampler2, ClampUV(uv + vec2( px.x, 0.0))).r;
  float d1 = texture2D(sampler2, ClampUV(uv + vec2(-px.x, 0.0))).r;
  float d2 = texture2D(sampler2, ClampUV(uv + vec2(0.0,  px.y))).r;
  float d3 = texture2D(sampler2, ClampUV(uv + vec2(0.0, -px.y))).r;

  float occlusion = 0.0;
  occlusion += smoothstep(bias, bias + falloff, max((centerDepth - d0) * depthDirection, 0.0));
  occlusion += smoothstep(bias, bias + falloff, max((centerDepth - d1) * depthDirection, 0.0));
  occlusion += smoothstep(bias, bias + falloff, max((centerDepth - d2) * depthDirection, 0.0));
  occlusion += smoothstep(bias, bias + falloff, max((centerDepth - d3) * depthDirection, 0.0));

  float foreground = depthDirection < 0.0
    ? smoothstep(0.0, 0.015, centerDepth)
    : 1.0 - smoothstep(0.985, 1.0, centerDepth);
  return clamp(occlusion * 0.25 * foreground, 0.0, 1.0);
}

void AccumulateBilateralNeighbor(vec2 uv, vec2 offset, float centerDepth, float radius,
  inout float totalAO, inout float totalWeight) {
  vec2 neighborUV = ClampUV(uv + offset);
  float neighborDepth = texture2D(sampler2, neighborUV).r;
  float depthWeight = exp(-abs(neighborDepth - centerDepth) * 90.0);
  float neighborAO = DepthOcclusionAt(neighborUV, neighborDepth, radius);
  totalAO += neighborAO * depthWeight;
  totalWeight += depthWeight;
}

float BilateralDepthOcclusion(vec2 uv, float centerDepth, float radius) {
  float centerAO = DepthOcclusionAt(uv, centerDepth, radius);
  float blurRadius = clamp(radius * 0.14, 0.5, 1.5);
  vec2 blurStep = u_texelDelta * blurRadius;

  // Keep the center dominant and accept neighboring AO only when its depth is
  // similar. This gives a small soft edge without washing shadows across walls.
  float totalAO = centerAO * 2.0;
  float totalWeight = 2.0;
  AccumulateBilateralNeighbor(uv, vec2( blurStep.x, 0.0), centerDepth, radius, totalAO, totalWeight);
  AccumulateBilateralNeighbor(uv, vec2(-blurStep.x, 0.0), centerDepth, radius, totalAO, totalWeight);
  AccumulateBilateralNeighbor(uv, vec2(0.0,  blurStep.y), centerDepth, radius, totalAO, totalWeight);
  AccumulateBilateralNeighbor(uv, vec2(0.0, -blurStep.y), centerDepth, radius, totalAO, totalWeight);
  return clamp(totalAO / max(totalWeight, 0.0001), 0.0, 1.0);
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 color = texture2D(sampler0, uv).rgb;
  float centerLuma = Luma(color);

  // AO opacity is deliberately a direct 0..1 blend control. The previous
  // exponential gain made the same numeric settings too dark in some games.
  float opacity = clamp(u_setting.x, 0.0, 1.0);
  float radius = clamp(u_setting.y, 1.0, 32.0);
  float threshold = clamp(u_setting.z, 0.001, 0.12);
  float edgeDarkness = clamp(u_setting.w, 0.0, 4.0);

  if (opacity <= 0.001) {
    gl_FragColor = vec4(color, 1.0);
    return;
  }

  float cavity = ColorCavity(uv, centerLuma, radius, threshold);
  float ao = cavity;

  if (u_depthMode > 0.5) {
    float centerDepth = texture2D(sampler2, uv).r;
    float depthAO = BilateralDepthOcclusion(uv, centerDepth, radius);
    ao = clamp(depthAO * 0.88 + cavity * 0.30, 0.0, 0.80);
  }

  float darkening = clamp(ao * edgeDarkness * 0.35, 0.0, 0.85) * opacity;
  gl_FragColor = vec4(color * (1.0 - darkening), 1.0);
}

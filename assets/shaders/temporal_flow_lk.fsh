// Screen-space Lucas-Kanade optical flow for PPSSPP temporal effects.
// This is a GLSL ES 1.00 implementation designed for the emulator's
// multi-pass presentation path. Flow is encoded in RG ([-FLOW_RANGE,+FLOW_RANGE]
// pixels mapped to [0,1]); B stores a local confidence estimate.

#ifdef GL_ES
precision highp float;
precision mediump int;
#endif

uniform sampler2D sampler1;  // Current, unprocessed game frame.
uniform sampler2D sampler2;  // Previous, unprocessed game frame.
uniform vec2 u_texelDelta;
uniform float u_historyValid;
varying vec2 v_texcoord0;

const float FLOW_RANGE = 24.0;

float Luma(vec3 color) {
  return dot(color, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 uv = v_texcoord0.xy;
  if (u_historyValid < 0.5) {
    gl_FragColor = vec4(0.5, 0.5, 0.0, 1.0);
    return;
  }

  float a = 0.0;
  float b = 0.0;
  float c = 0.0;
  float d = 0.0;
  float e = 0.0;
  float residual = 0.0;
  float temporalEnergy = 0.0;

  // A weighted 3x3 Lucas-Kanade integration window. Spatial gradients are
  // averaged from adjacent current-frame samples; It compares current to the
  // untouched previous frame. This estimates local screen-space displacement,
  // not true object/depth motion vectors.
  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      vec2 offset = vec2(float(x), float(y)) * u_texelDelta;
      vec2 sampleUV = clamp(uv + offset, vec2(0.001), vec2(0.999));

      float center = Luma(texture2D(sampler1, sampleUV).rgb);
      float left = Luma(texture2D(sampler1, clamp(sampleUV - vec2(u_texelDelta.x, 0.0), vec2(0.001), vec2(0.999))).rgb);
      float right = Luma(texture2D(sampler1, clamp(sampleUV + vec2(u_texelDelta.x, 0.0), vec2(0.001), vec2(0.999))).rgb);
      float up = Luma(texture2D(sampler1, clamp(sampleUV - vec2(0.0, u_texelDelta.y), vec2(0.001), vec2(0.999))).rgb);
      float down = Luma(texture2D(sampler1, clamp(sampleUV + vec2(0.0, u_texelDelta.y), vec2(0.001), vec2(0.999))).rgb);
      float previous = Luma(texture2D(sampler2, sampleUV).rgb);

      float ix = 0.5 * (right - left);
      float iy = 0.5 * (down - up);
      float it = center - previous;
      float weight = (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0);

      a += weight * ix * ix;
      b += weight * ix * iy;
      c += weight * iy * iy;
      d += weight * ix * it;
      e += weight * iy * it;
      temporalEnergy += weight * abs(it);
    }
  }

  float determinant = a * c - b * b;
  float trace = a + c;
  vec2 flow = vec2(0.0);
  float confidence = 0.0;

  if (determinant > 0.000001 && trace > 0.0001) {
    flow.x = (-c * d + b * e) / determinant;
    flow.y = (b * d - a * e) / determinant;
    flow = clamp(flow, vec2(-FLOW_RANGE), vec2(FLOW_RANGE));

    float structureConfidence = clamp(4.0 * determinant / (trace * trace + 0.00001), 0.0, 1.0);
    float fitError = abs(d + a * flow.x + b * flow.y) + abs(e + b * flow.x + c * flow.y);
    float fitConfidence = 1.0 - smoothstep(0.01, 0.12, fitError / (temporalEnergy + 0.005));
    confidence = structureConfidence * fitConfidence;
  }

  vec2 encodedFlow = vec2(0.5) + flow / (2.0 * FLOW_RANGE);
  gl_FragColor = vec4(clamp(encodedFlow, 0.0, 1.0), confidence, 1.0);
}

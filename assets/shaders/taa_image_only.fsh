// Image-space temporal stabilization / AA.
// No depth, camera jitter, or motion vectors are available in the final-image
// interface. Rejected history is clipped to the current 3x3 color neighborhood
// to limit ghosting. This is not motion-vector TAA.

#ifdef GL_ES
precision highp float;
precision mediump int;
#endif

uniform sampler2D sampler0;  // Current frame.
uniform sampler2D sampler2;
uniform vec2 u_texelDelta;
uniform vec4 u_setting;       // x=history weight, y=clip expansion, z=reject threshold, w=history valid
varying vec2 v_texcoord0;

float Luma(vec3 c) {
  return dot(c, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 current = texture2D(sampler0, uv).rgb;
  if (u_setting.w < 0.5) {
    gl_FragColor = vec4(current, 1.0);
    return;
  }

  vec3 neighborhoodMin = current;
  vec3 neighborhoodMax = current;
  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      vec2 offset = vec2(float(x), float(y)) * u_texelDelta;
      vec3 sampleColor = texture2D(sampler0,
        clamp(uv + offset, vec2(0.001), vec2(0.999))).rgb;
      neighborhoodMin = min(neighborhoodMin, sampleColor);
      neighborhoodMax = max(neighborhoodMax, sampleColor);
    }
  }

  vec3 history = texture2D(sampler2, uv).rgb;
  vec3 range = neighborhoodMax - neighborhoodMin;
  float clipExpansion = clamp(u_setting.y, 0.0, 0.25);
  vec3 clippedHistory = clamp(history,
    neighborhoodMin - range * clipExpansion - vec3(0.002),
    neighborhoodMax + range * clipExpansion + vec3(0.002));

  float difference = abs(Luma(current) - Luma(clippedHistory));
  float reject = clamp(u_setting.z, 0.005, 0.5);
  float confidence = 1.0 - smoothstep(reject, reject * 3.0 + 0.001, difference);
  float historyWeight = clamp(u_setting.x, 0.0, 0.9) * confidence;

  gl_FragColor = vec4(mix(current, clippedHistory, historyWeight), 1.0);
}

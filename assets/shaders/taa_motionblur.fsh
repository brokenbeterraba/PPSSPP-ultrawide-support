// Combined temporal reconstruction: flow-guided TAA plus directional
// motion blur. This is intended as a single composable effect chain.

#ifdef GL_ES
precision highp float;
precision mediump int;
#endif

uniform sampler2D sampler0;  // Encoded Lucas-Kanade flow.
uniform sampler2D sampler1;  // Current game frame.
uniform sampler2D sampler2;  // Previous raw game frame.
uniform vec2 u_texelDelta;
uniform vec4 u_setting;
uniform float u_historyValid;
varying vec2 v_texcoord0;

const float FLOW_RANGE = 24.0;

float Luma(vec3 color) {
  return dot(color, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 current = texture2D(sampler1, uv).rgb;

  vec4 flowData = texture2D(sampler0, uv);
  vec2 flow = (flowData.rg * 2.0 - 1.0) * FLOW_RANGE;
  float confidence = clamp(flowData.b, 0.0, 1.0);

  vec3 reconstructed = current;
  if (u_historyValid > 0.5) {
    vec2 previousUV = uv - flow * u_texelDelta;
    float inside = step(0.001, previousUV.x) * step(previousUV.x, 0.999) *
                   step(0.001, previousUV.y) * step(previousUV.y, 0.999);
    vec3 history = texture2D(sampler2, clamp(previousUV, vec2(0.001), vec2(0.999))).rgb;

    vec3 neighborhoodMin = current;
    vec3 neighborhoodMax = current;
    for (int y = -1; y <= 1; ++y) {
      for (int x = -1; x <= 1; ++x) {
        vec2 offset = vec2(float(x), float(y)) * u_texelDelta;
        vec3 sampleColor = texture2D(sampler1, clamp(uv + offset, vec2(0.001), vec2(0.999))).rgb;
        neighborhoodMin = min(neighborhoodMin, sampleColor);
        neighborhoodMax = max(neighborhoodMax, sampleColor);
      }
    }

    vec3 range = neighborhoodMax - neighborhoodMin;
    float rejection = clamp(u_setting.z, 0.01, 0.5);
    float clipExpansion = clamp(rejection * 0.5, 0.005, 0.25);
    vec3 clippedHistory = clamp(history,
      neighborhoodMin - range * clipExpansion - vec3(0.002),
      neighborhoodMax + range * clipExpansion + vec3(0.002));
    float difference = abs(Luma(current) - Luma(clippedHistory));
    float colorConfidence = 1.0 - smoothstep(rejection, rejection * 3.0 + 0.001, difference);
    float historyWeight = clamp(u_setting.x, 0.0, 0.95) *
                          mix(0.35, 1.0, confidence) * colorConfidence * inside;
    reconstructed = mix(current, clippedHistory, historyWeight);
  }

  // Motion blur samples along the estimated path, not by blending two
  // complete frames. The central temporal reconstruction remains protected.
  float shutter = clamp(u_setting.y, 0.0, 2.0);
  float motionPixels = length(flow);
  if (confidence > 0.05 && motionPixels > 0.35 && shutter > 0.01) {
    vec3 accumulated = vec3(0.0);
    float totalWeight = 0.0;
    for (int i = -4; i <= 4; ++i) {
      float t = float(i) / 8.0;
      float weight = 5.0 - abs(float(i));
      vec2 sampleUV = clamp(uv + flow * u_texelDelta * shutter * t,
                            vec2(0.001), vec2(0.999));
      accumulated += texture2D(sampler1, sampleUV).rgb * weight;
      totalWeight += weight;
    }
    vec3 blurred = accumulated / max(totalWeight, 0.001);
    float blurAmount = confidence * smoothstep(0.35, 1.5, motionPixels);
    reconstructed = mix(reconstructed, blurred, blurAmount);
  }

  gl_FragColor = vec4(reconstructed, 1.0);
}

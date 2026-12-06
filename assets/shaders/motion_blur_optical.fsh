// Motion blur along locally estimated screen-space motion vectors.
// Unlike frame blending, this gathers samples along each pixel's motion
// trajectory, with confidence gating to avoid smearing disoccluded regions.

#ifdef GL_ES
precision highp float;
precision mediump int;
#endif

uniform sampler2D sampler0;  // Encoded Lucas-Kanade flow.
uniform sampler2D sampler1;  // Current game frame.
uniform vec2 u_texelDelta;
uniform vec4 u_setting;
varying vec2 v_texcoord0;

const float FLOW_RANGE = 24.0;

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler1, uv).rgb;
  vec4 flowData = texture2D(sampler0, uv);
  vec2 flow = (flowData.rg * 2.0 - 1.0) * FLOW_RANGE;
  float confidence = clamp(flowData.b, 0.0, 1.0);
  float shutter = clamp(u_setting.x, 0.0, 2.0);
  float motionPixels = length(flow);

  if (confidence < 0.05 || motionPixels < 0.35 || shutter < 0.01) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  // Nine taps with a triangular exposure profile. The kernel follows the
  // estimated vector; increasing shutter lengthens the streak rather than
  // simply blending a second full-screen frame over the image.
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
  float amount = confidence * smoothstep(0.35, 1.5, motionPixels);
  gl_FragColor = vec4(mix(center, blurred, amount), 1.0);
}

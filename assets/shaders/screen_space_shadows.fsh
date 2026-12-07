// Experimental screen-space directional contact shadows.
// This uses screen-visible depth discontinuities, not a geometry-aware shadow map.
// It cannot reproduce off-screen occluders or infer a game's true light source.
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
uniform vec4 u_setting;      // x=angle, y=ray samples, z=softness pixels, w=strength.
uniform float u_depthMode;   // 0=unavailable, 1=near low, 2=near high.
varying vec2 v_texcoord0;

float CloserThanCenter(float centerDepth, float sampleDepth) {
  float direction = u_depthMode > 1.5 ? -1.0 : 1.0;
  float delta = (centerDepth - sampleDepth) * direction;
  return smoothstep(0.0006, 0.0045, delta);
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 color = texture2D(sampler0, uv).rgb;
  if (u_depthMode < 0.5 || u_setting.w <= 0.001) {
    gl_FragColor = vec4(color, 1.0);
    return;
  }

  float centerDepth = texture2D(sampler2, uv).r;
  float angle = u_setting.x * 0.01745329252;
  float sampleCount = clamp(u_setting.y, 1.0, 16.0);
  float softness = clamp(u_setting.z, 0.0, 8.0);
  float strength = clamp(u_setting.w, 0.0, 4.0);
  vec2 direction = vec2(cos(angle), sin(angle));
  vec2 perpendicular = vec2(-direction.y, direction.x);
  float shadow = 0.0;

  for (int i = 1; i <= 16; ++i) {
    if (float(i) > sampleCount) break;
    float t = float(i) / sampleCount;
    vec2 rayUV = direction * u_texelDelta * (t * 32.0);
    float d0 = texture2D(sampler2, clamp(uv + rayUV, vec2(0.001), vec2(0.999))).r;
    float occlusion = CloserThanCenter(centerDepth, d0);
    if (softness > 0.01) {
      vec2 blurUV = perpendicular * u_texelDelta * softness;
      float d1 = texture2D(sampler2, clamp(uv + rayUV + blurUV, vec2(0.001), vec2(0.999))).r;
      float d2 = texture2D(sampler2, clamp(uv + rayUV - blurUV, vec2(0.001), vec2(0.999))).r;
      occlusion = (occlusion + CloserThanCenter(centerDepth, d1) +
        CloserThanCenter(centerDepth, d2)) * 0.3333333333;
    }
    shadow = max(shadow, occlusion * (1.0 - 0.55 * t));
  }

  float darken = clamp(shadow * strength * 0.65, 0.0, 0.85);
  gl_FragColor = vec4(color * (1.0 - darken), 1.0);
}

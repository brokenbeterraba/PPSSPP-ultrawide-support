// Screen-space cavity shading approximation.
// True SSAO/AO requires scene depth (and ideally normals), which the current
// final-image PPSSPP post-processing interface does not expose. This pass
// detects local dark creases from color/luminance contrast only.

#ifdef GL_ES
precision highp float;
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform vec2 u_texelDelta;
uniform vec4 u_setting;
varying vec2 v_texcoord0;

float Luma(vec3 c) {
  return dot(c, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler0, uv).rgb;
  float centerLuma = Luma(center);

  float radius = clamp(u_setting.y, 1.0, 6.0);
  float strength = clamp(u_setting.x, 0.0, 1.0);
  float threshold = clamp(u_setting.z, 0.005, 0.25);
  vec2 px = u_texelDelta * radius;

  float sum = 0.0;
  float minLuma = centerLuma;
  float maxLuma = centerLuma;

  // Eight directions approximate a small screen-space cavity neighborhood.
  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      if (x == 0 && y == 0) continue;
      vec2 offset = vec2(float(x), float(y)) * px;
      float sampleLuma = Luma(texture2D(sampler0,
        clamp(uv + offset, vec2(0.001), vec2(0.999))).rgb);
      sum += sampleLuma;
      minLuma = min(minLuma, sampleLuma);
      maxLuma = max(maxLuma, sampleLuma);
    }
  }

  float neighborAverage = sum / 8.0;
  float localRange = maxLuma - minLuma;
  float crease = max(neighborAverage - centerLuma, 0.0);
  float edgeGate = smoothstep(threshold, threshold * 4.0 + 0.001, localRange);
  float cavity = clamp(crease * 2.2 * edgeGate * strength, 0.0, 0.55);

  gl_FragColor = vec4(center * (1.0 - cavity), 1.0);
}

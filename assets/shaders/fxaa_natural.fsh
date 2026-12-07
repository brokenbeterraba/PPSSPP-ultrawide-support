// Edge-aware FXAA pass for the presented game image.
// Samples along the detected edge tangent to reduce stair-stepping without
// indiscriminately blending across the edge.
#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform vec2 u_pixelDelta;
uniform vec4 u_setting;  // x=edge threshold, y=blend amount.
varying vec2 v_texcoord0;

float Luma(vec3 c) {
  return dot(c, vec3(0.299, 0.587, 0.114));
}

vec3 SampleClamped(vec2 uv) {
  return texture2D(sampler0, clamp(uv, vec2(0.001), vec2(0.999))).rgb;
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec2 px = u_pixelDelta;
  vec3 center = SampleClamped(uv);

  vec3 north = SampleClamped(uv + vec2(0.0, -px.y));
  vec3 south = SampleClamped(uv + vec2(0.0,  px.y));
  vec3 west  = SampleClamped(uv + vec2(-px.x, 0.0));
  vec3 east  = SampleClamped(uv + vec2( px.x, 0.0));
  vec3 nw = SampleClamped(uv + vec2(-px.x, -px.y));
  vec3 ne = SampleClamped(uv + vec2( px.x, -px.y));
  vec3 sw = SampleClamped(uv + vec2(-px.x,  px.y));
  vec3 se = SampleClamped(uv + vec2( px.x,  px.y));

  float lc = Luma(center);
  float ln = Luma(north);
  float ls = Luma(south);
  float lw = Luma(west);
  float le = Luma(east);
  float lnw = Luma(nw);
  float lne = Luma(ne);
  float lsw = Luma(sw);
  float lse = Luma(se);

  float lowCross = min(min(ln, ls), min(lw, le));
  float highCross = max(max(ln, ls), max(lw, le));
  float lowDiag = min(min(lnw, lne), min(lsw, lse));
  float highDiag = max(max(lnw, lne), max(lsw, lse));
  float low = min(lc, min(lowCross, lowDiag));
  float high = max(lc, max(highCross, highDiag));
  float contrast = high - low;
  float threshold = clamp(u_setting.x, 0.002, 0.20);
  float edge = smoothstep(threshold, threshold * 2.5 + 0.001, contrast);

  if (edge < 0.001 || u_setting.y <= 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  // The luma gradient is the edge normal; filtering along its perpendicular
  // follows the jagged contour instead of smearing directly across it.
  vec2 gradient = vec2(le - lw, ls - ln);
  vec2 tangent = vec2(-gradient.y, gradient.x);
  float tangentLength = length(tangent);
  tangent = tangentLength > 0.0001 ? tangent / tangentLength : vec2(1.0, 0.0);

  vec3 nearA = SampleClamped(uv + tangent * px * 0.5);
  vec3 nearB = SampleClamped(uv - tangent * px * 0.5);
  vec3 farA = SampleClamped(uv + tangent * px * 1.5);
  vec3 farB = SampleClamped(uv - tangent * px * 1.5);

  vec3 edgeFiltered = (nearA + nearB) * 0.35 + (farA + farB) * 0.15;
  float averageLuma = (ln + ls + lw + le + lnw + lne + lsw + lse) * 0.125;
  float subpixel = clamp(abs(averageLuma - lc) / max(contrast, 0.001), 0.0, 1.0);
  float blend = clamp(u_setting.y, 0.0, 1.0) * edge * mix(0.35, 1.0, subpixel);

  gl_FragColor = vec4(mix(center, edgeFiltered, blend), 1.0);
}

undefined// Screen-edge focus blur with a smooth rectangular falloff.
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
uniform vec4 u_setting;  // x=radius in output pixels, y=strength, z=center preserve, w=falloff.
varying vec2 v_texcoord0;
void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler0, uv).rgb;
  float radius = clamp(u_setting.x, 0.0, 128.0);
  float strength = clamp(u_setting.y, 0.0, 1.0);
  float inner = clamp(u_setting.z, 0.1, 0.98);
  float falloff = clamp(u_setting.w, 0.03, 0.9);
  float edgeDistance = max(abs(uv.x - 0.5), abs(uv.y - 0.5)) * 2.0;
  float edgeMask = smoothstep(inner, min(inner + falloff, 1.0), edgeDistance);
  if (radius < 0.1 || strength < 0.001 || edgeMask < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }
  vec2 d = u_pixelDelta * radius;
  vec3 blur = center * 2.0;
  float weight = 2.0;
  blur += texture2D(sampler0, clamp(uv + vec2( d.x, 0.0), vec2(0.001), vec2(0.999))).rgb;
  blur += texture2D(sampler0, clamp(uv + vec2(-d.x, 0.0), vec2(0.001), vec2(0.999))).rgb;
  blur += texture2D(sampler0, clamp(uv + vec2(0.0,  d.y), vec2(0.001), vec2(0.999))).rgb;
  blur += texture2D(sampler0, clamp(uv + vec2(0.0, -d.y), vec2(0.001), vec2(0.999))).rgb;
  blur += texture2D(sampler0, clamp(uv + vec2( d.x,  d.y), vec2(0.001), vec2(0.999))).rgb * 0.7071;
  blur += texture2D(sampler0, clamp(uv + vec2(-d.x,  d.y), vec2(0.001), vec2(0.999))).rgb * 0.7071;
  blur += texture2D(sampler0, clamp(uv + vec2( d.x, -d.y), vec2(0.001), vec2(0.999))).rgb * 0.7071;
  blur += texture2D(sampler0, clamp(uv + vec2(-d.x, -d.y), vec2(0.001), vec2(0.999))).rgb * 0.7071;
  weight += 4.0 + 4.0 * 0.7071;
  gl_FragColor = vec4(mix(center, blur / weight, edgeMask * strength), 1.0);
}

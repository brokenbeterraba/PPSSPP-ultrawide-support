undefined// Natural-looking edge AA for the presented game image.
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
float Luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler0, uv).rgb;
  vec2 px = u_pixelDelta;
  float lumaC = Luma(center);
  float lumaN = Luma(texture2D(sampler0, uv + vec2(0.0, -px.y)).rgb);
  float lumaS = Luma(texture2D(sampler0, uv + vec2(0.0,  px.y)).rgb);
  float lumaW = Luma(texture2D(sampler0, uv + vec2(-px.x, 0.0)).rgb);
  float lumaE = Luma(texture2D(sampler0, uv + vec2( px.x, 0.0)).rgb);
  float low = min(lumaC, min(min(lumaN, lumaS), min(lumaW, lumaE)));
  float high = max(lumaC, max(max(lumaN, lumaS), max(lumaW, lumaE)));
  float threshold = clamp(u_setting.x, 0.002, 0.20);
  float edge = smoothstep(threshold, threshold * 2.5, high - low);
  if (edge < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }
  vec2 gradient = vec2(lumaE - lumaW, lumaS - lumaN);
  vec2 direction = gradient / max(length(gradient), 0.0001);
  vec3 a = texture2D(sampler0, uv - direction * px * 0.5).rgb;
  vec3 b = texture2D(sampler0, uv + direction * px * 0.5).rgb;
  vec3 filtered = (a + center * 2.0 + b) * 0.25;
  gl_FragColor = vec4(mix(center, filtered, clamp(u_setting.y, 0.0, 1.0) * edge), 1.0);
}

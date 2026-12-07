// Temporal screen-space motion blur without per-object motion vectors.
// A frame-difference mask identifies pixels that changed between the previous
// and current raw game frame. The selected global shutter direction is then
// sampled only around those pixels. Static parts of the image remain sharp.

#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;  // Current game image.
uniform sampler2D sampler2;  // Previous unprocessed game image.
uniform vec2 u_pixelDelta;    // Destination pixel size; keeps shutter radius stable.
uniform vec4 u_setting;       // x=radius, y=angle degrees, z=strength, w=history valid.
varying vec2 v_texcoord0;

float Luma(vec3 color) {
  return dot(color, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler0, uv).rgb;

  float radiusPixels = clamp(u_setting.x, 0.0, 256.0);
  float angle = u_setting.y * 0.01745329252;
  float strength = clamp(u_setting.z, 0.0, 8.0);

  if (u_setting.w < 0.5 || radiusPixels < 0.1 || strength < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  vec3 previous = texture2D(sampler2, uv).rgb;
  float lumaChange = abs(Luma(center) - Luma(previous));
  float colorChange = length(center - previous);
  float frameDifference = max(lumaChange, colorChange * 0.35);

  // Reject sensor/quantization-level differences; ramp the blur mask only
  // where the rendered game image actually changed between frames.
  float movingMask = smoothstep(0.010, 0.075, frameDifference);
  if (movingMask < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  vec2 direction = vec2(cos(angle), sin(angle)) * u_pixelDelta * radiusPixels;
  vec3 sum = center * 4.0;
  float totalWeight = 4.0;

  // Eight symmetric taps around the current pixel. The frame-difference mask
  // makes this a moving-region blur, not a permanent full-screen softener.
  for (int i = 1; i <= 4; ++i) {
    float t = float(i) * 0.25;
    float weight = 2.5 - float(i) * 0.35;
    vec2 offset = direction * t;
    vec2 uvA = clamp(uv + offset, vec2(0.001), vec2(0.999));
    vec2 uvB = clamp(uv - offset, vec2(0.001), vec2(0.999));
    sum += (texture2D(sampler0, uvA).rgb + texture2D(sampler0, uvB).rgb) * weight;
    totalWeight += 2.0 * weight;
  }

  vec3 blurred = sum / totalWeight;
  gl_FragColor = vec4(mix(center, blurred, movingMask * strength), 1.0);
}

// Screen-space directional blur for final game image.
// This is a camera/exposure-style blur, not object motion blur: no motion
// vectors, scene depth, or game-specific velocity buffers are required.

#ifdef GL_ES
precision highp float;
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform vec2 u_pixelDelta;  // Destination pixel size, so radius is stable at every input scale.
uniform vec4 u_setting;
varying vec2 v_texcoord0;

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler0, uv).rgb;

  float radiusPixels = clamp(u_setting.x, 0.0, 24.0);
  float angle = u_setting.y * 0.01745329252;
  float strength = clamp(u_setting.z, 0.0, 1.0);

  if (radiusPixels < 0.1 || strength < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  vec2 direction = vec2(cos(angle), sin(angle)) * u_pixelDelta * radiusPixels;
  vec3 sum = center * 4.0;
  float totalWeight = 4.0;

  // Eight symmetric taps around the current pixel. Symmetric sampling avoids
  // introducing a one-sided ghost trail and exposes an easy shutter-radius
  // control even when the emulator has no per-pixel velocity information.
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
  gl_FragColor = vec4(mix(center, blurred, strength), 1.0);
}

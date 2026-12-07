// Temporal screen-space motion blur restored from the previously working version.
// A frame-difference mask gates the original symmetric directional blur.
// It intentionally uses the raw previous game frame, not the accumulated TAA history.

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
uniform vec2 u_pixelDelta;    // Destination pixel size; radius is measured in output pixels.
uniform vec4 u_setting;       // x=radius, y=angle degrees, z=strength, w=history valid.
varying vec2 v_texcoord0;

float Luma(vec3 color) {
  return dot(color, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = texture2D(sampler0, uv).rgb;

  // The original directional frame-difference algorithm is retained. These
  // high limits are intentionally extreme and can smear most of the screen.
  float baseRadiusPixels = clamp(u_setting.x, 0.0, 4096.0);
  float angle = u_setting.y * 0.01745329252;
  float strength = clamp(u_setting.z, 0.0, 128.0);
  // Preserve the previous default radius at strength=1; stronger values
  // expand the shutter radius without forcing two controls to be raised.
  float radiusBoost = 1.0 + 0.25 * max(sqrt(strength) - 1.0, 0.0);
  float radiusPixels = clamp(baseRadiusPixels * radiusBoost, 0.0, 8192.0);

  if (u_setting.w < 0.5 || radiusPixels < 0.1 || strength < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  vec3 previous = texture2D(sampler2, uv).rgb;
  float lumaChange = abs(Luma(center) - Luma(previous));
  float colorChange = length(center - previous);
  float frameDifference = max(lumaChange, colorChange * 0.35);

  // Keep the thresholds from the implementation that was confirmed working.
  float movingMask = smoothstep(0.018, 0.12, frameDifference);
  if (movingMask < 0.001) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  vec2 direction = vec2(cos(angle), sin(angle)) * u_pixelDelta * radiusPixels;
  vec3 sum = center * 4.0;
  float totalWeight = 4.0;

  // Eight symmetric taps; same directional blur as the confirmed version.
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
  // Strength boosts sensitivity to weak frame differences, but never extrapolates
  // past the blurred color (the old raw mix could overshoot when strength > 1).
  float blurAmount = 1.0 - pow(max(1.0 - movingMask, 0.0), strength);
  gl_FragColor = vec4(mix(center, blurred, blurAmount), 1.0);
}

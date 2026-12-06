// Depth-assisted screen-space ambient occlusion.
// When the displayed PSP framebuffer has a sampleable depth attachment, this
// shader estimates local occlusion from neighboring depth samples. It does not
// require normals or per-object motion vectors. If depth is unavailable, it
// falls back to a color-contrast cavity approximation.

#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;  // Current color image.
uniform sampler2D sampler2;  // PSP game depth when u_setting.w is enabled.
uniform vec2 u_texelDelta;
uniform vec4 u_setting;      // x=strength, y=radius, z=crease threshold, w=depth available.
varying vec2 v_texcoord0;

float Luma(vec3 color) {
  return dot(color, vec3(0.299, 0.587, 0.114));
}

float ColorCrease(vec2 uv, float centerLuma, float radius, float threshold) {
  vec2 px = u_texelDelta * radius;
  float sum = 0.0;
  float minLuma = centerLuma;
  float maxLuma = centerLuma;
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
  return clamp(crease * 2.2 * edgeGate, 0.0, 0.55);
}

float DepthOcclusion(vec2 uv, float centerDepth, float radius) {
  vec2 px = u_texelDelta * radius;
  float occlusion = 0.0;

  // A small eight-direction kernel. A neighbor significantly closer to the
  // camera than the current sample acts as a screen-space occluder.
  float bias = 0.0015 + centerDepth * 0.002;
  float falloff = 0.012 + radius * 0.0015;
  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      if (x == 0 && y == 0) continue;
      vec2 offset = vec2(float(x), float(y)) * px;
      float sampleDepth = texture2D(sampler2,
        clamp(uv + offset, vec2(0.001), vec2(0.999))).r;
      float closer = max(centerDepth - sampleDepth, 0.0);
      occlusion += smoothstep(bias, bias + falloff, closer);
    }
  }

  // Avoid outlining the far-plane/background color.
  float foreground = 1.0 - smoothstep(0.985, 1.0, centerDepth);
  return clamp((occlusion / 8.0) * foreground, 0.0, 1.0);
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 color = texture2D(sampler0, uv).rgb;
  float centerLuma = Luma(color);

  float strength = clamp(u_setting.x, 0.0, 1.0);
  float radius = clamp(u_setting.y, 1.0, 6.0);
  float threshold = clamp(u_setting.z, 0.005, 0.25);

  float colorAO = ColorCrease(uv, centerLuma, radius, threshold);
  float ao = colorAO;

  if (u_setting.w > 0.5) {
    float centerDepth = texture2D(sampler2, uv).r;
    float depthAO = DepthOcclusion(uv, centerDepth, radius);
    // Depth is the main signal; color creases add subtle contact definition
    // where the depth buffer is flat or has low precision.
    ao = clamp(depthAO * 0.48 + colorAO * 0.22, 0.0, 0.55);
  }

  ao *= strength;
  gl_FragColor = vec4(color * (1.0 - ao), 1.0);
}

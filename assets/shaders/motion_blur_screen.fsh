// Screen-space optical-flow motion blur for PPSSPP.
// Estimates a local 2D motion field with a 3x3 Lucas-Kanade window.
// No game depth, object IDs, or engine motion vectors are required.
// Inspired by the hierarchical Lucas-Kanade approach in CShade and the
// screen-space shutter sampling approach used by MakeUp UltraFast.
// This is a single-pass mobile-friendly approximation, not a full pyramid.

#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;  // Current unprocessed game image.
uniform sampler2D sampler2;  // Previous unprocessed game image.
uniform vec2 u_texelDelta;   // One source texel.
uniform vec2 u_pixelDelta;   // One destination/output pixel.
uniform vec4 u_timeDelta;    // x = elapsed seconds since previous frame.
uniform vec4 u_setting;      // x = shutter fraction, y = max blur radius (output px), z = sample count, w = history valid.
varying vec2 v_texcoord0;

float Luma(vec3 c) {
  return dot(c, vec3(0.299, 0.587, 0.114));
}

vec3 CurrentAt(vec2 uv) {
  return texture2D(sampler0, clamp(uv, vec2(0.001), vec2(0.999))).rgb;
}

float PreviousLumaAt(vec2 uv) {
  return Luma(texture2D(sampler2, clamp(uv, vec2(0.001), vec2(0.999))).rgb);
}

// Local Lucas-Kanade least-squares estimate. The 3x3 spatial support averages
// noisy per-pixel derivatives, which is much steadier than thresholding raw
// frame differences. Flow is returned in source-pixel units.
vec2 EstimateFlow(vec2 uv, out float confidence) {
  float a = 0.0;
  float b = 0.0;
  float c = 0.0;
  float d = 0.0;
  float e = 0.0;
  float residual = 0.0;
  float residualWeight = 0.0;

  vec2 dx = vec2(u_texelDelta.x, 0.0);
  vec2 dy = vec2(0.0, u_texelDelta.y);

  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      vec2 offset = vec2(float(x), float(y)) * u_texelDelta;
      vec2 sampleUV = uv + offset;

      float center = Luma(CurrentAt(sampleUV));
      float past = PreviousLumaAt(sampleUV);
      float ix = 0.5 * (Luma(CurrentAt(sampleUV + dx)) - Luma(CurrentAt(sampleUV - dx)));
      float iy = 0.5 * (Luma(CurrentAt(sampleUV + dy)) - Luma(CurrentAt(sampleUV - dy)));
      float it = center - past;

      // Gaussian-like weighting favors the center while retaining a 3x3
      // support region to stabilize small movements and camera pans.
      float weight = (x == 0 && y == 0) ? 1.0 : ((x == 0 || y == 0) ? 0.75 : 0.5);
      a += weight * ix * ix;
      b += weight * ix * iy;
      c += weight * iy * iy;
      d += weight * ix * it;
      e += weight * iy * it;
      residual += weight * abs(it);
      residualWeight += weight;
    }
  }

  float trace = a + c;
  float regularizer = max(trace * 0.0005, 0.000002);
  // Diagonal Tikhonov regularization is important for long edges: a single
  // edge constrains motion normal to itself but not along itself. A raw
  // determinant test would discard that useful one-dimensional motion.
  float ar = a + regularizer;
  float cr = c + regularizer;
  float detSafe = max(ar * cr - b * b, 0.00000001);

  vec2 flow;
  flow.x = -(cr * d - b * e) / detSafe;
  flow.y = -(-b * d + ar * e) / detSafe;

  // Reject flat/noisy regions and major scene cuts, but retain well-defined
  // motion perpendicular to a long edge even when the local tensor is rank 1.
  float textureConfidence = smoothstep(0.00008, 0.003, trace);
  float conditioning = clamp(0.45 + (ar * cr - b * b) /
    (trace * trace * 0.18 + 0.0000001), 0.45, 1.0);
  float meanResidual = residual / max(residualWeight, 0.001);
  float residualConfidence = 1.0 - smoothstep(0.18, 0.45, meanResidual);

  // A forward warp check rejects vectors that do not explain the observed
  // previous frame, reducing edge flicker and false blur on animated noise.
  vec2 flowUV = flow * u_texelDelta;
  float warpedPast = PreviousLumaAt(uv - flowUV);
  float currentLuma = Luma(CurrentAt(uv));
  float warpError = abs(currentLuma - warpedPast);
  float warpConfidence = 1.0 - smoothstep(0.025, 0.13, warpError);

  confidence = textureConfidence * conditioning * residualConfidence * warpConfidence;
  return flow;
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 center = CurrentAt(uv);

  float shutter = clamp(u_setting.x, 0.0, 6.0);
  float maxRadius = clamp(u_setting.y, 0.0, 128.0);
  float sampleCount = clamp(floor(u_setting.z + 0.5), 4.0, 16.0);
  float frameTime = u_timeDelta.x;

  if (u_setting.w < 0.5 || shutter < 0.001 || maxRadius < 0.1 ||
      frameTime <= 0.0001 || frameTime > 0.12) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  float flowConfidence = 0.0;
  vec2 flowPixels = EstimateFlow(uv, flowConfidence);
  vec2 flowUV = flowPixels * u_texelDelta;
  vec2 flowOutputPixels = flowUV / u_pixelDelta;
  float flowLength = length(flowOutputPixels);

  // Suppress subpixel noise, then apply a soft confidence ramp instead of a
  // hard frame-difference threshold that flickers on thin moving edges.
  float motionGate = smoothstep(0.35, 1.25, flowLength);
  float blurRadius = min(flowLength * shutter, maxRadius);
  float amount = flowConfidence * motionGate;

  if (amount < 0.015 || blurRadius < 0.25) {
    gl_FragColor = vec4(center, 1.0);
    return;
  }

  vec2 direction = flowUV / max(flowLength, 0.0001);
  vec3 accumulated = vec3(0.0);
  float totalWeight = 0.0;

  // Symmetric shutter integration around the current sample. More samples
  // produce a smoother cinematic streak and reduce the discrete "stepping"
  // seen in the original 8-tap global-direction blur.
  for (int i = 0; i < 16; ++i) {
    if (float(i) < sampleCount) {
      float t = (float(i) + 0.5) / sampleCount - 0.5;
      float normalized = abs(t) * 2.0;
      float weight = 1.0 - 0.35 * normalized;
      vec2 sampleUV = clamp(uv + direction * blurRadius * t,
        vec2(0.001), vec2(0.999));
      accumulated += CurrentAt(sampleUV) * weight;
      totalWeight += weight;
    }
  }

  vec3 blurred = accumulated / max(totalWeight, 0.0001);
  gl_FragColor = vec4(mix(center, blurred, amount), 1.0);
}

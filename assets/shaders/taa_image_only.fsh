// Image-space TAA/upscale resolve for PPSSPP's final-image presentation path.
// Catmull-Rom reconstruction and clipped history are combined with a light
// edge-directed spatial AA filter. No camera jitter/object motion vectors are
// available here, so this remains TAAU-lite rather than full geometry TAA.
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
uniform vec2 u_pixelDelta;
uniform vec4 u_setting;       // x=history weight, y=clip expansion, z=history rejection, w=history valid.
varying vec2 v_texcoord0;

vec3 RGBToYCoCg(vec3 c) {
  return vec3(
    c.r * 0.25 + c.g * 0.5 + c.b * 0.25,
    c.r * 0.5 - c.b * 0.5,
    -c.r * 0.25 + c.g * 0.5 - c.b * 0.25
  );
}

vec3 YCoCgToRGB(vec3 c) {
  return vec3(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z);
}

vec4 CatmullRomWeights(float t) {
  float t2 = t * t;
  float t3 = t2 * t;
  return vec4(
    -0.5 * t + t2 - 0.5 * t3,
    1.0 - 2.5 * t2 + 1.5 * t3,
    0.5 * t + 2.0 * t2 - 1.5 * t3,
    -0.5 * t2 + 0.5 * t3
  );
}

vec3 SampleCatmullRom(vec2 uv) {
  vec2 sourcePosition = uv / u_texelDelta - vec2(0.5);
  vec2 base = floor(sourcePosition);
  vec2 fraction = fract(sourcePosition);
  vec4 wx = CatmullRomWeights(fraction.x);
  vec4 wy = CatmullRomWeights(fraction.y);

  float wx01 = wx.x + wx.y;
  float wx23 = wx.z + wx.w;
  float wy01 = wy.x + wy.y;
  float wy23 = wy.z + wy.w;

  float x01 = wx01 > 0.00001 ? -wx.x / wx01 : 0.0;
  float x23 = wx23 > 0.00001 ? 1.0 + wx.w / wx23 : 1.0;
  float y01 = wy01 > 0.00001 ? -wy.x / wy01 : 0.0;
  float y23 = wy23 > 0.00001 ? 1.0 + wy.w / wy23 : 1.0;

  vec2 halfTexel = u_texelDelta * 0.5;
  vec2 uv00 = clamp((base + vec2(0.5 + x01, 0.5 + y01)) * u_texelDelta, halfTexel, vec2(1.0) - halfTexel);
  vec2 uv10 = clamp((base + vec2(0.5 + x23, 0.5 + y01)) * u_texelDelta, halfTexel, vec2(1.0) - halfTexel);
  vec2 uv01 = clamp((base + vec2(0.5 + x01, 0.5 + y23)) * u_texelDelta, halfTexel, vec2(1.0) - halfTexel);
  vec2 uv11 = clamp((base + vec2(0.5 + x23, 0.5 + y23)) * u_texelDelta, halfTexel, vec2(1.0) - halfTexel);

  vec3 s00 = texture2D(sampler0, uv00).rgb;
  vec3 s10 = texture2D(sampler0, uv10).rgb;
  vec3 s01 = texture2D(sampler0, uv01).rgb;
  vec3 s11 = texture2D(sampler0, uv11).rgb;

  vec3 reconstructed =
    s00 * (wx01 * wy01) +
    s10 * (wx23 * wy01) +
    s01 * (wx01 * wy23) +
    s11 * (wx23 * wy23);

  vec3 localMin = min(min(s00, s10), min(s01, s11));
  vec3 localMax = max(max(s00, s10), max(s01, s11));
  return clamp(reconstructed, localMin, localMax);
}

vec3 ApplySpatialEdgeAA(vec2 uv, vec3 current) {
  vec2 px = u_texelDelta;
  vec3 north = texture2D(sampler0, clamp(uv + vec2(0.0, -px.y), vec2(0.001), vec2(0.999))).rgb;
  vec3 south = texture2D(sampler0, clamp(uv + vec2(0.0,  px.y), vec2(0.001), vec2(0.999))).rgb;
  vec3 west = texture2D(sampler0, clamp(uv + vec2(-px.x, 0.0), vec2(0.001), vec2(0.999))).rgb;
  vec3 east = texture2D(sampler0, clamp(uv + vec2( px.x, 0.0), vec2(0.001), vec2(0.999))).rgb;

  float lc = dot(current, vec3(0.299, 0.587, 0.114));
  float ln = dot(north, vec3(0.299, 0.587, 0.114));
  float ls = dot(south, vec3(0.299, 0.587, 0.114));
  float lw = dot(west, vec3(0.299, 0.587, 0.114));
  float le = dot(east, vec3(0.299, 0.587, 0.114));
  float low = min(lc, min(min(ln, ls), min(lw, le)));
  float high = max(lc, max(max(ln, ls), max(lw, le)));
  float edge = smoothstep(0.025, 0.16, high - low);
  if (edge < 0.001)
    return current;

  vec2 gradient = vec2(le - lw, ls - ln);
  vec2 tangent = vec2(-gradient.y, gradient.x);
  float tangentLength = length(tangent);
  tangent = tangentLength > 0.0001 ? tangent / tangentLength : vec2(1.0, 0.0);

  vec3 a = texture2D(sampler0, clamp(uv + tangent * px * 0.5, vec2(0.001), vec2(0.999))).rgb;
  vec3 b = texture2D(sampler0, clamp(uv - tangent * px * 0.5, vec2(0.001), vec2(0.999))).rgb;
  vec3 c = texture2D(sampler0, clamp(uv + tangent * px * 1.0, vec2(0.001), vec2(0.999))).rgb;
  vec3 d = texture2D(sampler0, clamp(uv - tangent * px * 1.0, vec2(0.001), vec2(0.999))).rgb;
  vec3 edgeAverage = (a + b) * 0.35 + (c + d) * 0.15;
  return mix(current, edgeAverage, edge * 0.28);
}

void main() {
  vec2 uv = v_texcoord0.xy;
  vec3 current = ApplySpatialEdgeAA(uv, SampleCatmullRom(uv));

  if (u_setting.w < 0.5) {
    gl_FragColor = vec4(current, 1.0);
    return;
  }

  vec3 neighborhoodMin = RGBToYCoCg(current);
  vec3 neighborhoodMax = neighborhoodMin;
  for (int y = -1; y <= 1; ++y) {
    for (int x = -1; x <= 1; ++x) {
      vec2 offset = vec2(float(x), float(y)) * u_texelDelta;
      vec3 sampleColor = RGBToYCoCg(texture2D(sampler0,
        clamp(uv + offset, vec2(0.001), vec2(0.999))).rgb);
      neighborhoodMin = min(neighborhoodMin, sampleColor);
      neighborhoodMax = max(neighborhoodMax, sampleColor);
    }
  }

  vec3 history = RGBToYCoCg(texture2D(sampler2, uv).rgb);
  vec3 range = neighborhoodMax - neighborhoodMin;
  float clipExpansion = clamp(u_setting.y, 0.0, 0.25);
  vec3 clippedHistory = clamp(history,
    neighborhoodMin - range * clipExpansion - vec3(0.002),
    neighborhoodMax + range * clipExpansion + vec3(0.002));

  vec3 currentYCoCg = RGBToYCoCg(current);
  float lumaDifference = abs(currentYCoCg.x - clippedHistory.x);
  float chromaDifference = length(currentYCoCg.yz - clippedHistory.yz);
  float difference = max(lumaDifference, chromaDifference * 0.5);
  float reject = clamp(u_setting.z, 0.005, 0.5);
  float confidence = 1.0 - smoothstep(reject, reject * 3.0 + 0.001, difference);
  float localContrast = max(neighborhoodMax.x - neighborhoodMin.x, 0.0);
  float edgeConfidence = 1.0 - 0.35 * smoothstep(0.06, 0.30, localContrast);
  float historyWeight = clamp(u_setting.x, 0.0, 0.9) * confidence * edgeConfidence;

  vec3 resolved = mix(current, YCoCgToRGB(clippedHistory), historyWeight);
  gl_FragColor = vec4(clamp(resolved, 0.0, 1.0), 1.0);
}

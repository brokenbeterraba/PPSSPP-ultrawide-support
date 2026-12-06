// Lightweight temporal screen-space motion blur for PPSSPP.
// Samples the previous presented frame five times along a local edge direction.
// This is an image-space frame-blending effect, not motion-vector reconstruction.
#ifdef GL_ES
precision mediump float;
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform sampler2D sampler2;
uniform vec2 u_texelDelta;
uniform vec4 u_setting;
varying vec2 v_texcoord0;

float luma(vec3 c) {
    return dot(c, vec3(0.299, 0.587, 0.114));
}

void main() {
    vec2 uv = v_texcoord0;
    vec3 currentColor = texture2D(sampler0, uv).rgb;

    // Approximate an edge tangent to give the temporal trail a direction.
    vec2 dx = vec2(u_texelDelta.x, 0.0);
    vec2 dy = vec2(0.0, u_texelDelta.y);
    float gx = luma(texture2D(sampler0, uv + dx).rgb) - luma(texture2D(sampler0, uv - dx).rgb);
    float gy = luma(texture2D(sampler0, uv + dy).rgb) - luma(texture2D(sampler0, uv - dy).rgb);
    vec2 direction = vec2(-gy, gx);
    float directionLength = length(direction);
    direction = directionLength > 0.0001 ? direction / directionLength : vec2(1.0, 0.0);

    float strength = clamp(u_setting.x, 0.0, 1.0);
    float radius = clamp(u_setting.y, 0.0, 4.0);
    vec2 offset = direction * u_texelDelta * radius;

    // Five weighted taps from the previous frame.
    vec3 historyBlur = texture2D(sampler2, uv).rgb * 0.40;
    historyBlur += texture2D(sampler2, uv - offset).rgb * 0.24;
    historyBlur += texture2D(sampler2, uv + offset).rgb * 0.24;
    historyBlur += texture2D(sampler2, uv - offset * 2.0).rgb * 0.06;
    historyBlur += texture2D(sampler2, uv + offset * 2.0).rgb * 0.06;

    gl_FragColor = vec4(mix(currentColor, historyBlur, strength), 1.0);
}

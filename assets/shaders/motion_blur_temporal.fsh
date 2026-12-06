// Lightweight screen-space temporal motion blur.
// Uses the current and previous presented frames. This is frame blending,
// not motion-vector blur; trails are expected and configurable.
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
    vec3 previousColor = texture2D(sampler2, uv).rgb;

    // Estimate a screen-space direction from the local luminance gradient.
    vec2 dx = vec2(u_texelDelta.x, 0.0);
    vec2 dy = vec2(0.0, u_texelDelta.y);
    float gx = luma(texture2D(sampler0, uv + dx).rgb) - luma(texture2D(sampler0, uv - dx).rgb);
    float gy = luma(texture2D(sampler0, uv + dy).rgb) - luma(texture2D(sampler0, uv - dy).rgb);
    vec2 direction = vec2(-gy, gx);
    float directionLength = length(direction);
    direction = directionLength > 0.0001 ? direction / directionLength : vec2(1.0, 0.0);

    // Temporal change gates the blur so static areas stay comparatively sharp.
    float temporalChange = clamp(length(currentColor - previousColor) * 2.5, 0.0, 1.0);
    float strength = clamp(u_setting.x, 0.0, 1.0) * temporalChange;
    float radius = clamp(u_setting.y, 0.0, 4.0);

    // Five taps along the estimated screen-space direction.
    vec2 offset = direction * u_texelDelta * radius;
    vec3 blurred = currentColor * 0.40;
    blurred += texture2D(sampler0, uv - offset).rgb * 0.24;
    blurred += texture2D(sampler0, uv + offset).rgb * 0.24;
    blurred += texture2D(sampler0, uv - offset * 2.0).rgb * 0.06;
    blurred += texture2D(sampler0, uv + offset * 2.0).rgb * 0.06;

    gl_FragColor = vec4(mix(currentColor, blurred, strength), 1.0);
}

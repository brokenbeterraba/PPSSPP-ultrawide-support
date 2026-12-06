// Screen-space temporal anti-aliasing for PPSSPP.
// Simple frame accumulation. Ghosting is expected by design.
#ifdef GL_ES
precision mediump float;
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform sampler2D sampler2;
uniform vec4 u_setting;
varying vec2 v_texcoord0;

void main() {
    vec2 uv = v_texcoord0;
    vec3 currentColor = texture2D(sampler0, uv).rgb;
    vec3 historyColor = texture2D(sampler2, uv).rgb;

    // Setting 1: history contribution (0 = current frame only, 1 = history only).
    float historyWeight = clamp(u_setting.x, 0.0, 0.95);
    gl_FragColor = vec4(mix(currentColor, historyColor, historyWeight), 1.0);
}

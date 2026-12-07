// Snapdragon Game Super Resolution 1 (GSR1) compatibility port for PPSSPP.
// Based on the Qualcomm Snapdragon Game Studios GLSL mobile implementation.
// The textureGather operations are expressed as four texture2D samples so this
// shader can pass through PPSSPP's GLSL 1.00 post-shader translation path.
//
// Copyright (c) 2025, Qualcomm Innovation Center, Inc.
// SPDX-License-Identifier: BSD-3-Clause
//
// This compatibility path replaces native textureGather with four ordinary
// texture2D samples so the shader works with PPSSPP's GLSL 1.00 translator.
// Output coordinates are supplied by the actual destination viewport; input
// texel offsets always use the original source texture size.

#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump int;
#endif

uniform sampler2D sampler0;
uniform vec2 u_texelDelta;
uniform vec2 u_pixelDelta;
uniform vec4 u_setting;
varying vec2 v_texcoord0;

vec4 gatherGreen(vec2 coord) {
    vec2 halfTexel = u_texelDelta * 0.5;
    return vec4(
        texture2D(sampler0, coord + vec2(-halfTexel.x, -halfTexel.y)).g,
        texture2D(sampler0, coord + vec2( halfTexel.x, -halfTexel.y)).g,
        texture2D(sampler0, coord + vec2( halfTexel.x,  halfTexel.y)).g,
        texture2D(sampler0, coord + vec2(-halfTexel.x,  halfTexel.y)).g
    );
}

vec2 weightY(float dx, float dy, float c, float std) {
    float x = (dx * dx + dy * dy) * 0.55 + clamp(abs(c) * std, 0.0, 1.0);
    float wA = x - 4.0;
    float wB = x * wA - wA;
    wA *= wA;
    float w = wB * wA;
    return vec2(w, w * c);
}

void main() {
    // Qualcomm mobile defaults: threshold 8/255 and edge sharpness 2.
    float edgeThreshold = clamp(u_setting.y, 0.005, 0.12);
    float edgeSharpness = clamp(u_setting.x, 0.5, 3.0);

    vec2 inputSize = vec2(1.0) / u_texelDelta;
    // v_texcoord0 is already interpolated at the output fragment center.
    // Snapping it a second time to the output-pixel grid shifts the 12-tap
    // reconstruction when the source viewport is cropped or not 1:1 mapped.
    // SGSR1 computes its source-space position directly from the interpolated UV.
    vec2 sourceUV = clamp(v_texcoord0, vec2(0.0), vec2(1.0));
    vec4 color = texture2D(sampler0, sourceUV);
    vec2 imgCoord = vec2(sourceUV.x * inputSize.x - 0.5,
                         sourceUV.y * inputSize.y + 0.5);
    vec2 imgCoordPixel = floor(imgCoord);
    vec2 coord = imgCoordPixel * u_texelDelta;
    vec2 pl = imgCoord - imgCoordPixel;

    vec4 left = gatherGreen(coord);
    float edgeVote = abs(left.z - left.y) + abs(color.g - left.y) + abs(color.g - left.z);

    if (edgeVote > edgeThreshold) {
        coord.x += u_texelDelta.x;
        vec4 right = gatherGreen(coord + vec2(u_texelDelta.x, 0.0));
        vec4 upDown;
        upDown.xy = gatherGreen(coord + vec2(0.0, -u_texelDelta.y)).wz;
        upDown.zw = gatherGreen(coord + vec2(0.0,  u_texelDelta.y)).yx;

        float mean = (left.y + left.z + right.x + right.w) * 0.25;
        left -= vec4(mean);
        right -= vec4(mean);
        upDown -= vec4(mean);
        float center = color.g - mean;

        float sum = abs(left.x) + abs(left.y) + abs(left.z) + abs(left.w)
                  + abs(right.x) + abs(right.y) + abs(right.z) + abs(right.w)
                  + abs(upDown.x) + abs(upDown.y) + abs(upDown.z) + abs(upDown.w);
        float std = 2.181818 / max(sum, 0.00001);

        vec2 aWY = weightY(pl.x,      pl.y + 1.0, upDown.x, std);
        aWY += weightY(pl.x - 1.0, pl.y + 1.0, upDown.y, std);
        aWY += weightY(pl.x - 1.0, pl.y - 2.0, upDown.z, std);
        aWY += weightY(pl.x,      pl.y - 2.0, upDown.w, std);
        aWY += weightY(pl.x + 1.0, pl.y - 1.0, left.x, std);
        aWY += weightY(pl.x,      pl.y - 1.0, left.y, std);
        aWY += weightY(pl.x,       pl.y,      left.z, std);
        aWY += weightY(pl.x + 1.0, pl.y,      left.w, std);
        aWY += weightY(pl.x - 1.0, pl.y - 1.0, right.x, std);
        aWY += weightY(pl.x - 2.0, pl.y - 1.0, right.y, std);
        aWY += weightY(pl.x - 2.0, pl.y,      right.z, std);
        aWY += weightY(pl.x - 1.0, pl.y,      right.w, std);

        float finalY = aWY.y / (abs(aWY.x) > 0.00001 ? aWY.x : 0.00001);
        float maxY = max(max(left.y, left.z), max(right.x, right.w));
        float minY = min(min(left.y, left.z), min(right.x, right.w));
        finalY = clamp(edgeSharpness * finalY, minY, maxY);

        float deltaY = clamp(finalY - center, -23.0 / 255.0, 23.0 / 255.0);
        color.rgb = clamp(color.rgb + vec3(deltaY), 0.0, 1.0);
    }

    gl_FragColor = vec4(color.rgb, 1.0);
}

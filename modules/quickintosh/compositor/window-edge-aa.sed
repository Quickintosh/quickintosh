/float cornerAlpha  = 1.0 - smoothstep(-1.5, 0.5, cornerSdf);/a\
    // Measure the footprint before any window fragments are discarded.\
    float edgeHalfPx = 0.65 * clamp(fwidth(cornerSdf), 1.0, 1.5);\
    if (!hasMask) cornerAlpha = 1.0 - smoothstep(-edgeHalfPx, edgeHalfPx, cornerSdf);
/if (cornerSdf > 0.0) discard;/d
/float ring = .*smoothstep(-tail, -core, cornerSdf);/a\
#ifndef HYPRGLASS_FEATURE_CONTOUR\
        if (!hasMask) {\
            // Integrate the narrow highlight across the pixel footprint.\
            vec4 d = cornerSdf + edgeHalfPx * vec4(-0.75, -0.25, 0.25, 0.75);\
            ring = dot((1.0 - smoothstep(-core, 0.0, d)) * smoothstep(-tail, -core, d), vec4(0.25));\
        }\
#endif

"use strict";

function photometricMeasure(visit, star) {
    const need = (condition, code) => { if (!condition) throw Error(code); };
    const {pixels, mask, offset, maskOffset} = star;
    need([pixels, mask].every(a => Array.isArray(a) && a.length === 81) &&
         [offset, maskOffset].every(a => Array.isArray(a) && a.length === 2), "STAMP_SHAPE");
    need(offset.concat(maskOffset).every(v => Number.isFinite(v) && Math.abs(v) <= 0.5),
         "PIXEL_OFFSET");
    need(mask.every(v => Number.isInteger(v) && v >= 0 && v <= 65535), "MASK_TYPE");
    need([visit.fwhm, visit.saturation].every(v => Number.isFinite(v) && v > 0) &&
         Number.isFinite(visit.zeroPoint), "VISIT_CALIBRATION");
    if (offset.some((v, i) => Math.abs(v - maskOffset[i]) > 0.02)) return {status:"maskGridMismatch"};
    if (pixels.some(v => !Number.isFinite(v)) || mask.some(v => v & (0xFFFF ^ 2050))) {
        return {status:"maskedOrNonfinite"};
    }
    if (Math.max(...pixels) >= 0.8 * visit.saturation) return {status:"nearSaturation"};
    const profile = visit.empirical;
    need(Array.isArray(profile) && profile.length === 529 && profile.every(Number.isFinite), "PSF_SHAPE");
    const sum = a => a.reduce((s, v) => s + v, 0);
    need(Math.abs(sum(profile) - 1) <= 1e-5 &&
         sum(profile.map(v => Math.max(-v, 0))) <= 0.02 &&
         profile.indexOf(Math.max(...profile)) === 264, "PSF_NORMALIZATION");
    const normalize = values => {
        const total = sum(values);
        need(total > 0 && Number.isFinite(total), "PSF_MASS");
        return values.map(v => v / total);
    };
    const original = normalize(profile.map(v => Math.max(v, 0)));
    const axis = Array.from({length: 9}, (_, i) => i - 4);
    const empirical = [];
    for (const y of axis) for (const x of axis) {
        const fx = 11 + x - offset[0], fy = 11 + y - offset[1];
        const ix = Math.floor(fx), iy = Math.floor(fy);
        const a = fx - ix, b = fy - iy, i = 23 * iy + ix;
        empirical.push((1-b)*(1-a)*original[i] + (1-b)*a*original[i+1] +
                       b*(1-a)*original[i+23] + b*a*original[i+24]);
    }
    const empiricalMass = sum(empirical);
    need(empiricalMass >= 0.90 && empiricalMass <= 1.00001, "PSF_RETAINED_MASS");
    const sigma = visit.fwhm / 2.354820045;
    const quadrature = [-0.375, -0.125, 0.125, 0.375];
    const g = delta => axis.map(x => sum(quadrature.map(q => Math.exp(-0.5 * ((x + q - delta)/sigma)**2)))/4);
    const gx = g(offset[0]), gy = g(offset[1]);
    const gaussian = gy.flatMap(y => gx.map(x => x*y));

    // The full symmetric 9 by 9 grid makes the constant, x and y columns orthogonal.
    const x = pixels.map((_, i) => i % 9 - 4), y = pixels.map((_, i) => Math.floor(i / 9) - 4);
    const dot = (a, b) => sum(a.map((v, i) => v * b[i]));
    function fit(p) {
        const avg = sum(p)/81, ax = dot(p,x)/540, ay = dot(p,y)/540;
        const residual = p.map((v,i) => v - avg - ax*x[i] - ay*y[i]);
        const norm = dot(residual,residual);
        need(norm > 0 && Number.isFinite(norm), "PSF_DEGENERATE");
        return dot(residual,pixels)/norm;
    }
    const fluxes = {empirical:fit(normalize(empirical)), gaussian:fit(normalize(gaussian))};
    if (Object.values(fluxes).some(v => !Number.isFinite(v) || v <= 0)) {
        return {status:"nonpositiveFit"};
    }
    const magnitudes = Object.fromEntries(Object.entries(fluxes).map(([m,v]) =>
        [m, visit.zeroPoint - 2.5 * Math.log10(v)]));
    return {status:"ok", fluxes, magnitudes};
}

if (typeof module !== "undefined") module.exports = photometricMeasure;

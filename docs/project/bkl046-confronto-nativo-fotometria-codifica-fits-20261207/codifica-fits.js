"use strict";

function photometryFitsDecoder(spec) {
    if (!spec || spec.sciimg.bitpix !== -32 || spec.mskimg.bitpix !== 16 ||
        ![spec.sciimg, spec.mskimg].every(x => x.bscale === 1 && x.bzero === 0)) {
        throw Error("FITS_ENCODING");
    }
    return {
        science(value) {
            if (!Number.isFinite(value) || Math.fround(value) !== value) throw Error("SCIENCE_DN");
            return value;
        },
        mask(value) {
            if (!Number.isInteger(value) || value < -32768 || value > 32767) throw Error("MASK_SIGNED_16");
            return value & 0xFFFF;
        }
    };
}

if (typeof module !== "undefined") module.exports = photometryFitsDecoder;

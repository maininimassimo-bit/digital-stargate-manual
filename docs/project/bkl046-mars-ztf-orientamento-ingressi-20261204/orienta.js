"use strict";

const transforms = {
    direct: (x,y,w,h) => [x,y],
    flipX: (x,y,w,h) => [w-1-x,y],
    flipY: (x,y,w,h) => [x,h-1-y],
    flipXY: (x,y,w,h) => [w-1-x,h-1-y],
};

function arcseconds(a, d, b, e) {
    const k = Math.PI / 180;
    const h = Math.sin((d-e)*k/2)**2 + Math.cos(d*k)*Math.cos(e*k)*Math.sin((a-b)*k/2)**2;
    return 7200*Math.asin(Math.sqrt(Math.max(0, Math.min(1, h))))/k;
}

function bindZtfViewOrientation(window, reference, policy) {
    const image = window.mainView.image;
    if (image.width !== reference.width || image.height !== reference.height ||
        image.numberOfChannels !== 1 || image.isReal !== true || window.hasAstrometricSolution !== true)
        throw new Error("ZTF_VIEW_GEOMETRY_OR_WCS");
    if (reference.referenceFrame !== "ICRS" || reference.sentinels.length !== 5 ||
        !Object.prototype.hasOwnProperty.call(transforms, policy.transform) || ![0,0.5].includes(policy.pixelCenterOffset) ||
        !Number.isFinite(policy.maxArcsec) || policy.maxArcsec <= 0)
        throw new Error("ZTF_VIEW_UNREVIEWED_CONVENTION");

    const compatible = [];
    for (const [name, transform] of Object.entries(transforms)) {
        const samples = reference.sentinels.map(row => {
            const [x,y] = transform(row[0], row[1], reference.width, reference.height);
            return [x,y,row[2]];
        });
        if (!samples.every(([x,y,value]) => image.sample(x,y,0) === value)) continue;
        for (const offset of [0,0.5]) {
            const distances = samples.map(([x,y], i) => {
                const expected = reference.sentinels[i];
                const point = window.imageToCelestial(x+offset,y+offset);
                return point && Number.isFinite(point.x) && Number.isFinite(point.y) &&
                    point.x >= 0 && point.x < 360 && Math.abs(point.y) <= 90
                    ? arcseconds(point.x,point.y,expected[3],expected[4]) : Infinity;
            });
            const maxArcsec = Math.max(...distances);
            if (maxArcsec <= policy.maxArcsec)
                compatible.push({transform:name,pixelCenterOffset:offset,maxArcsec,samples});
        }
    }
    if (compatible.length !== 1)
        throw new Error("ZTF_VIEW_NONUNIQUE_OR_INCOMPATIBLE");
    const result = compatible[0];
    if (result.transform !== policy.transform || result.pixelCenterOffset !== policy.pixelCenterOffset)
        throw new Error("ZTF_VIEW_CONVENTION_DIFFERS");
    return result;
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {bindZtfViewOrientation};
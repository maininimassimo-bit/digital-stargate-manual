"use strict";

function bindPhotometryRaster(plan, windows, policy, authority, photometricMeasure) {
    const need = (condition, code) => { if (!condition) throw Error(code); };
    const roles = ["science", "mask"];
    const transforms = {
        direct: (x,y,w,h) => [x,y],
        flipX: (x,y,w,h) => [w-1-x,y],
        flipY: (x,y,w,h) => [x,h-1-y],
        flipXY: (x,y,w,h) => [w-1-x,h-1-y],
    };
    need(policy && windows && authority && typeof authority.checkInput === "function" &&
        typeof authority.checkStamp === "function" && typeof photometricMeasure === "function",
        "ADAPTER_SCOPE");
    need(plan && Array.isArray(plan.stars) && plan.stars.length > 0 &&
         new Set(plan.stars.map(star => star.id)).size === plan.stars.length, "STAR_ROSTER");
    const readers = {};
    for (const role of roles) {
        const window = windows[role];
        const image = window && window.mainView && window.mainView.image;
        const spec = plan.images[role];
        const orientation = policy[role];
        need(Object.prototype.hasOwnProperty.call(transforms, orientation), "RASTER_CONVENTION");
        need(image && Number.isSafeInteger(spec.width) && Number.isSafeInteger(spec.height) &&
            spec.width >= 9 && spec.height >= 9 && image.width === spec.width &&
            image.height === spec.height && image.numberOfChannels === 1 &&
            typeof image.sample === "function", "RASTER_GEOMETRY");
        need(authority.checkInput(plan.field, plan.visit, role, window, spec) === true, "INPUT_CUSTODY");
        readers[role] = (center, key) => {
            need(Array.isArray(center) && center.length === 2, "STAMP_CENTER");
            const [cx, cy] = center;
            need(Number.isSafeInteger(cx) && Number.isSafeInteger(cy) &&
                cx >= 4 && cy >= 4 && cx < spec.width-4 && cy < spec.height-4, "STAMP_OUTSIDE");
            const values = [];
            for (let y = cy-4; y <= cy+4; y++) for (let x = cx-4; x <= cx+4; x++) {
                const [px,py] = transforms[orientation](x,y,spec.width,spec.height);
                values.push(image.sample(px,py,0));
            }
            need(authority.checkStamp(plan.field,plan.visit,key,role,values) === true, "STAMP_READBACK");
            return values;
        };
    }
    const records = [];
    for (const star of plan.stars) {
        const pixels = readers.science(star.scienceCenter, star.id);
        const mask = readers.mask(star.maskCenter, star.id);
        records.push({id:star.id,...photometricMeasure(plan,{...star,pixels,mask})});
    }
    return records;
}

if (typeof module !== "undefined") module.exports = bindPhotometryRaster;

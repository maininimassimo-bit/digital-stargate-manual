/* Photometry on detector-oriented NGC288 stamp planes. No reader or process control. */
function measureN(islandInput) {
    const {size, sci, dq, pam, exposureSeconds, neighbor, protocol, references} = islandInput;
    const center = protocol.stampRadius;
    const length = size * size;
    if (size !== center * 2 + 1 || exposureSeconds !== 130 ||
        [sci, dq, pam].some((plane) => plane.length !== length)) {
        throw new Error("BAD_PLANE_GEOMETRY");
    }
    const radius2 = new Int32Array(length);
    const saturated = new Uint8Array(length);
    const clean = new Uint8Array(length);
    const coreLimit = protocol.coreRadius ** 2;
    const apertureLimit = protocol.radius ** 2;
    for (let i=0; i<length; i++) {
        const x=i % size-center;
        const y=Math.floor(i / size)-center;
        radius2[i]=x*x+y*y;
        if (!Number.isInteger(dq[i]) || dq[i]<0 || dq[i]>65535 ||
            !Number.isFinite(pam[i]) || pam[i]<=0) {
            throw new Error("BAD_PLANE_SAMPLE");
        }
        saturated[i]=Number((dq[i]&protocol.fullWellBit)!==0);
        clean[i]=Number(protocol.allowedDQ.includes(dq[i]) && Number.isFinite(sci[i]));
    }
    const owned=new Uint8Array(length);
    const trail=[];
    let componentsAtCore=0;
    for (let seed=0; seed<length; seed++) {
        if (radius2[seed]>coreLimit || !saturated[seed] || owned[seed]) {
            continue;
        }
        componentsAtCore++;
        const queue=[seed];
        owned[seed]=1;
        for (let j=0; j<queue.length; j++) {
            const here=queue[j];
            trail.push(here);
            const x=here % size;
            const y=Math.floor(here / size);
            for (let row=Math.max(0,y-1); row<=Math.min(size-1,y+1); row++) {
                for (let col=Math.max(0,x-1); col<=Math.min(size-1,x+1); col++) {
                    const next=row*size+col;
                    if (saturated[next] && !owned[next]) {
                        owned[next]=1;
                        queue.push(next);
                    }
                }
            }
        }
    }
    const result={componentsAtCore};
    const fail=(status)=>({...result,status});
    if (componentsAtCore!==1) {
        return fail("NO_UNIQUE_FULL_WELL_COMPONENT");
    }
    const ys=trail.map((i)=>Math.floor(i / size));
    const trailRadius2=Math.max(...trail.map((i)=>radius2[i]));
    result.trailPixels=trail.length;
    result.trailSpanY=Math.max(...ys)-Math.min(...ys)+1;
    result.trailMaxRadius=Math.sqrt(trailRadius2);
    if (trailRadius2>(protocol.radius-1)**2) {
        return fail("TRAIL_NOT_CONTAINED");
    }
    if (dq.some((flag,i)=>radius2[i]<=apertureLimit && (flag&protocol.ADCBit)!==0)) {
        return fail("ADC_CLIPPING");
    }
    if (saturated.some((value,i)=>value && radius2[i]<=apertureLimit && !owned[i])) {
        return fail("OTHER_SATURATION");
    }
    if (neighbor!==null && neighbor<=protocol.radius) {
        return fail("CROWDING");
    }

    const region=[];
    Object.assign(result,{nominalPixels:0,usedPixels:0,badCore:0,badTrail:0,
        cr4096InAperture:0,cr4096InCore:0,cr4096InTrail:0});
    for (let i=0; i<length; i++) {
        const target=owned[i] && (dq[i]===protocol.fullWellBit || dq[i]===(protocol.fullWellBit|64)) &&
            Number.isFinite(sci[i]);
        const good=clean[i] || target;
        const core=radius2[i]<=coreLimit;
        const inAperture=radius2[i]<=apertureLimit;
        const cr=(dq[i]&4096)!==0;
        result.badCore+=Number(core && !good);
        result.badTrail+=Number(Boolean(owned[i] && !target));
        result.cr4096InCore+=Number(core && cr);
        result.cr4096InTrail+=Number(Boolean(owned[i] && cr));
        if (inAperture) {
            result.nominalPixels++;
            result.cr4096InAperture+=Number(cr);
            if (good) {
                region.push(i);
            }
        }
    }
    result.usedPixels=region.length;
    result.support=result.usedPixels/result.nominalPixels;
    if (result.badCore || result.badTrail || result.support<protocol.minimumSupport) {
        return fail("INSUFFICIENT_SUPPORT");
    }

    const flux=Array.from(sci,(value,i)=>Number.isFinite(value)?value*pam[i]/exposureSeconds:Number.NaN);
    const measurements=[];
    for (let k=0; k<protocol.skyAnnuli.length; k++) {
        const sky=protocol.skyAnnuli[k];
        const background=[];
        for (let i=0; i<length; i++) {
            if (clean[i] && radius2[i]>=sky[0]**2 && radius2[i]<=sky[1]**2) {
                background.push(flux[i]);
            }
        }
        if (background.length<protocol.minimumSky) {
            return fail("INSUFFICIENT_BACKGROUND");
        }
        background.sort((a,b)=>a-b);
        const centerIndex=Math.floor(background.length/2);
        const median=background.length%2?background[centerIndex]:(background[centerIndex]+background[centerIndex-1])/2;
        const rate=region.reduce((sum,i)=>sum+(flux[i]-median),0);
        if (!(rate>0)) {
            return fail("NONPOSITIVE_SIGNAL");
        }
        const expected=references[k];
        const errorsPct=expected.map((reference)=>100*(rate-reference)/reference);
        measurements.push({sky,rate,expected,errorsPct,
            bothWithinFivePct:errorsPct.every((value)=>Math.abs(value)<=protocol.maxDifferencePct)});
    }
    return {...result,status:"MEASURED",measurements,
        withinFivePctBothBackgrounds:measurements.every((m)=>m.bothWithinFivePct)};
}
if (typeof module!=="undefined") {
    module.exports=measureN;
}

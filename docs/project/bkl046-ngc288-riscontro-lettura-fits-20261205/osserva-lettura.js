/* Prospective PixInsight FITS read probe. Run only through an admitted R4 parent. */
const NGC288Probe = (() => {
    const orientations=[
        {name:"direct",x:false,y:false},{name:"flip-x",x:true,y:false},
        {name:"flip-y",x:false,y:true},{name:"flip-both",x:true,y:true},
    ];
    function match(plane,values,orientation) {
        const {width,height,data,bitpix}=plane;
        const seen=(i)=>{
            const x=i % width;
            const y=Math.floor(i / width);
            return values[(orientation.y?height-1-y:y)*width+(orientation.x?width-1-x:x)];
        };
        let low=0,high=0;
        for (let i=1;i<data.length;i++) {
            if (data[i]<data[low]) low=i;
            if (data[i]>data[high]) high=i;
        }
        const span=data[high]-data[low];
        const range=seen(high)-seen(low);
        if (!span) {
            return values.every((sample)=>sample===values[0])?
                {orientation:orientation.name,constant:true,observed:values[0]}:null;
        }
        if (!(range>0)) return null;
        const gain=range/span;
        const intercept=seen(low)-gain*data[low];
        let error=0;
        for (let i=0;i<data.length;i++) {
            error=Math.max(error,Math.abs((seen(i)-seen(low))/gain-(data[i]-data[low])));
        }
        const tolerance=bitpix>0?.249:Math.max(1e-10,span*2e-6);
        if (!(error<=tolerance)) return null;
        return {orientation:orientation.name,gain,intercept,maxPhysicalResidual:error,tolerance,constant:false};
    }
    function run(plan,read) {
        if (plan.schema!=="BKL046_NGC288_PIXINSIGHT_FITS_READ_PROBE_V1" ||
            plan.sourceArchiveSha256!=="39e9e90ce5569d5a791d2f6d6eb81d309d9d5e019296b3eaf75c406ef29090a7" ||
            Object.keys(plan.planes).length!==12) {
            throw new Error("BAD_READER_PLAN");
        }
        const key=/^(measured|maskSensitive)-(sci|err|pam|archived-dq|replay-dq|clear4096-dq)\.fits$/;
        const matches={};
        const verified=[];
        const rejected=[];
        let shared=orientations.map((mode)=>mode.name);
        for (const leaf of Object.keys(plan.planes).sort()) {
            const plane=plan.planes[leaf];
            if (!key.test(leaf) || plane.width!==61 || plane.height!==61 || ![-64,-32,32].includes(plane.bitpix) ||
                plane.data.length!==3721 || !plane.data.every(Number.isFinite)) {
                throw new Error("BAD_PLANE_PLAN:"+leaf);
            }
            try {
                const image=read(leaf);
                if (image.width!==plane.width || image.height!==plane.height || image.channels!==1 ||
                    image.samples.length!==plane.data.length || !image.samples.every(Number.isFinite)) {
                    throw new Error("INCOMPLETE_OR_INVALID_SAMPLES");
                }
                const modes=orientations.map((mode)=>match(plane,image.samples,mode)).filter(Boolean);
                if (!modes.length) throw new Error("NO_AFFINE_SAMPLE_MAPPING");
                matches[leaf]={decodedBits:image.bits,decodedReal:image.real,alternatives:modes};
                shared=shared.filter((name)=>modes.some((mode)=>mode.orientation===name));
                verified.push(leaf);
            } catch (error) {
                rejected.push({leaf,error:String(error.message||error)});
            }
        }
        return {schema:"BKL046_NGC288_FITS_READ_OBSERVATION_V1",verified,rejected,matches,
            commonOrientations:shared,consistent:verified.length===12 && shared.length===1};
    }
    return {run};
})();
if (typeof module!=="undefined") {
    module.exports=NGC288Probe;
} else {
    const args=Runtime.jsArguments;
    if (args.length!==1) throw new Error("ONE_STAGED_PROBE_DIRECTORY_REQUIRED");
    const directory=args[0];
    const plan=JSON.parse(File.readTextFile(directory+"/plan.json"));
    const observation=NGC288Probe.run(plan,(leaf)=>{
        const windows=ImageWindow.open(directory+"/"+leaf,"","non-interactive");
        try {
            if (windows.length!==1) throw new Error("ONE_IMAGE_PER_PLANE_REQUIRED");
            const image=windows[0].mainView.image;
            const samples=[];
            for (let y=0;y<image.height;y++) {
                for (let x=0;x<image.width;x++) samples.push(image.sample(x,y,0));
            }
            return {width:image.width,height:image.height,channels:image.numberOfChannels,
                bits:image.bitsPerSample,real:image.isReal,samples};
        } finally {
            for (const window of windows) window.forceClose();
        }
    });
    console.writeln("NGC288_FITS_READ_OBSERVATION "+JSON.stringify(observation));
}

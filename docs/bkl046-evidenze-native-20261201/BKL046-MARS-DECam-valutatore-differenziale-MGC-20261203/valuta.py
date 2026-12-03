from hashlib import sha256
from pathlib import Path
import json
import sys


MANIFEST_SHA256 = "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f"
DECODER_SHA256 = "fb26ff677fa92babc1e9450b13e54420fd03fab385d53c2a49da52c20cbb5126"
ARMS = ("original","gradientOnly","gradientAndSources")


def digest(data):
    return sha256(data).hexdigest()


def read_checked(path, pin):
    raw=Path(path).read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"DIFFERENTIAL_PIN:{Path(path).name}")
    return raw


class Differential:
    def __init__(self, dataset, archive, decoder):
        from astropy.io import fits
        from astropy.wcs import WCS
        from io import BytesIO
        import numpy as np

        self.np=np
        self.wcs=WCS
        dataset,archive,decoder=map(Path,(dataset,archive,decoder))
        self.manifest=json.loads(read_checked(dataset/"manifest.json",MANIFEST_SHA256))
        namespace={"__name__":"pinned_model_reader","__file__":str(decoder)}
        exec(compile(read_checked(decoder,DECODER_SHA256),str(decoder),"exec"),namespace)
        self.parse=namespace["product"]
        self.namespace=namespace
        w,h=self.manifest["geometry"]
        self.dimensions=(h,w)
        self.grid=np.meshgrid(np.linspace(0,w-1,33),np.linspace(0,h-1,33))
        self.inputs={}
        for arm in ARMS:
            baseline=arm=="original"
            info=self.manifest["original"] if baseline else self.manifest["variants"][arm]
            parent=archive/"BKL046-MARS-DECam-ingressi-piano-20261203" if baseline else dataset
            raw=read_checked(parent/info["name"],info["sha256"])
            if len(raw)!=info["bytes"]:
                raise ValueError("DIFFERENTIAL_INPUT_SIZE")
            with fits.open(BytesIO(raw),memmap=False) as stack:
                hdu=stack[0]
                if (len(stack)!=1 or hdu.verify_checksum()!=1 or hdu.verify_datasum()!=1 or
                        hdu.header["BITPIX"]!=-32 or hdu.data.shape!=self.dimensions or
                        not np.isfinite(hdu.data).all()):
                    raise ValueError("DIFFERENTIAL_INPUT_FITS")
                if baseline:
                    self.header=hdu.header.copy()
                    self.sky=self.sky_grid(self.header)
                else:
                    self.match_wcs(hdu.header)
                self.inputs[arm]=hdu.data.astype(np.float64)

    def sky_grid(self, header):
        solution=self.wcs(header,naxis=2).celestial
        if not solution.has_celestial:
            raise ValueError("DIFFERENTIAL_MODEL_WCS_MISSING")
        return solution.pixel_to_world(*self.grid)

    def match_wcs(self, header):
        np=self.np
        error=self.sky.separation(self.sky_grid(header)).arcsec
        if not np.isfinite(error).all() or np.max(error)>1e-6:
            raise ValueError("DIFFERENTIAL_MODEL_WCS_DRIFT")
        return float(np.max(error))

    def evaluate(self, models, model_pins):
        """Measure exact supplied bytes. The caller must attest run provenance and common units externally."""
        np=self.np
        if set(models)!=set(ARMS) or set(model_pins)!=set(ARMS):
            raise ValueError("DIFFERENTIAL_ARM_SET")
        model_values={}
        identity={}
        for arm in ARMS:
            raw=models[arm]
            pin=model_pins[arm]
            if type(raw) is not bytes or digest(raw)!=pin:
                raise ValueError(f"DIFFERENTIAL_MODEL_PIN:{arm}")
            header,pixels=self.parse(raw)
            if pixels.shape!=self.dimensions or not np.isfinite(pixels).all():
                raise ValueError("DIFFERENTIAL_MODEL_SAMPLES")
            identity[arm]=dict(sha256=pin,samples=int(pixels.size),wcsMaximumOffsetArcsec=self.match_wcs(header))
            model_values[arm]=pixels.astype(np.float64)
        truth=self.inputs["gradientOnly"]-self.inputs["original"]
        delta=model_values["gradientOnly"]-model_values["original"]
        reference=truth-np.mean(truth)
        estimated=delta-np.mean(delta)
        error=delta-truth
        offset=float(np.mean(error))
        gain=float(np.mean(estimated*reference)/np.mean(reference**2))
        relative=float(np.sqrt(np.mean((error-offset)**2)/np.mean(reference**2)))

        injection=self.inputs["gradientAndSources"]-self.inputs["gradientOnly"]
        contamination=model_values["gradientAndSources"]-model_values["gradientOnly"]
        residual=injection-contamination
        source_metrics=[]
        for probe in self.manifest["probes"]:
            x,y,sigma=probe["x"],probe["y"],probe["sigmaPixels"]
            radius=3*sigma
            region=(slice(y-radius,y+radius+1),slice(x-radius,x+radius+1))
            vy,vx=np.mgrid[-radius:radius+1,-radius:radius+1]/sigma
            shape=np.exp(-(vx**2+vy**2)/2)
            basis=np.stack([np.ones_like(vx),vx,vy,shape],axis=-1).reshape(-1,4)
            measured=np.stack([injection[region],residual[region]],axis=-1).reshape(-1,2)
            injected,fitted=np.linalg.lstsq(basis,measured,rcond=None)[0][-1]
            if injected<=0:
                raise ValueError("DIFFERENTIAL_INJECTION_FIT")
            source_metrics.append(dict(sigmaPixels=sigma,injectedAmplitude=float(injected),
                recoveredAmplitude=float(fitted),recoveryRatio=float(fitted/injected)))
        return dict(models=identity,background=dict(offsetError=offset,projectionGain=gain,relativeSpatialRmsError=relative),
                    sources=source_metrics)


def fixture(directory, packages, archive, physical):
    import struct
    import xml.etree.ElementTree as ET

    sys.path.insert(0,str(packages))
    import numpy as np

    dataset=archive/"BKL046-MARS-DECam-ingressi-differenziali-MGC-20261203"
    docs=physical/"BKL046-MARS-DECam-XISF-integrita-v1"
    experiment=Differential(dataset,archive,docs/"verifica_xisf.py")
    ns=experiment.namespace
    source=read_checked(docs/"test_xisf.py",
                         "dc076a580737a275d42126a2eb18e3a906a6039c5360e3dcef3576fd92c193f1").decode()
    source=source[source.index("def raw_file("):source.index("\ndef change(")]
    context=dict(ET=ET,struct=struct,sha256=sha256,NS=ns["NS"],WIDTH=ns["WIDTH"],HEIGHT=ns["HEIGHT"])
    exec(compile(source,"frozen_xisf_encoder","exec"),context)
    def xisf(plane, header=None):
        return context["raw_file"](experiment.header if header is None else header,plane.astype("<f4").tobytes())

    base=np.full(experiment.dimensions,-40.)
    gradient=experiment.inputs["gradientOnly"]-experiment.inputs["original"]
    probe_delta=experiment.inputs["gradientAndSources"]-experiment.inputs["gradientOnly"]
    baseline=xisf(base)
    gradient_model=xisf(base+gradient+80.)
    measured=dict(original=baseline,gradientOnly=gradient_model,gradientAndSources=gradient_model)
    def evaluate(models):
        return experiment.evaluate(models,{arm:digest(raw) for arm,raw in models.items()})
    results=dict(expected=evaluate(measured),
                 leaked=evaluate(dict(measured,gradientAndSources=xisf(base+gradient+80.+.35*probe_delta))),
                 flat=evaluate(dict.fromkeys(ARMS,baseline)))
    np.testing.assert_allclose(results["expected"]["background"]["offsetError"],80.,atol=.00001)
    np.testing.assert_allclose(results["expected"]["background"]["projectionGain"],1.,atol=1e-7)
    np.testing.assert_allclose([p["recoveryRatio"] for p in results["expected"]["sources"]],[1.,1.],atol=1e-12)
    np.testing.assert_allclose([p["recoveryRatio"] for p in results["leaked"]["sources"]],[.65,.65],atol=1e-6)
    np.testing.assert_allclose(results["flat"]["background"]["relativeSpatialRmsError"],1.,atol=1e-12)

    def rejected(name, callback, reason):
        try:
            callback()
        except ValueError as exc:
            if str(exc)==reason:
                return dict(case=name,error=reason)
            raise
        raise AssertionError(f"Accepted invalid fixture: {name}")

    wrong_header=experiment.header.copy()
    wrong_header["CRPIX1"]+=1
    bad_registration=dict(measured,gradientOnly=xisf(base+gradient+80.,wrong_header))
    pins={arm:digest(raw) for arm,raw in measured.items()}
    refusals=[
        rejected("wrongModelPin",lambda:experiment.evaluate(measured,dict(pins,gradientOnly="0"*64)),
                 "DIFFERENTIAL_MODEL_PIN:gradientOnly"),
        rejected("shiftedWcsWithValidPin",lambda:evaluate(bad_registration),"DIFFERENTIAL_MODEL_WCS_DRIFT"),
        rejected("missingArm",lambda:evaluate(dict(original=baseline,gradientOnly=gradient_model)),"DIFFERENTIAL_ARM_SET"),
    ]
    report=dict(schema="BKL046_DECAM_MGC_DIFFERENTIAL_XISF_EVALUATOR_FIXTURE_V1",
                fixedInputsManifestSha256=MANIFEST_SHA256,results=results,refusals=refusals,
                modelProvenance="synthetic uncompressed XISF",nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    fixture(*map(Path,sys.argv[1:]))


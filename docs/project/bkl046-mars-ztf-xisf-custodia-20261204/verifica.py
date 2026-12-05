from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from uuid import uuid4
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT, DEPENDENCIES, CUSTODY, WINDOWS, SCRATCH = map(Path, sys.argv[1:])
sys.path.insert(0,str(DEPENDENCIES))
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
RECEIPT_SHA = "41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"
PARSER_SHA = "fb26ff677fa92babc1e9450b13e54420fd03fab385d53c2a49da52c20cbb5126"
PARSER_ARCHIVE_SHA = "db315f81f38c53932ba6697e64171694cb1964d590ea360b63dfe5d044f03551"
CUSTODY_SHA = "34055c22e78753f2c496ca80ef7aeb5fea26be1ca7b1b4d71c6992f935277d90"
WIN_SHA = "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"
WIDTH, HEIGHT = 3072, 3080


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path,pin):
    data = path.read_bytes()
    if digest(data) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def product_parser():
    raw = checked(ROOT/"BKL046-MARS-DECam-XISF-integrita-v1.zip", PARSER_ARCHIVE_SHA)
    with ZipFile(BytesIO(raw)) as z:
        source = z.read("verifica_xisf.py")
    if digest(source) != PARSER_SHA:
        raise ValueError("Archived XISF reader differs")
    namespace = {"__name__":"pinned_xisf_reader"}
    exec(compile(source, "pinned-xisf-reader", "exec"), namespace)
    namespace.update(WIDTH=WIDTH, HEIGHT=HEIGHT, SAMPLES=WIDTH*HEIGHT)
    return namespace["product"], namespace["NS"]


def verify_orion_product(scope, *, parse, source, baseline, model, treatment, allowed_wcs_arcsec):
    if scope.get("field") != "Orion" or scope.get("operation") != OPERATION or not 0 < allowed_wcs_arcsec < 1:
        raise ValueError("ZTF_XISF_SCOPE")
    with fits.open(BytesIO(source), checksum=True, memmap=False) as stack:
        hdu, = stack
        if hdu.verify_checksum() != 1 or hdu.verify_datasum() != 1:
            raise ValueError("ZTF_XISF_SOURCE_PIN")
        original, header = hdu.data.copy(), hdu.header.copy()
    left_header, left = parse(baseline)
    _, gradient = parse(model)
    right_header, right = parse(treatment)
    if left.dtype.itemsize != 4 or right.dtype.itemsize != 4:
        raise ValueError("ZTF_XISF_PRECISION")
    if (header["DSGDNGA"],header["DSGDNZ"]) != (131072,-1024):
        raise ValueError("ZTF_XISF_DN_MAPPING")
    for item in (left_header,right_header):
        if any(header.get(k) != item.get(k) for k in ("DSGDNGA","DSGDNZ","DSGSCSH","DSGDQSH","FILTER","DATE-OBS")):
            raise ValueError("ZTF_XISF_METADATA")
    if not np.isfinite(gradient).all():
        raise ValueError("ZTF_XISF_MODEL_NONFINITE")
    if not np.array_equal(left.astype(np.float32).view(np.uint32),original.astype(np.float32).view(np.uint32)):
        raise ValueError("ZTF_XISF_BASELINE_PIXELS")
    used = original != 0
    values = original[used].astype(np.float64)
    if not np.all((values > 0) & (values < 1)):
        raise ValueError("ZTF_XISF_BASELINE_RANGE")
    signed = gradient[used].astype(np.float64)
    mid = signed.size//2
    median = float(np.partition(signed,mid)[mid])
    corrected = (values-signed+median).astype(np.float32)
    if not np.all((corrected > 0) & (corrected < 1)):
        raise ValueError("ZTF_XISF_APPLICATION_RANGE")
    expected = np.zeros(original.shape,dtype=np.float32)
    expected[used] = corrected
    if not np.array_equal(expected.view(np.uint32),right.astype(np.float32).view(np.uint32)):
        raise ValueError("ZTF_XISF_TREATMENT_PIXELS")
    x,y = np.meshgrid(np.linspace(0,WIDTH-1,33),np.linspace(0,HEIGHT-1,33))
    ref = WCS(header,naxis=2).celestial.pixel_to_world(x,y)
    metrics = {}
    for tag, item in (("baseline",left_header),("treatment",right_header)):
        trial = WCS(item,naxis=2).celestial
        if not trial.has_celestial:
            raise ValueError("ZTF_XISF_WCS_MISSING")
        distance = ref.separation(trial.pixel_to_world(x,y)).arcsec
        if not np.isfinite(distance).all() or float(distance.max()) > allowed_wcs_arcsec:
            raise ValueError("ZTF_XISF_WCS_DRIFT")
        metrics[tag] = float(distance.max())
    return dict(pixels=int(original.size), covered=int(used.sum()), medianEncoded=median,
                fitsSha256=digest(source), treatmentSha256=digest(treatment), gridSamples=1089, wcsMaxArcsec=metrics)


def fixture_data(header,pixels,ns):
    root=ET.Element(ns+"xisf",version="1.0")
    im=ET.SubElement(root,ns+"Image",geometry=f"{WIDTH}:{HEIGHT}:1",sampleFormat="Float32",
                     colorSpace="Gray",byteOrder="little")
    for card in header.cards:
        if card.keyword and card.keyword not in ("COMMENT","HISTORY","CONTINUE","CHECKSUM","DATASUM"):
            ET.SubElement(im,ns+"FITSKeyword",name=card.keyword,value=card.image[10:].split(" / ",1)[0].strip())
    im.set("checksum","sha-256:"+digest(pixels))
    im.set("location",f"attachment:0000000000:{len(pixels)}")
    length = len(ET.tostring(root,encoding="utf-8"))
    im.set("location",f"attachment:{16+length:010d}:{len(pixels)}")
    xml = ET.tostring(root,encoding="utf-8")
    if len(xml) != length:
        raise RuntimeError("Unexpected XML gap")
    return b"XISF0100"+struct.pack("<II",length,0)+xml+pixels


def main():
    before = json.loads(checked(ROOT/"BKL046-MARS-ZTF-ingressi-codificati-20261204/riscontro.json", RECEIPT_SHA))
    encoded = before["fields"]["Orion"]["output"]
    source = checked(ROOT/"BKL046-MARS-ZTF-ingressi-codificati-20261204"/encoded["name"],encoded["sha256"])
    if len(source) != encoded["byteLength"]:
        raise ValueError("Orion input length differs")
    parse, ns = product_parser()
    with fits.open(BytesIO(source),memmap=False) as stack:
        header, base = stack[0].header.copy(), stack[0].data.astype(np.float32)
    model = np.broadcast_to((np.arange(WIDTH,dtype=np.float32)%113-56)/131072,base.shape)
    keep = base != 0
    med = np.sort(model[keep])[int(keep.sum())//2]
    output = np.zeros(base.shape,dtype=np.float32)
    output[keep] = (base[keep].astype(np.float64)-model[keep].astype(np.float64)+float(med)).astype(np.float32)
    case = {name:fixture_data(header,img.astype("<f4",copy=False).tobytes(),ns)
            for name,img in (("calibratedImage",base),("model",model),("treatedImage",output))}
    cust = {"__name__":"ztf_win32_artifacts"}
    legacy_quote = b'BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001'
    original = checked(CUSTODY,CUSTODY_SHA)
    if original.count(legacy_quote) != 1:
        raise ValueError("Archived custodian scope differs")
    exec(compile(original.replace(legacy_quote,OPERATION.encode("ascii")),"ztf-custody-adaptation","exec"),cust)
    cust["ARTIFACTS"] = {**cust["ARTIFACTS"],"treatedImage":("treated.xisf",80*1024**2)}
    win = {"__name__":"pinned_windows_custody"}
    exec(compile(checked(WINDOWS,WIN_SHA),"pinned-windows-custody","exec"),win)
    safe, api = win["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
    controls = []

    def denied(name, action, error):
        try:
            action()
        except ValueError as exc:
            if str(exc) != error:
                raise
            controls.append(name)
        else:
            raise RuntimeError("Negative did not reject: "+name)

    with tempfile.TemporaryDirectory(prefix="ZTF-XISF-",dir=SCRATCH) as private:
        path = Path(private)/str(uuid4())
        path.mkdir()
        scope = {"operation":OPERATION,"reservation":path.name,"session":1,"request":"controlled-fixture"}
        slot = {**scope,"field":"Orion","invocation":"orion-fixture"}
        pins = {}
        for name,data in case.items():
            leaf = path/("stage-1-"+cust["ARTIFACTS"][name][0])
            leaf.write_bytes(data)
            pins[name]=(leaf,len(data),digest(data))
        treatment_path, size, pin = pins["treatedImage"]
        with treatment_path.open("r+b"):
            pass
        witness = subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read(1)"],
                                   stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        confirmed = lambda active: active == scope and witness.poll() == 0
        owner = cust["HeldArtifacts"](path,scope=scope,invocations={"Orion":"orion-fixture","M20":"m20-fixture"},
            safe_path=safe,api=api,assert_live=lambda _:witness.poll() is None,
            attested_identity=lambda slot,name,size,pin:cust["identity"](pins[name][0]))
        try:
            held = {name:owner.read(slot,name,size,pin) for name,(_,size,pin) in pins.items()}
            binder=dict(parse=parse,source=source,baseline=held["calibratedImage"],model=held["model"],allowed_wcs_arcsec=1e-6)
            result=verify_orion_product(slot,treatment=held["treatedImage"],**binder)
            treatment_path, size, pin = pins["treatedImage"]
            try:
                with treatment_path.open("r+b"):
                    pass
            except OSError as exc:
                if exc.winerror not in (5,32) and exc.errno != 13:
                    raise
                controls.append("competingWriteDenied")
            else:
                raise RuntimeError("Write unexpectedly agreed")
            denied("repeatRead",lambda:owner.read(slot,"treatedImage",size,pin),"DECAM_ARTIFACT_REPLAY")
            denied("liveWitnessRelease",lambda:owner.release_original(confirmed),"DECAM_ARTIFACT_EXIT_UNPROVEN")
            altered=output.copy()
            y,x=np.argwhere(keep)[0]
            altered[y,x]=np.nextafter(altered[y,x],np.float32(1))
            mismatch=fixture_data(header,altered.astype("<f4",copy=False).tobytes(),ns)
            denied("changedTreatedSample",lambda:verify_orion_product(slot,treatment=mismatch,**binder),"ZTF_XISF_TREATMENT_PIXELS")
            changed_header=header.copy()
            changed_header["CRPIX1"] += 1
            changed_wcs=fixture_data(changed_header,output.astype("<f4",copy=False).tobytes(),ns)
            denied("wcsChanged",lambda:verify_orion_product(slot,treatment=changed_wcs,**binder),"ZTF_XISF_WCS_DRIFT")
            wrong_scope={**slot,"field":"M20"}
            denied("wrongField",lambda:verify_orion_product(wrong_scope,treatment=held["treatedImage"],**binder),"ZTF_XISF_SCOPE")
        finally:
            witness.stdin.close()
            witness.wait(timeout=10)
            owner.release_original(confirmed)
        with treatment_path.open("r+b"):
            pass
    return dict(schema="BKL046_MARS_ZTF_XISF_CUSTODY_FIXTURE_V1",Orion=result,negativeControls=controls,
                witnessExitObserved=True,windowsCustodyReal=True,writeAccessBeforeAfter=True,syntheticXISF=True,syntheticGradient=True,
                retainedInputs=[RECEIPT_SHA,PARSER_ARCHIVE_SHA,PARSER_SHA,CUSTODY_SHA,WIN_SHA],
                nativeExecutions=0,admissionRequested=False,scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(),indent=2,sort_keys=True,allow_nan=False))
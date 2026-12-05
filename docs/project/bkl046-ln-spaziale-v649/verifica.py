"""Verify archived spatial XNML coefficient maps and native integration pixels."""
from base64 import b64decode
from hashlib import sha256
import json
from math import fsum, isfinite
from pathlib import Path
import struct
import sys
from types import ModuleType
from xml.etree import ElementTree as ET
from zipfile import ZipFile

PREVIOUS = "5de0846facc4ab313bec9bfe5dbbb3496bf23b4931e4ed8446869349d4f76d78"
PACKS = (
    ("multiscale","spatial","spaziale","8116add1b975d52a217c50adf1a09fdff5c74120f73f15850bdafbc8f87d1116"),
    ("psf","spatial-psf","spaziale-PSF","d2cd9250ca7e35e92930bca08fe8ef87321c328e127186721e1c4893ecbee220"),
)
SCENES = ("identity","additive_gradient","multiplicative","combined_spatial")
CONFIGS = ("local_scale_off","local_scale_on")
GRIDS = ("Scale","ZeroOffset")


def digest(raw):
    return sha256(raw).hexdigest()


def reuse(path):
    raw=Path(path).read_bytes()
    assert digest(raw)==PREVIOUS
    module=ModuleType("ln_affine")
    exec(compile(raw,"ln_affine","exec"),module.__dict__)
    return module


def decode_xnml(raw, scene, kernel):
    root=ET.fromstring(raw)
    assert root.tag.endswith("}xnml") and root.attrib["version"]=="1.0"
    assert root.find("{*}ReferenceImage").text.endswith("/identity.xisf")
    assert root.find("{*}TargetImage").text.endswith("/"+scene+".xisf")
    assert root.find("{*}ReferenceGeometry").attrib=={"width":"256","height":"256","numberOfChannels":"1"}
    model=root.find("{*}LocalNormalization")
    assert model.attrib=={"scale":"64","version":"1"}
    results={}
    for tag in GRIDS:
        matrix=model.find("{*}"+tag)
        assert matrix.attrib=={"width":"32","height":"32","numberOfChannels":"1","sampleFormat":"Float32"}
        channel,=matrix.findall("{*}ChannelData")
        assert channel.attrib["compression"]=="LZ4+sh"
        sub,=channel.findall("{*}Subblock")
        assert sub.attrib["uncompressedSize"]=="4096"
        raw=kernel.lz4_block(b64decode(sub.text,validate=True),4096)
        unshuffled=bytes(raw[j*1024+i] for i in range(1024) for j in range(4))
        values=struct.unpack("<1024f",unshuffled)
        assert all(map(isfinite,values))
        results[tag]=values,{"gridCells":len(values),"unique":len(set(values)),
            "min":min(values),"max":max(values),"mean":fsum(values)/len(values),
            "sampleSha256":digest(unshuffled)}
    return results


def replay(root, pack, kernel):
    method,folder,name,pin=pack
    data=kernel.read_archive(root,f"local-normalization-{folder}-analysis-v1",name,pin,58)
    path=root/f"local-normalization-{folder}-analysis-v1"/f"Prove-LocalNormalization-{name}-v1.zip"
    with ZipFile(path) as archive:
        manifest=json.loads(archive.read(f"Archivio-LocalNormalization-{name}-v1.json"))
    sources={m["source"].replace("\\","/"):m["archivePath"] for m in manifest["artifacts"]}
    assert len(sources)==58
    received=json.loads(data["evidence/034-receipt.json"])
    assert received["status"]=="COMPLETED_NATIVE_LOCAL_NORMALIZATION_SPATIAL_CONSUMER"
    assert received["build"]==1706 and received["newIndependentNoiseFields"]==0 and len(received["cases"])==4
    protocol=json.loads(kernel.leaf(data,f"Protocollo-LocalNormalization-{name}-v1.json"))
    tolerance=protocol["consumerCompatibilityAbsoluteTolerance"]
    assert tolerance==1e-6
    raw_input={}
    for scene in SCENES:
        baseline,_=kernel.pixels(kernel.leaf(data,scene+"-baseline.xisf"))
        bits,raw_input[scene]=kernel.pixels(kernel.leaf(data,scene+".xisf"))
        assert bits==baseline
    models,normalized,grid_data={},{},{}
    for config in CONFIGS:
        samples=received["normalizationPathsByConfiguration"][config]
        for scene in SCENES:
            record=samples[scene]
            assert record["valid"] is True
            raw_model,raw_result=(data[sources[record[k]]] for k in ("data","normalized"))
            assert all("/"+config+"/normalization/" in record[k] for k in ("data","normalized"))
            decoded=decode_xnml(raw_model,scene,kernel)
            key=(config,scene)
            models[key]={grid:decoded[grid][1] for grid in GRIDS}
            grid_data[key]={grid:decoded[grid][0] for grid in GRIDS}
            _,normalized[key]=kernel.pixels(raw_result)
    integrated={}
    case_facts={}
    for case in received["cases"]:
        ident=case["caseID"]
        assert ident not in integrated and case["configuration"] in CONFIGS
        assert case["status"]=="OBSERVED" and case["geometry"]==kernel.GEOMETRY and case["saved"]
        assert case["executeReturned"] is True and case["reopenDifference"]==0
        assert case["numberOfImages"]==len(case["imageData"])==4
        assert all(row[0]==1 for row in case["imageData"])
        actual,integrated[ident]=kernel.pixels(kernel.leaf(data,ident+"-integration.xisf"))
        assert actual==kernel.PIXELS.pack(*case["outputPixels"])
        expected=kernel.mean([normalized[case["configuration"],scene] for scene in SCENES])
        error=kernel.difference(integrated[ident],expected)
        assert error["maxAbs"]<tolerance
        case_facts[ident]={"toSavedInputMean":error,"toReference":kernel.difference(integrated[ident],raw_input["identity"])}
    comparison={}
    for config in CONFIGS:
        raw=integrated[f"{config}_raw_with_xnml"]
        pre=integrated[f"{config}_normalized_no_norm"]
        diff=kernel.difference(raw,pre)
        assert diff["maxAbs"]<tolerance
        comparison[config]=diff
    toggle=kernel.difference(*(integrated[f"{config}_raw_with_xnml"] for config in CONFIGS))
    pairs={}
    for scene in SCENES:
        before,after=(grid_data[config,scene] for config in CONFIGS)
        pairs[scene]={grid:kernel.difference(before[grid],after[grid]) for grid in GRIDS}
    return raw_input,{
        "method":method,"archiveSha256":pin,"membersVerified":len(data),"build":1706,"xisfRead":20,
        "integrationOutputsBitExact":4,"modelsDecoded":len(models),"coefficientFloatsDecoded":len(models)*2*1024,
        "models":[{"configuration":config,"scene":scene,**item} for (config,scene),item in models.items()],
        "changedCoefficientGrids":sum(pairs[scene][grid]["maxAbs"]>0 for scene in SCENES for grid in GRIDS),
        "gridDifferencesWithLocalScaleToggle":pairs,"rawXNMLToPreNormalized":comparison,
        "referenceComparison":case_facts,"integratedLocalScaleToggleDifference":toggle,
    }


if __name__=="__main__":
    root,kernel_path,out=map(Path,sys.argv[1:])
    kernel=reuse(kernel_path)
    (input_ms,multiscale),(input_psf,psf)=[replay(root,pack,kernel) for pack in PACKS]
    assert all(kernel.PIXELS.pack(*input_ms[scene])==kernel.PIXELS.pack(*input_psf[scene]) for scene in SCENES)
    assert multiscale["integratedLocalScaleToggleDifference"]["maxAbs"]==0
    assert psf["integratedLocalScaleToggleDifference"]["maxAbs"]>0
    report={"schema":"BKL046-LN-spatial-coefficients-v649","inputScenePixelsBitExactAcrossMethods":True,
        "series":[multiscale,psf],"scientificClosure":False,"pixInsightStarted":False}
    with out.open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")

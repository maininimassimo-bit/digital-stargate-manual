"""Bind and recheck the offline Drizzle precision inputs at fixed Windows paths."""
from copy import deepcopy
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

NS="http://www.pixinsight.com/xdrz"
ID=re.compile(r"^(identity|centered)-[ab]-float(32|64)$")


def require(condition,message):
    if not condition:
        raise ValueError(message)


def hash_data(data):
    return sha256(data).hexdigest()


def json_data(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()


def inspect(path):
    for entry in (*path.parents,path):
        st=entry.lstat()
        require(not entry.is_symlink() and not getattr(st,"st_file_attributes",0)&0x400,
                "reparse component: "+str(entry))
    return path


def read(path,expected):
    data=inspect(path).read_bytes()
    require(hash_data(data)==expected,"pinned input: "+path.name)
    return data


def bind(path,data,mode):
    if mode=="create" and not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    require(inspect(path).read_bytes()==data,"bound readback: "+path.name)
    return hash_data(data)


def fixture_paths(output,name):
    require(Path(name).name==name and ":" not in name and "/" not in name and "\\" not in name,
            "leaf name")
    p=output/name
    require(p.parent==output and p.is_absolute(),"fixed output root")
    return p


def rebase(data,source_bound,source_relative):
    root=ET.fromstring(data)
    require(root.tag==f"{{{NS}}}xdrz" and root.attrib=={"version":"1.0"},"XDRZ envelope")
    entries=root.findall(f"{{{NS}}}SourceImage")
    require(len(entries)==1 and entries[0].text==source_relative and not entries[0].attrib,
            "exact input leaf in source template")
    ET.register_namespace("",NS)
    before=[ET.tostring(x) for x in root if x is not entries[0]]
    entries[0].text=source_bound.as_posix()
    bound=ET.tostring(root,encoding="utf-8",xml_declaration=True)
    generated=ET.fromstring(bound)
    require(ET.tostring(generated[0])==ET.tostring(entries[0]) and
            [ET.tostring(x) for x in generated[1:]]==before,"only the SourceImage changes")
    return bound


def bind_kit(base, dest, mode, protocol):
    fixture=json.loads(read(base/"fixture.json",protocol["fixtureManifestSha256"]))
    require(fixture["pathsStillRelative"] is True and fixture["manifestCanLaunch"] is False,
            "offline template")
    slots={(a["mode"],a["label"],a["fileBits"]) for a in fixture["arms"]}
    require(len(fixture["arms"])==8 and
            slots=={(m,a,b) for m in ("identity","centered") for a in ("a","b") for b in (32,64)},
            "checked arm scope")
    rows=[]
    sources={}
    for arm in sorted(fixture["arms"],key=lambda r:r["id"]):
        arm_id=arm["id"]
        require(ID.fullmatch(arm_id) and arm_id==f'{arm["mode"]}-{arm["label"]}-float{arm["fileBits"]}',
                "checked arm id")
        src_name=arm["sourceFile"]
        template=arm["sidecarTemplate"]
        require(src_name==f'control-{arm["label"]}-float{arm["fileBits"]}.xisf' and
                template==arm_id+".xdrz","role names")
        source=fixture_paths(dest,src_name)
        if src_name not in sources:
            data=read(base/src_name,arm["sourceSha256"])
            sources[src_name]=bind(source,data,mode)
        require(sources[src_name]==arm["sourceSha256"],"shared source identity")
        sidecar=fixture_paths(dest,template)
        code=rebase(read(base/template,arm["sidecarTemplateSha256"]),source,src_name)
        sidecar_hash=bind(sidecar,code,mode)
        packet=deepcopy(arm["requestedParameters"])
        require(packet["inputData"]==[[True,template,""]],"only approved input template")
        packet["inputData"]=[[True,sidecar.as_posix(),""]]
        packet_path=fixture_paths(dest,arm_id+".json")
        packet_hash=bind(packet_path,json_data(packet),mode)
        require(json.loads(read(packet_path,packet_hash))["inputData"]==[[True,sidecar.as_posix(),""]],
                "packet readback")
        require(ET.fromstring(read(sidecar,sidecar_hash)).find(f"{{{NS}}}SourceImage").text==source.as_posix(),
                "sidecar readback")
        rows.append(dict(armId=arm_id,typedInputPath=source.as_posix(),typedInputSha256=sources[src_name],
                archivedSidecarTemplateSha256=arm["sidecarTemplateSha256"],
                boundSidecarPath=sidecar.as_posix(),boundSidecarSha256=sidecar_hash,
                boundPacketPath=packet_path.as_posix(),boundPacketSha256=packet_hash))
    require(len(rows)==8 and len(sources)==4,"bound count")
    return rows


def negative_checks():
    t=(f'<xdrz xmlns="{NS}" version="1.0"><SourceImage>fixture.xisf</SourceImage>'
       '<ReferenceGeometry width="64" height="64" numberOfChannels="1"/></xdrz>').encode()
    bound=Path("O:/fixture.xisf")
    tests={
        "different-source": t.replace(b"fixture.xisf",b"other.xisf"),
        "duplicate-source": t.replace(b"</SourceImage>",b"</SourceImage><SourceImage>fixture.xisf</SourceImage>"),
        "source-attribute": t.replace(b"<SourceImage>",b'<SourceImage path="unbound">'),
    }
    passed=[]
    for name,payload in tests.items():
        try:
            rebase(payload,bound,"fixture.xisf")
        except ValueError:
            passed.append(name)
        else:
            raise RuntimeError("unsafe accepted template: "+name)
    for leaf in ("foo/bar","../fixture","D:fixture","..\\fixture"):
        try:
            fixture_paths(Path("O:/test"),leaf)
        except ValueError:
            continue
        raise RuntimeError("unsafe accepted output name")
    return sorted(passed)


def main():
    mode,baseline,installation,destination=sys.argv[1:]
    require(mode in ("create","verify") and os.name=="nt","Windows offline materialization mode")
    protocol_raw=Path(__file__).with_name("protocollo.json").read_bytes()
    protocol=json.loads(protocol_raw)
    base,install,dest=map(Path,(baseline,installation,destination))
    require(dest.as_posix()==protocol["boundRoot"] and dest.is_absolute(),"fixed target")
    inspect(base)
    if mode=="create":
        inspect(dest.parent)
        dest.mkdir(exist_ok=True)
    inspect(dest)
    for name,pin in protocol["installedPins"].items():
        with inspect(install/name).open("rb") as stream:
            require(file_digest(stream,"sha256").hexdigest()==pin,"runtime pin changed: "+name)
    rows=bind_kit(base,dest,mode,protocol)
    checks=negative_checks()
    manifest=dict(schema="BKL046_CENTERED_DRIZZLE_ABSOLUTE_INPUT_BINDING_V1",
                  arms=rows,fixtureManifestSha256=protocol["fixtureManifestSha256"],
                  runtimePins=protocol["installedPins"],nativeLaunchAuthorized=False,
                  operationEnrolled=False,coordinatorTouched=False)
    seal=bind(dest/"binding.json",json_data(manifest),mode)
    result=dict(schema="BKL046_CENTERED_DRIZZLE_ABSOLUTE_INPUT_READBACK_V1",
                protocolSha256=hash_data(protocol_raw),bindingSha256=seal,
                boundInputs=4,boundSidecars=8,boundPackets=8,runtimeFiles=3,negativeTemplateChecks=checks,
                pathTraversalCasesRejected=4,relativePathsRemaining=False,captureAdapterQualified=False,
                exactAdmissionApproved=False,admissionRequested=False,nativeExecutions=0,scientificClosures=0)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()

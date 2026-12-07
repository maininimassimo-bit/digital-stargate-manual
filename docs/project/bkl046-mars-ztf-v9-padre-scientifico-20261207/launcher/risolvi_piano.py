"""Produce a candidate child plan from independently authenticated launch inputs and live R4."""
from hashlib import sha256
import json
from pathlib import PureWindowsPath
import re

SCIENCE = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
DESCRIPTOR = "3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"
STATIC = "974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"
GEOMETRY = "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"
FILTER_FRAGMENT = "88bc5c5e97a7dcf91de3dc56fa9c75c75ea7f58a6e7cf5ff195bbd129a857007"
MATERIAL = "808d450d0f7401bf476ebe2ea21925afad32ae66ec0189e2f19229191fb28c2e"
IDENTITY = {"operation","reservation","session","originalParentPid","activeSha256","originalSha256"}
BINDING = {"operation","subjectSha256","entrySha256","request","reservation","session","descriptorSha256",
           "nonce","activeSha256","originalSha256","originalParentPid","workRoot","xspdEndpoint","endpoint","profileSlot","orientation","invocations"}
UUID = r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
PIPE = r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[a-f0-9]{32}"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def binding_bytes(record):
    return json.dumps(record,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


def read_pinned(value,pin,label):
    need(type(value) is bytes and digest(value)==pin,label)
    return json.loads(value)


def validate_wcs(orientation):
    need(type(orientation) is dict and set(orientation)=={"transform","pixelCenterOffset","maxArcsec"},
         "ZTF_PLAN_ORIENTATION")
    need(orientation["transform"] in {"direct","flipX","flipY","flipXY"} and
         orientation["pixelCenterOffset"] in (0,0.5) and
         type(orientation["pixelCenterOffset"]) in (int,float) and
         type(orientation["maxArcsec"]) in (int,float) and
         0<orientation["maxArcsec"]<float("inf"),"ZTF_PLAN_ORIENTATION")


def resolve(static_raw, geometry_raw, material_raw, *, admitted, run_binding, verify_signed_launch, verify_paths):
    static=read_pinned(static_raw,STATIC,"ZTF_PLAN_STATIC_PIN")
    geometry=read_pinned(geometry_raw,GEOMETRY,"ZTF_PLAN_GEOMETRY_PIN")
    material=read_pinned(material_raw,MATERIAL,"ZTF_PLAN_MATERIAL_PIN")
    need(type(run_binding) is dict and set(run_binding)==BINDING and run_binding["operation"]==SCIENCE and
         run_binding["subjectSha256"]==static["subjectSha256"] and run_binding["entrySha256"]==static["entrySha256"],
         "ZTF_PLAN_BINDING")
    signed_bytes=binding_bytes(run_binding)
    need(verify_signed_launch(run_binding) is True,"ZTF_PLAN_AUTHORITY")
    need(binding_bytes(run_binding)==signed_bytes,"ZTF_PLAN_BINDING_DRIFT")
    need(run_binding["descriptorSha256"]==DESCRIPTOR,"ZTF_PLAN_DESCRIPTOR")
    need(type(admitted) is dict and set(admitted)==IDENTITY and admitted["operation"]==SCIENCE and
         run_binding["reservation"]==admitted["reservation"] and
         re.fullmatch(UUID,admitted["reservation"]) and type(admitted["originalParentPid"]) is int and
         admitted["originalParentPid"]>0 and type(admitted["session"]) is type(run_binding["session"]) is int and
         admitted["session"]==run_binding["session"] and admitted["session"]>0 and
         all(re.fullmatch(r"[a-f0-9]{64}",admitted[key]) for key in ("activeSha256","originalSha256")) and
         all(type(run_binding[key]) is type(admitted[key]) and run_binding[key]==admitted[key]
             for key in ("activeSha256","originalSha256","originalParentPid")),
         "ZTF_PLAN_R4")
    need(re.fullmatch(r"[!-~]{1,128}",run_binding["request"]) and
         re.fullmatch(r"[a-f0-9]{32}",run_binding["nonce"]) and
         type(run_binding["profileSlot"]) is int and run_binding["profileSlot"]>1,"ZTF_PLAN_ATTEMPT")
    endpoints=run_binding["endpoint"],run_binding["xspdEndpoint"]
    need(endpoints[0]!=endpoints[1] and all(re.fullmatch(PIPE,value) for value in endpoints),"ZTF_PLAN_ENDPOINTS")
    root=PureWindowsPath(run_binding["workRoot"])
    need(root.is_absolute() and root.drive=="O:" and root.name==admitted["reservation"] and
         root.as_posix()==run_binding["workRoot"] and
         not any(part in {".",".."} for part in root.parts),"ZTF_PLAN_ROOT")
    fields={}
    output_paths=[]
    need(set(run_binding["orientation"])==set(run_binding["invocations"])==set(static["fields"])=={"Orion","M20"}
         and len(set(run_binding["invocations"].values()))==2,"ZTF_PLAN_FIELDS")
    for number,field in enumerate(("Orion","M20"),1):
        inv=run_binding["invocations"][field]
        need(re.fullmatch(r"[!-~]{1,128}",inv),"ZTF_PLAN_FIELD")
        orient=run_binding["orientation"][field]
        validate_wcs(orient)
        destination=(root/f"stage-{number}-calibrated.xisf").as_posix()
        output_paths.append(destination)
        fields[field]=dict(invocation=inv,spfc={**static["fields"][field],"field":field,
                           "orientationPolicy":dict(orient),"outputXisf":destination})
    fragment=(root/"ztf-fragment.xspd").as_posix()
    inputs=[dict(path=fields[field]["spfc"]["inputFits"],sha256=fields[field]["spfc"]["inputFitsSha256"])
            for field in ("Orion","M20")]
    inputs.append(dict(path=fragment,sha256=FILTER_FRAGMENT))
    outputs=[(root/leaf).as_posix() for leaf in (
        "filters-before.xspd","filters-after.xspd","stage-1-before-spfc.xspd","stage-1-after-spfc.xspd",
        "stage-2-before-spfc.xspd","stage-2-after-spfc.xspd", "stage-1-model.xisf","stage-2-model.xisf")]
    gaia_root="U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0/"
    gaia=[gaia_root+row["name"] for row in material["gaia"]]
    inputs.extend(dict(path=gaia_root+record["name"],sha256=record["sha256"]) for record in material["gaia"])
    mars=material["mars"]
    inputs.append(dict(path="U:/coordinatore-r4-bkl046/MARS-DR2-download/"+mars["name"],sha256=mars["sha256"]))
    need(verify_paths(root.as_posix(),tuple(inputs),tuple(output_paths+outputs)) is True,"ZTF_PLAN_PATH_CUSTODY")
    scope=dict(operation=SCIENCE,subjectSha256=static["subjectSha256"],request=run_binding["request"],
               reservation=admitted["reservation"],session=admitted["session"])
    need(binding_bytes(run_binding)==signed_bytes,"ZTF_PLAN_BINDING_DRIFT")
    return dict(scope=scope,signedBindingSha256=digest(signed_bytes),launchDescriptorSha256=run_binding["descriptorSha256"],nonce=run_binding["nonce"],
                endpoint=endpoints[0],xspdEndpoint=endpoints[1],fields=fields,gaiaCones=geometry,gaiaDatabasePaths=gaia,
                xspd=dict(slot=run_binding["profileSlot"],reservation=scope["reservation"],directory=root.as_posix()+"/",
                          fragment=fragment,fragmentSha256=FILTER_FRAGMENT))



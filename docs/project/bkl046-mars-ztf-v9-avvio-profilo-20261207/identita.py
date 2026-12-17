"""Hold and check a lossless, distinct SPFC export from the admitted PixInsight process."""
from hashlib import sha256
from pathlib import Path
import math
import os
import re
import secrets

from canale_scientifico import serve_bound_stage

HEX=re.compile(r"[a-f0-9]{64}")
PIXELS=3072*3080


def need(ok,error):
    if not ok:
        raise ValueError(error)


def compare_export(source, export, *, parse, np, WCS, max_arcsec, properties):
    left_header,left=parse(source)
    right_header,right=parse(export)
    need(left.shape==right.shape==(3080,3072) and all(
        image.dtype.kind=="f" and image.dtype.itemsize==4 and np.isfinite(image).all()
        for image in (left,right)),"ZTF_IDENTITY_FORMAT")
    left_bits=left.astype(np.float32,copy=False).view(np.uint32)
    right_bits=right.astype(np.float32,copy=False).view(np.uint32)
    need(np.array_equal(left_bits,right_bits),"ZTF_IDENTITY_PIXELS")
    keep=("DSGDNGA","DSGDNZ","DSGSCSH","DSGDQSH","FILTER","OBSMJD")
    need(all(key in left_header and left_header[key]==right_header.get(key) for key in keep),
         "ZTF_IDENTITY_FITS_KEYWORDS")

    root,image,end=properties["read_header"](source)
    occupied=[properties["attachment"](image.get("location",""),end,len(source))]
    expected={}
    for node in image.findall(properties["NS"]+"Property"):
        name=node.get("id","")
        if not name.startswith(properties["PREFIX"]):
            continue
        short=name.removeprefix(properties["PREFIX"])
        need(short in properties["TYPES"] and name not in expected,"ZTF_IDENTITY_SPFC_PROPERTIES")
        kind,code=properties["TYPES"][short]
        need(node.get("type")==kind,"ZTF_IDENTITY_SPFC_PROPERTIES")
        expected[name]=(properties["parse_vector"](node,source,end,occupied,code)
                        if kind.endswith("Vector") else properties["scalar"](node,code))
    need(properties["compare_properties"](source,expected)==7 and
         properties["compare_properties"](export,expected)==7,"ZTF_IDENTITY_SPFC_PROPERTIES")
    x,y=np.meshgrid(np.linspace(0,3071,33),np.linspace(0,3079,33))
    ref,stored=(WCS(item,naxis=2).celestial for item in (left_header,right_header))
    need(ref.has_celestial and stored.has_celestial and math.isfinite(max_arcsec) and 0<max_arcsec<1,
         "ZTF_IDENTITY_WCS")
    separation=ref.pixel_to_world(x,y).separation(stored.pixel_to_world(x,y)).arcsec
    maximum=float(np.max(separation))
    need(np.isfinite(separation).all() and maximum<=max_arcsec,"ZTF_IDENTITY_WCS")
    return dict(pixelCount=PIXELS,verifiedProperties=7,wcsSamples=1089,maxArcsec=maximum)


class IdentityExport:
    def __init__(self, *, slot, root, owner, safe_path, identify, register, verify_pair):
        self._slot=dict(slot)
        root=Path(root)
        field=slot["field"]
        need(field in {"Orion","M20"} and root.is_absolute() and root.drive=="O:" and
             root.name==slot["reservation"] and safe_path(root)==root,"ZTF_IDENTITY_SCOPE")
        self.output=root/f"stage-{1 if field=='Orion' else 2}-identity.xisf"
        self._owner=owner
        self._safe=safe_path
        self._identity=identify
        self._register=register
        self._verify=verify_pair
        self._state="NEW"
        self._source=None

    def dispatch(self,action,detail):
        if action=="reserve":
            need(self._state=="NEW" and set(detail)=={"path","baseline"} and
                 detail["path"]==self.output.as_posix() and not os.path.lexists(self.output),
                 "ZTF_IDENTITY_RESERVE")
            source=self._owner.stage_pin(self._slot,"calibratedImage")
            need(source==detail["baseline"],"ZTF_IDENTITY_BASELINE")
            self._source=dict(source)
            self._state="RESERVED"
            return True

        need(action=="readback" and self._state=="RESERVED" and set(detail)=={"file"},
             "ZTF_IDENTITY_ORDER")
        claim=detail["file"]
        need(type(claim) is dict and set(claim)=={"sha256","byteLength"} and
             type(claim["byteLength"]) is int and 0<claim["byteLength"]<=80*1024**2 and
             isinstance(claim["sha256"],str) and HEX.fullmatch(claim["sha256"]) and
             self._safe(self.output)==self.output,"ZTF_IDENTITY_EXPORT_PIN")
        self._state="CHECKING"
        observed=self._identity(self.output)
        self._register(self._slot.copy(),"identityExport",observed)
        data=self._owner.read(self._slot,"identityExport",claim["byteLength"],claim["sha256"])
        new=self._owner.stage_pin(self._slot,"identityExport")
        need(new["objectId"]!=self._source["objectId"],"ZTF_IDENTITY_ALIAS")
        baseline=self._owner.reread_pinned(self._slot,"calibratedImage",self._source)
        proof=self._verify(baseline,data)
        need(proof["pixelCount"]==PIXELS and proof["verifiedProperties"]==7 and proof["wcsSamples"]==1089 and
             self._owner.stage_pin(self._slot,"calibratedImage")==self._source and
             self._owner.stage_pin(self._slot,"identityExport")==new,"ZTF_IDENTITY_PROOF")
        self._state="VERIFIED"
        return dict(field=self._slot["field"],stage="POST_SPFC_BEFORE_MGC",source=self._source,
                    artifact=new,matchesEncoding=True,**proof)

    @property
    def verified(self):
        return self._state=="VERIFIED"


class IdentitySupervisor:
    def __init__(self, *, slot, nonce, endpoints, exporter, seconds):
        need(re.fullmatch(r"[a-f0-9]{32}",nonce) and 0<seconds<=3600,"ZTF_IDENTITY_CHANNEL")
        material=f"BKL046-ZTF-IDENTITY:{slot['field']}:{nonce}".encode("ascii")
        self.endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+sha256(material).hexdigest()[:32]
        need(self.endpoint not in endpoints,"ZTF_IDENTITY_PIPE_ALIAS")
        self._scope=dict(slot)
        self._exporter=exporter
        self._seconds=seconds
        self._token=secrets.token_hex(32)
        self._started=False

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=sha256(self._token.encode("ascii")).hexdigest())

    def serve(self,pipe,*,assert_peer_and_admission):
        need(not self._started,"ZTF_IDENTITY_REPLAY")
        self._started=True
        return serve_bound_stage(pipe,protocol="IDENTITY",scope=self._scope,token=self._token,
            live_seconds=self._seconds,assert_peer_and_admission=assert_peer_and_admission,
            dispatch=self._exporter.dispatch,completed=lambda:self._exporter.verified)
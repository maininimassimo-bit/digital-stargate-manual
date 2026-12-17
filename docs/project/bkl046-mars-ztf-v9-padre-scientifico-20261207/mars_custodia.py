"""Bind MARS model evidence to the verified SPFC baseline and admitted atlas."""
from hashlib import sha256
from pathlib import Path
import math
import os
import re

ATLAS_SHA256="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
ATLAS_LEAF="MARS-DR2-1.0.3-s08.xmars"
STEP=dict(command="model",grayMARSFilter="R",gradientScalePixels=1024,autoScaleFactors=False,
          enforceFieldLimits=True,allowMARSMosaics=False,edgeCorrection=False)
PIXELS=3072*3080


def need(ok,error):
    if not ok:
        raise ValueError(error)


class MarsModelStage:
    def __init__(self, *, root, slot, atlas, scope, owner, safe_path, identify, register,
                 live, verified_spectra, atlas_custody, continuation, read_model, capture_after=None):
        self._root=Path(root)
        self._atlas=Path(atlas)
        self._scope=dict(scope)
        self._slot=dict(slot)
        field=slot["field"]
        need(field in {"Orion","M20"} and self._root.drive=="O:" and
             self._root.name==slot["reservation"] and safe_path(self._root)==self._root and
             self._atlas.name==ATLAS_LEAF and self._atlas.drive=="U:" and
             all(slot.get(key)==scope.get(key) for key in ("operation","session","reservation","request")),
             "ZTF_MARS_STAGE_SCOPE")
        self._prefix=f"stage-{1 if field=='Orion' else 2}-"
        self._owner=owner
        self._safe=safe_path
        self._identify=identify
        self._register=register
        self._live=live
        self._verified_spectra=verified_spectra
        self._atlas_custody=atlas_custody
        self._continuation=continuation
        self._read_model=read_model
        self._capture_after=capture_after
        self._root_id=identify(self._root,directory=True)
        self._state="NEW"
        self._base=None
        self._held_model=None
        self._console=None

    def _guard(self):
        need(self._live(self._slot.copy()) is True and self._safe(self._root)==self._root and
             self._identify(self._root,directory=True)==self._root_id,"ZTF_MARS_STAGE_AUTHORITY")
        need(self._verified_spectra(self._slot.copy()) is True,"ZTF_MARS_STAGE_SPECTRA")
        need(self._atlas_custody(self._atlas.as_posix(),ATLAS_SHA256) is True,"ZTF_MARS_STAGE_ATLAS")
        if self._slot["field"]=="M20":
            need(self._continuation(self._slot.copy()) is True,"ZTF_MARS_STAGE_M20_CONTINUATION")
        if self._base is not None:
            need(self._owner.stage_pin(self._slot,"calibratedImage")==self._base,"ZTF_MARS_STAGE_BASELINE")

    def assert_retained_inputs(self):
        self._guard()

    def assert_fresh_output(self,path):
        self._guard()
        expected=self._root/(self._prefix+"model.xisf")
        need(path==expected.as_posix() and not os.path.lexists(expected),"ZTF_MARS_STAGE_COLLISION")

    def descriptor(self,claim):
        self._guard()
        baseline=self._owner.stage_pin(self._slot,"calibratedImage")
        need(self._state=="NEW" and claim==baseline,"ZTF_MARS_STAGE_BASELINE")
        need(not any(os.path.lexists(self._root/(self._prefix+leaf)) for leaf in ("model.xisf","console.txt")),
             "ZTF_MARS_STAGE_COLLISION")
        self._base=dict(baseline)
        self._state="ARMED"
        return dict(scope=self._scope.copy(),atlasPath=self._atlas.as_posix(),atlasSha256=ATLAS_SHA256,
                    databaseTable=[[self._atlas.as_posix()]],step=dict(STEP),
                    inputXisf=(self._root/(self._prefix+"calibrated.xisf")).as_posix(),
                    outputXisf=(self._root/(self._prefix+"model.xisf")).as_posix())

    def _hold(self,role,claim,cap,leaf):
        need(type(claim) is dict and set(claim)=={"sha256","byteLength"} and type(claim["byteLength"]) is int and
             0<claim["byteLength"]<=cap and isinstance(claim["sha256"],str) and
             re.fullmatch(r"[a-f0-9]{64}",claim["sha256"]),"ZTF_MARS_STAGE_ARTIFACT")
        path=self._root/(self._prefix+leaf)
        need(self._safe(path)==path,"ZTF_MARS_STAGE_ARTIFACT")
        self._register(self._slot.copy(),role,self._identify(path))
        data=self._owner.read(self._slot,role,claim["byteLength"],claim["sha256"])
        return data,self._owner.stage_pin(self._slot,role)

    def hold_console(self,claim,data):
        self._guard()
        need(self._state=="ARMED" and self._console is None and type(data) is bytes and
             claim==dict(sha256=sha256(data).hexdigest(),byteLength=len(data)) and 0<len(data)<=1024**2,
             "ZTF_MARS_STAGE_CONSOLE")
        path=self._root/(self._prefix+"console.txt")
        need(self._safe(path.parent)==path.parent,"ZTF_MARS_STAGE_CONSOLE_PATH")
        try:
            with path.open("xb") as stream:
                need(stream.write(data)==len(data),"ZTF_MARS_STAGE_CONSOLE_WRITE")
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError as error:
            raise ValueError("ZTF_MARS_STAGE_CONSOLE_EXISTS") from error
        stored,expected=self._hold("console",claim,1024**2,"console.txt")
        need(stored==data,"ZTF_MARS_STAGE_CONSOLE_READBACK")
        self._guard()
        self._console=(dict(claim),expected)
        return dict(claim)


    def hold_model(self,claim):
        self._guard()
        need(self._state=="ARMED" and self._console is not None and self._held_model is None,"ZTF_MARS_STAGE_MODEL_HOLD_ORDER")
        data,pin=self._hold("model",claim,80*1024**2,"model.xisf")
        need(pin["objectId"]!=self._base["objectId"],"ZTF_MARS_STAGE_ALIAS")
        statistics=self._read_model(data)
        self._held_model=(dict(claim),pin,statistics)
        self._guard()
        return dict(claim)

    def evaluate(self,observation):
        self._guard()
        need(self._state=="ARMED" and type(observation) is dict and set(observation)=={
             "scope","startOrdinal","endOrdinal","nativeStatus","outcome","console","model"
        } and observation["scope"]==self._scope,"ZTF_MARS_STAGE_ORDER")
        start,end=observation["startOrdinal"],observation["endOrdinal"]
        need(type(start) is type(end) is int and 0<start<end,"ZTF_MARS_STAGE_ORDINAL")
        self._state="EVALUATING"
        need(self._console is not None and observation["console"]==self._console[0] and
             self._owner.stage_pin(self._slot,"console")==self._console[1],"ZTF_MARS_STAGE_CONSOLE_PIN")
        console=self._console[1]
        status=observation["nativeStatus"]
        need(status is None or type(status) is dict and set(status)=={"executeGlobal","isValid"} and
             all(type(value) is bool for value in status.values()),"ZTF_MARS_STAGE_STATUS")
        outcome=observation["outcome"]
        model=None
        statistics=None
        if status=={"executeGlobal":True,"isValid":True}:
            need(outcome=="MODEL_READ_BACK" and type(observation["model"]) is dict and set(observation["model"])=={
                "file","image","endOrdinal","readWithoutNormalization"},"ZTF_MARS_STAGE_MODEL")
            claimed=observation["model"]
            need(type(claimed["endOrdinal"]) is int and claimed["endOrdinal"]>end and
                 claimed["readWithoutNormalization"] is True,"ZTF_MARS_STAGE_MODEL")
            need(self._held_model is not None,"ZTF_MARS_STAGE_MODEL_NOT_HELD")
            pinned_claim,model,statistics=self._held_model
            need(claimed["file"]==pinned_claim and self._owner.stage_pin(self._slot,"model")==model,
                 "ZTF_MARS_STAGE_MODEL_PIN")
            need(statistics==claimed["image"] and statistics["width"]==3072 and statistics["height"]==3080 and
                 all(type(statistics[key]) is int and 0<=statistics[key]<=PIXELS for key in ("negative","positive","zero")) and
                 statistics["negative"]+statistics["positive"]+statistics["zero"]==PIXELS and
                 math.isfinite(statistics["minimum"]) and math.isfinite(statistics["maximum"]),
                 "ZTF_MARS_STAGE_MODEL_REREAD")
        else:
            need(observation["model"] is None and self._held_model is None and
                 outcome==("NATIVE_CALL_INCOMPLETE" if status is None else "NATIVE_CAUSE_UNPROVEN") and
                 not os.path.lexists(self._root/(self._prefix+"model.xisf")),"ZTF_MARS_STAGE_UNEXPECTED_MODEL")
        self._guard()
        after={}
        if self._slot["field"]=="M20":
            need(callable(self._capture_after),"ZTF_M20_AFTER_REQUIRED")
            after={"after":self._capture_after(dict(self._base)),"startOrdinal":start,"endOrdinal":end}
        self._guard()
        self._state="RETAINED"
        return {**self._scope,**after,"field":self._slot["field"],"atlasSha256":ATLAS_SHA256,"channel":"R",
                "source":dict(self._base),"attempted":True,"validModel":model is not None,"model":model,
                "console":console,"statistics":statistics,"nativeOutcome":outcome,"treatmentPublished":False,
                "nativeReason":None,"reasonIndependentlyVerified":False}

"""Verify the staged Orion treatment against the original held FITS, baseline and signed model."""
from hashlib import sha256
import os
from pathlib import Path
import re

FAMILY="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
FITS_PIN="1c35d7126f8d6ea9f283d238ceaf8c21752c74e228a72498a619a33af0dc72ee"
PIXELS=3072*3080


def need(ok,error):
    if not ok:
        raise ValueError(error)


class OrionTreatment:
    def __init__(self, *, root, slot, owner, safe_path, identify, register, assert_live,
                 read_source, verify_product, allowed_wcs_arcsec):
        self._root=Path(root)
        self._slot=dict(slot)
        need(slot.get("operation")==FAMILY and slot.get("field")=="Orion" and
             self._root.drive=="O:" and self._root.name==slot["reservation"] and
             safe_path(self._root)==self._root and 0<allowed_wcs_arcsec<1,"ZTF_ORION_TREATMENT_SCOPE")
        self.output=self._root/"stage-1-treated.xisf"
        self._root_id=identify(self._root,directory=True)
        self._owner=owner
        self._safe=safe_path
        self._identify=identify
        self._register=register
        self._live=assert_live
        self._source=read_source
        self._verify=verify_product
        self._wcs=allowed_wcs_arcsec
        self._state="NEW"
        self._baseline=None
        self._model=None

    def _guard(self):
        need(self._live(self._slot.copy()) is True and self._safe(self._root)==self._root and
             self._identify(self._root,directory=True)==self._root_id,"ZTF_ORION_TREATMENT_AUTHORITY")
        if self._baseline is not None:
            need(self._owner.stage_pin(self._slot,"calibratedImage")==self._baseline and
                 self._owner.stage_pin(self._slot,"model")==self._model,"ZTF_ORION_TREATMENT_INPUT_DRIFT")

    def reserve(self, *, baseline, model, output):
        self._guard()
        need(self._state=="NEW" and output==self.output.as_posix() and not os.path.lexists(self.output),
             "ZTF_ORION_TREATMENT_OUTPUT")
        need(baseline==self._owner.stage_pin(self._slot,"calibratedImage") and
             model==self._owner.stage_pin(self._slot,"model") and baseline["objectId"]!=model["objectId"],
             "ZTF_ORION_TREATMENT_INPUT")
        self._baseline=dict(baseline)
        self._model=dict(model)
        self._state="RESERVED"

    def verify_saved(self,claim):
        self._guard()
        need(self._state=="RESERVED" and type(claim) is dict and set(claim)=={"sha256","byteLength"} and
             type(claim["byteLength"]) is int and 0<claim["byteLength"]<=80*1024**2 and
             isinstance(claim["sha256"],str) and re.fullmatch(r"[a-f0-9]{64}",claim["sha256"]),
             "ZTF_ORION_TREATMENT_PIN")
        need(self._safe(self.output)==self.output,"ZTF_ORION_TREATMENT_OUTPUT")
        self._state="VERIFYING"
        observed=self._identify(self.output)
        self._register(self._slot.copy(),"treatedImage",observed)
        treatment=self._owner.read(self._slot,"treatedImage",claim["byteLength"],claim["sha256"])
        outfile=self._owner.stage_pin(self._slot,"treatedImage")
        need(outfile["objectId"] not in {self._baseline["objectId"],self._model["objectId"]},
             "ZTF_ORION_TREATMENT_ALIAS")
        baseline=self._owner.reread_pinned(self._slot,"calibratedImage",self._baseline)
        model=self._owner.reread_pinned(self._slot,"model",self._model)
        source=self._source(self._slot.copy(),FITS_PIN)
        need(type(source) is bytes and sha256(source).hexdigest()==FITS_PIN,"ZTF_ORION_TREATMENT_FITS")
        proof=self._verify(self._slot.copy(),source=source,baseline=baseline,model=model,treatment=treatment,
                           allowed_wcs_arcsec=self._wcs)
        need(proof["pixels"]==PIXELS and 0<proof["covered"]<=PIXELS and proof["gridSamples"]==1089 and
             proof["fitsSha256"]==FITS_PIN and proof["treatmentSha256"]==outfile["sha256"],
             "ZTF_ORION_TREATMENT_PROOF")
        self._guard()
        need(self._owner.stage_pin(self._slot,"treatedImage")==outfile,"ZTF_ORION_TREATMENT_OUTPUT_DRIFT")
        self._state="VERIFIED"
        return dict(field="Orion",source=dict(self._baseline),model=dict(self._model),artifact=outfile,**proof)

    def confirm_saved(self,proof):
        self._guard()
        need(self._state=="VERIFIED" and self._owner.stage_pin(self._slot,"treatedImage")==proof["artifact"],
             "ZTF_ORION_TREATMENT_OUTPUT_DRIFT")
        return proof

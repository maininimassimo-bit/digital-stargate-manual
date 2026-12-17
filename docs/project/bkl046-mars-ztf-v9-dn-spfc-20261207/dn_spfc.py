"""Verify the stored SPFC pixels independently before authorizing a model stage."""
from hashlib import sha256
from io import BytesIO
import re

from spfc_custodia import SpfcBaseline

PINS={
    "Orion":"1c35d7126f8d6ea9f283d238ceaf8c21752c74e228a72498a619a33af0dc72ee",
    "M20":"895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79",
}
SCHEMA="BKL046_ZTF_SPFC_DN_V1"
METADATA=("DSGDNGA","DSGDNZ","DSGSCSH","DSGDQSH","FILTER","OBSMJD")
PIXELS=3072*3080


def need(ok,error):
    if not ok:
        raise ValueError(error)


def compare(*, field, source, output, parse, fits, np, WCS, max_arcsec):
    pin=PINS[field]
    need(type(source) is bytes and sha256(source).hexdigest()==pin and 0<max_arcsec<1,
         "ZTF_SPFC_DN_FITS_PIN")
    with fits.open(BytesIO(source),checksum=True,memmap=False) as stack:
        need(len(stack)==1 and stack[0].verify_checksum()==1 and stack[0].verify_datasum()==1,
             "ZTF_SPFC_DN_FITS_CHECKSUM")
        original,source_header=stack[0].data.copy(),stack[0].header.copy()
    header,pixels=parse(output)
    need(original.shape==pixels.shape==(3080,3072) and
         original.dtype.kind==pixels.dtype.kind=="f" and original.dtype.itemsize==pixels.dtype.itemsize==4,
         "ZTF_SPFC_DN_FORMAT")
    need(all(key in source_header and header.get(key)==source_header[key] for key in METADATA) and
         (source_header["DSGDNGA"],source_header["DSGDNZ"])==(131072,-1024),"ZTF_SPFC_DN_METADATA")
    origin=original.astype(np.float32,copy=False)
    actual=pixels.astype(np.float32,copy=False)
    covered=origin!=0
    count=int(covered.sum())
    need(0<count<PIXELS and np.isfinite(origin).all() and np.isfinite(actual).all() and
         np.all((origin[covered]>0)&(origin[covered]<1)) and np.all(origin[~covered].view(np.uint32)==0),
         "ZTF_SPFC_DN_RANGE")
    need(np.array_equal(origin.view(np.uint32),actual.view(np.uint32)),"ZTF_SPFC_DN_PIXELS")
    x,y=np.meshgrid(np.linspace(0,3071,33),np.linspace(0,3079,33))
    ref,stored=(WCS(item,naxis=2).celestial for item in (source_header,header))
    need(ref.has_celestial and stored.has_celestial,"ZTF_SPFC_DN_WCS")
    separation=ref.pixel_to_world(x,y).separation(stored.pixel_to_world(x,y)).arcsec
    maximum=float(np.max(separation))
    need(np.isfinite(separation).all() and maximum<=max_arcsec,"ZTF_SPFC_DN_WCS")
    return dict(schema=SCHEMA,field=field,fitsSha256=pin,xisfSha256=sha256(output).hexdigest(),
                pixelCount=PIXELS,covered=count,masked=PIXELS-count,wcsSamples=1089,maxArcsec=maximum)


class VerifiedSpfcBaseline(SpfcBaseline):
    def __init__(self, *, held_input, profiles, compare_dn, verified_stage, **kwargs):
        self._dn=None
        self._read_profiles=profiles
        slot=dict(kwargs["slot"])
        field=slot["field"]
        need(kwargs["source_sha256"]==PINS[field],"ZTF_SPFC_DN_FITS_PIN")

        def verify(raw, claim, expected_slot, *, source_sha256, attest_original):
            need(expected_slot==slot and source_sha256==PINS[field] and self._dn is None,
                 "ZTF_SPFC_DN_SCOPE")
            properties=verified_stage(raw,claim,expected_slot,source_sha256=source_sha256,
                                      attest_original=attest_original)
            self._dn=compare_dn(field=field,source=held_input(expected_slot,source_sha256),output=raw)
            need(self._dn["xisfSha256"]==claim["xisfSha256"] and self._dn["fitsSha256"]==source_sha256,
                 "ZTF_SPFC_DN_PROOF")
            return properties

        super().__init__(verified_stage=verify,**kwargs)

    def verify_readback(self,observation):
        field=self._slot["field"]
        profiles=self._read_profiles(self._slot.copy())
        need(type(profiles) is list and [row.get("phase") for row in profiles]==["before","after"] and
             all(row.get("field")==field and re.fullmatch(r"[a-f0-9]{64}",row.get("sha256","")) and
                 isinstance(row.get("objectId"),str) for row in profiles) and
             profiles[0]["objectId"]!=profiles[1]["objectId"],"ZTF_SPFC_DN_SPECTRAL_PROOF")
        proof=super().verify_readback(observation)
        self._guard()
        need(self._dn is not None and proof["baseline"]["sha256"]==self._dn["xisfSha256"] and
             profiles==self._read_profiles(self._slot.copy()),"ZTF_SPFC_DN_CUSTODY")
        return {**proof,"dnProof":self._dn,"spectralProof":profiles}
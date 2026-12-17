"""Trace the third NGC 288 short exposure's archive DQ4096 across products and logs."""
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

PINS = {
    "j9l929dwq_raw.fits": "a069c6eb832552dc7198cea1550f745f10bc1f3001a2ad29c79218a2c85830c3",
    "j9l929dwq_flt.fits": "4d74bd976c05b5aa12603fe1e371a597288ce70c6b0cd79d5c9c39eddb746c24",
    "j9l929dwq_flc.fits": "81127d413d2d7a31a71eb85fe3857734f8b28a73cebd188304707b1b31c4bfa0",
    "j9l929010_asn.fits": "e736fa517fd374668c26cdbfe8239b9d16a95f4785e433f2c1441dc5ba8720ba",
    "j9l929010_log.txt": "9280e200b41e54063d60637ba6b081f0c7b9af855a20c314f42cd1b199a9a2a6",
    "maschera.json": "3ecc75fbbddfec154601dc33a44d39356db6862e7db569b99bf78eead329583c",
}


def need(value, message):
    if not value:
        raise ValueError(message)


def verify(path):
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==PINS[path.name], f"Fingerprint differs: {path.name}")
    return path


def main():
    directory, flc, screen, runtime, output = map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    visits = verify(directory/"j9l929010_asn.fits")
    log = verify(directory/"j9l929010_log.txt").read_text(encoding="utf-8")
    measured = json.loads(verify(screen).read_bytes())
    raw_path, flt_path = (verify(directory/f"j9l929dwq_{kind}.fits") for kind in ("raw","flt"))
    verify(flc)
    match = re.findall(r"Processing Step 'Driz_CR' started at ([^\n]+)\n(.*?)"
                       r"Processing Step 'Driz_CR' finished at ([^\n]+)",log,re.S)
    stages = [{"start":begin.strip(),"end":last.strip()} for begin,info,last in match
              if re.search(r"\bcrbit\s*:\s*4096\b",info) and re.search(r"\bdriz_cr\s*:\s*True\b",info)]
    need(stages and "Could not align j9l929dwq_flc.fits to absolute astrometric frame" in log,
         "Archive processing evidence differs")
    for kind in ("flt","flc"):
        for ext in (1,2):
            need(f"-Drizzle input: j9l929dwq_{kind}.fits[sci,{ext}]" in log, "Missing association input")
    with fits.open(visits) as asa:
        present = [row["MEMNAME"].strip().lower() for row in asa["ASN"].data
                   if row["MEMTYPE"].strip() == "EXP-DTH" and bool(row["MEMPRSNT"])]
    need(len(present)==5 and "j9l929dwq" in present,"Archive membership differs")
    chips = []
    with fits.open(raw_path,memmap=False) as raw, fits.open(flt_path,memmap=False) as flt, fits.open(flc,memmap=False) as corrected:
        for i,kind in ((raw,"PERFORM"),(flt,"PERFORM"),(corrected,"COMPLETE")):
            need(i[0].header["ROOTNAME"].lower()=="j9l929dwq" and i[0].header["EXPTIME"]==10
                 and i[0].header["PCTECORR"]==kind,"Exposure or correction differs")
        for chip in (1,2):
            a,b,c = (next(h["DQ",s.ver] for s in h if s.name=="SCI" and s.header["CCDCHIP"]==chip)
                     for h in (raw,flt,corrected))
            need(a.data is None and "PIXVALUE" in a.header,"RAW DQ representation differs")
            raw_value = int(a.header["PIXVALUE"])
            fld,cld=(np.asarray(x.data,dtype=np.uint16) for x in (b,c))
            need(fld.shape==cld.shape==(2048,4096),"Calibrated dimensions differ")
            flags_f,flags_c=(x&np.uint16(4096)!=0 for x in (fld,cld))
            original = next(row["targetsWithProjectionOnChip"] for row in measured["chips"] if row["chip"]==chip)
            spots=[]
            for row in original:
                x,y = row["peakXY"]
                q1,q2=int(fld[y,x]),int(cld[y,x])
                need(q2==row["peakFlag"], "Target DQ differs from screening report")
                spots.append({"sourceId":row["sourceId"],"peakXY":row["peakXY"],"fltDQ":q1,"flcDQ":q2})
            chips.append({"chip":chip,"rawDqConstant":raw_value,"rawDqHas4096":bool(raw_value&4096),
                          "fltFlag4096":int(np.count_nonzero(flags_f)),"flcFlag4096":int(np.count_nonzero(flags_c)),
                          "sharedFlag4096":int(np.count_nonzero(flags_f&flags_c)),
                          "flag4096OnlyFLT":int(np.count_nonzero(flags_f&~flags_c)),
                          "flag4096OnlyFLC":int(np.count_nonzero(flags_c&~flags_f)),
                          "peaks":spots})
    result = {"schema":"BKL046_NGC288_THIRD_SHORT_DQ4096_ARCHIVE_LINEAGE_V1","fitsAndEvidenceSha256":PINS,
              "associationExposures":present,"drizCRStagesWith4096":stages,"absoluteArchiveAlignmentFailed":True,
              "chips":chips,"physicalAttributionForEachPixel":False,"scientificClosure":False}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

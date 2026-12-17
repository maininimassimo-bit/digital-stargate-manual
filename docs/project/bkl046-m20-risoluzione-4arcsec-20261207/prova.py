"""Prespecified 4 arcsec candidate, same mask guards for ZTF and VPHAS+."""
from hashlib import sha256
import json
from pathlib import Path
import sys


MASKED="BKL046-M20-ZTF-Convoluzione-Maschera-20261207/verifica.py"
PIN="9c6d98b68c8ee5359b34738cc8ab72733ab67a64ef2c68220d40913c52886823"
TARGET=4.


def replace(source,old,new):
    if source.count(old)!=1:
        raise ValueError("INTERFACE:"+old)
    return source.replace(old,new)


def main(root,work,assets):
    raw=(root/MASKED).read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("SOURCE_DRIVER_HASH")
    source=raw.decode("utf-8-sig")
    source=replace(source,
        "        if threshold is not None:\n"
        "            return original(np,image,quality,x,y,inside,scale,native_sigma,threshold)\n"
        "        sigma2=(5./2.3548200450309493/scale)**2-native_sigma**2",
        "        sigma2=(target/2.3548200450309493/scale)**2-native_sigma**2")
    source=replace(source,"        valid=(dq==0)&np.isfinite(data)",
                   "        valid=((dq==0) if threshold is None else (dq>=threshold))&np.isfinite(data)")
    source=replace(source,
        '        diagnostics.append(dict(projected=int(len(chosen)),centerValid=int(occupied.sum()),',
        '        diagnostics.append(dict(survey="ZTF" if threshold is None else "VPHAS",'
        'projected=int(len(chosen)),centerValid=int(occupied.sum()),'
        'scaleArcsec=scale,nativeSigmaPx=native_sigma,')
    source=replace(source,'            raise ValueError("NO_ZTF_PROJECTED_CENTERS")',
                   '            raise ValueError("NO_PROJECTED_CENTERS")')
    source=replace(source,'    exec(compile(source,str(root/DRIVER),"exec"),scope)',
        '    if source.count("TARGET=5.")!=1:\n'
        '        raise ValueError("TARGET_INTERFACE")\n'
        '    source=source.replace("TARGET=5.",f"TARGET={target!r}")\n'
        '    exec(compile(source,str(root/DRIVER),"exec"),scope)')
    source=replace(source,'    days=[label.split("/")[1]',
        '    ztf=[record for record in diagnostics if record["survey"]=="ZTF"]\n'
        '    vphas=[record for record in diagnostics if record["survey"]=="VPHAS"]\n'
        '    days=[label.split("/")[1]')
    source=replace(source,'len(diagnostics)!=len(days)','len(ztf)!=len(days) or len(vphas)!=21')
    source=replace(source,'dict(zip(days,diagnostics,strict=True))','dict(zip(days,ztf,strict=True))')
    source=replace(source,'    return report',
        '    widths=[label for label in report["measuredWidthsAndPixelScales"] if label.startswith("VPHAS/")]\n'
        '    report["vphasCoverage"]=dict(zip(widths,vphas,strict=True))\n'
        '    return report')
    scope=dict(__name__="m20_four_arcsec",target=TARGET)
    exec(compile(source,str(root/MASKED),"exec"),scope)
    report=scope["main"](root,work,assets)
    if report["targetFwhmArcsec"]!=TARGET or report["minKernelMass"]!=.95 or report["maxSyntheticModeErrorFraction"]!=.05:
        raise ValueError("CANDIDATE_SCOPE")
    report.update(schema="BKL046_M20_4ARCSEC_MASKED_BOTH_SURVEYS_V1",maskedDriverSha256=PIN)
    return report


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

"""Evaluate nominal H-alpha/[N II] transmission and WFI resolution scales."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np


LINES = {"NII6548": (6548.05,6549.86), "Halpha": (6562.801,6564.614), "NII6583": (6583.45,6585.27)}
FILTERS = {
    "WFI856": ("curva-WFI-856-svo.xml", "LaSilla/WFI.ESO856_filter",
               "2e1a92f6023ad471333df7d9c1a61d1ce58203e316c668a9bd247a334cc4ba35"),
    "EMMI654": ("curva-EMMI-654-svo.xml", "LaSilla/EMMI.Halpha",
                "5bba5f0a074850c41669576c9049c2c556ebd892f84d0cf5ff4047651c06d65f"),
}


def read_curve(path, expected_id, expected_hash):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected_hash:
        raise ValueError(f"{path.name}: altered SVO response")
    root=ET.fromstring(raw)
    if {el.get("value") for el in root.findall(".//{*}PARAM") if el.get("name")=="filterID"}!={expected_id}:
        raise ValueError("Unexpected filter identity")
    fields=root.findall(".//{*}FIELD")
    if len(fields)!=2 or fields[0].get("unit") not in {"Angstrom","angstrom","AA"}:
        raise ValueError("Unrecognised filter curve coordinates")
    values=np.array([[float(el.text) for el in row] for row in root.findall(".//{*}TR")])
    grid, trans=values.T
    if np.any(np.diff(grid)<=0) or not np.isfinite(values).all():
        raise ValueError("Invalid transmission curve")
    return grid,trans


def main():
    directory, output = map(Path,sys.argv[1:])
    filters=[]
    for label,(name,fid,digest) in FILTERS.items():
        w,t=read_curve(directory/name,fid,digest)
        cases=[]
        for convention,index in (("air",0),("vacuum",1)):
            for v in (220.0,247.1,252.4,280.0):
                factor=np.sqrt((1+v/299792.458)/(1-v/299792.458))
                positions={name:rest[index]*factor for name,rest in LINES.items()}
                transfer={line:float(np.interp(position,w,t)) for line,position in positions.items()}
                cases.append(dict(convention=convention,scenarioVelocityKms=v,linePositionsAngstrom=positions,
                                  transmission=transfer,nii6583OverHalphaTransmission=transfer["NII6583"]/transfer["Halpha"]))
        filters.append(dict(label=label,profileSvoId=fid,profileSha256=digest,scenarios=cases))
    wavelength_grid=np.arange(646,669,.02)
    positions=np.array([v[0]/10 for v in LINES.values()])
    sigma=4.4/(2*np.sqrt(2*np.log(2)))
    profiles=np.exp(-.5*((wavelength_grid[:,None]-positions[None,:])/sigma)**2)
    profiles/=np.linalg.norm(profiles,axis=0)
    d=np.abs(positions-positions[1])
    output_data=dict(schema="BKL046_NGC1850_WFI_EMMI_NOMINAL_HALPHA_RESPONSE_V1",filterProfiles=filters,
                 localInstrumentThroughputMeasured=False,sourceSpecificVelocityMeasured=False,
                 wfiR50Commissioning=dict(dispersionNmPerPixel=.691,resolutionNm=4.4,
                    zeroPointVariationPixelsApprox=3,haToNiiSeparationNm=[float(d[0]),float(d[2])],
                    haToNiiSeparationPixels=[float(d[0]/.691),float(d[2]/.691)],
                    illustrativeGaussianTemplateCorrelation=(profiles.T@profiles).tolist(),
                    source617WavelengthZeroPointQualified=False),
                 lineDecompositionMeasured=False,spectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(output_data,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

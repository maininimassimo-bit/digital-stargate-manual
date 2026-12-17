import hashlib
import json
from pathlib import Path
import sys
from astropy.io import fits


def main():
    directory, output=map(Path,sys.argv[1:])
    raw=(directory/"intervalli.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="26c38f420c9fe4d28c2fd071adc38bb774a598880802a61cddad5e8396b1d72e"
    provenance=json.loads(raw)
    plan=(directory/"piano.json").read_bytes()
    assert hashlib.sha256(plan).hexdigest()=="aa81e64bce20aaecb77147bdcF5fbc658e53b5c49d332008893932e80af63ce7".lower()
    windows=json.loads(plan)["spectralWindowsAirAngstrom"]
    verified={}
    for role in ("combined","earlier","later"):
        item=provenance[role]
        asset=directory/item["name"]
        assert asset.stat().st_size==item["size"]
        with asset.open("rb") as f:
            assert hashlib.file_digest(f,"sha256").hexdigest()==item["sha256"]
        with fits.open(asset,memmap=True) as f:
            primary=f[0].header
            data=f["DATA"].header
            assert primary["INSTRUME"]=="MUSE" and data["CTYPE3"]=="AWAV"
            assert data["CUNIT3"].lower()=="angstrom"
            assert (primary["MJD-OBS"],primary["MJD-END"],primary["NCOMBINE"])==(
                    item["mjdStart"],item["mjdEnd"],item["ncombine"])
            wave=[data["CRVAL3"]+(n+1-data["CRPIX3"])*data["CD3_3"] for n in range(data["NAXIS3"])]
            assert set(item["shapes"])=={"DATA","STAT"}
            assert all(list(f[k].shape)==v for k,v in item["shapes"].items())
            counts={name:sum(low<=x<=high for x in wave) for name,(low,high) in windows.items()}
            assert min(counts.values())>=8
            verified[role]=dict(sha256=item["sha256"],mjdStart=item["mjdStart"],mjdEnd=item["mjdEnd"],
                                exposureCount=item["ncombine"], wavelengthBinsInAirAngstrom=counts)
    before,after=verified["earlier"],verified["later"]
    assert before["mjdEnd"]<after["mjdStart"]
    both=verified["combined"]
    assert both["mjdStart"]<=before["mjdStart"]<after["mjdEnd"]==both["mjdEnd"]
    result=dict(schema="BKL046_MUSE_HBETA_CUTOUT_VERIFICATION_V1",
                provenanceSha256=hashlib.sha256(raw).hexdigest(),records=verified,
                disjointSingleObservations=True,combinedNotAnIndependentEpoch=True,
                rawExposureMembershipOfCombinedProved=False,astrometryVerified=False,
                independentSpectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()

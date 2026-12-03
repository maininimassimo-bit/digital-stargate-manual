from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.request import urlopen


def main():
    directory,runtime=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    first=(directory/"acquisizione.json").read_bytes()
    first_sha="8fbc2ac5637fcb6a6d4ff1c69a7a5f901053ca7d85e0b82ef9b29055dde541ed"
    if sha256(first).hexdigest()!=first_sha:
        raise ValueError("Original archive index differs")
    expected={("N5",36),("N17",48)}

    def download(item):
        prior=(directory/item["file"]).read_bytes()
        if sha256(prior).hexdigest()!=item["sha256"]:
            raise ValueError("Original subset differs")
        with fits.open(BytesIO(prior)) as previous:
            older=[(h.name,int(h.header["CCDNUM"])) for h in previous[1:]]
        if set(older)!= {("N4",35),("N16",47)}:
            raise ValueError("Archive index discrepancy did not reproduce")
        indices=sorted(int(r["hdu:hdu_idx"])+1 for r in item["selectedHdus"])
        url=f'https://astroarchive.noirlab.edu/api/retrieve/{item["archiveMd5"]}/?hdus='+",".join(map(str,indices))
        with urlopen(url, timeout=30) as reply:
            raw=reply.read(55*1024*1024+1)
        if len(raw)>55*1024*1024 or len(raw)%2880 or not raw.startswith(b"SIMPLE  ="):
            raise ValueError("Download is not the expected complete FITS subset")
        with fits.open(BytesIO(raw),checksum=True) as images:
            if int(images[0].header["EXPNUM"])!=item["exposure"]:
                raise ValueError("Different exposure in FITS primary")
            actual={(h.name,int(h.header["CCDNUM"])) for h in images[1:]}
            if actual!=expected:
                raise ValueError(f"Different physical CCDs {actual}")
            for image in images:
                for key,check in (("CHECKSUM",image.verify_checksum),("DATASUM",image.verify_datasum)):
                    if key in image.header and check()!=1:
                        raise ValueError("Invalid FITS checksum")
        report=dict(item,source=url,file=f'{item["exposure"]}-N5-N17-raw-verificato.fits',
                    sha256=sha256(raw).hexdigest(),bytes=len(raw),actualExtensions=sorted(actual),
                    firstSubsetSha256=item["sha256"],firstSubsetExtensions=older)
        return report,raw

    with ThreadPoolExecutor(max_workers=3) as executor:
        results=list(executor.map(download,json.loads(first)["assets"]))
    for report,raw in results:
        with (directory/report["file"]).open("xb") as file:
            file.write(raw)
    with (directory/"acquisizione-verificata.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_ORION_DECAM_EXACT_RAW_SUBSETS_VERIFIED_V1",archiveIndexSha256=first_sha,
                       assets=[r for r,_ in results]),out,indent=2,allow_nan=False)
        out.write("\n")
    print([(r["exposure"],r["bytes"],r["actualExtensions"]) for r,_ in results])


if __name__=="__main__":
    main()


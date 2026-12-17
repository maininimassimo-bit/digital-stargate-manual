"""Verify the frozen Orion/M20 inputs and their two launch-package archives."""
import json
from hashlib import file_digest,sha256
from pathlib import Path,PurePosixPath
import stat
import sys
import zipfile


PACKAGE="BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207"
MANIFEST="ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
ZIP="19e3b2e92582973614010b6c91a33c88ecff7d1940890ff65ba90c7bbe5c85d5"
SCM="6aec845f24030eb138a148bf985e5cd36b53c6c51ea4c06efa846e0c10bd9b0a"


def need(condition,message):
    if not condition:
        raise ValueError(message)


def unique_pairs(items):
    result={}
    for key,value in items:
        need(key not in result,"DUPLICATE_KEY:"+key)
        result[key]=value
    return result


def digest(path):
    s=path.stat(follow_symlinks=False)
    need(stat.S_ISREG(s.st_mode) and not getattr(s,"st_file_attributes",0)&0x400,"FILE_TYPE:"+path.name)
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def validate(root,archives):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    package=root/PACKAGE
    payload=(package/"manifest.json").read_bytes()
    need(sha256(payload).hexdigest()==MANIFEST,"MANIFEST_SHA")
    manifest=json.loads(payload,object_pairs_hook=unique_pairs)
    need(manifest["nativeAdmission"] is False and len(manifest["files"])==164,"MANIFEST_SCOPE")
    names={}
    observers={}
    for item in manifest["files"]:
        name=PurePosixPath(item["file"])
        need(not name.is_absolute() and ".." not in name.parts and "\\" not in str(name) and ":" not in str(name)
             and str(name).casefold() not in names,"UNSAFE_PACKAGE_MEMBER")
        names[str(name).casefold()]=str(name)
        member=package.joinpath(*name.parts)
        need(member.stat().st_size==item["bytes"] and digest(member)==item["sha256"],
             "PACKAGE_MEMBER:"+str(name))
    for label,archive in archives.items():
        path=archive/(PACKAGE+".zip")
        need(digest(path)==ZIP,"ARCHIVE_SHA:"+label)
        with zipfile.ZipFile(path) as file:
            entries={entry.filename.replace("\\","/"):entry for entry in file.infolist() if not entry.is_dir()}
            need(len(entries)==sum(not item.is_dir() for item in file.infolist()),"DUPLICATE_ARCHIVE_ENTRY")
            for item in manifest["files"]:
                key=item["file"]
                need(key in entries and entries[key].file_size==item["bytes"] and
                     sha256(file.read(entries[key])).hexdigest()==item["sha256"],"ZIP_MEMBER:"+key)
        observers[label]=dict(archiveSha256=ZIP,membersVerified=len(names))
    plan=json.loads((package/"launcher/piano-statico.json").read_bytes(),object_pairs_hook=unique_pairs)
    need(set(plan["fields"])=={"Orion","M20"} and not plan["admissionRequested"] and
         not plan["nativeLaunchAuthority"],"STATIC_PLAN_SCOPE")
    fields={}
    for name,item in plan["fields"].items():
        member=Path(item["inputFits"])
        ref=item["reference"]
        need(member.name==ref["input"]["name"] and member.stat().st_size==ref["input"]["byteLength"] and
             digest(member)==item["inputFitsSha256"]==ref["input"]["sha256"],"INPUT_IDENTITY:"+name)
        with fits.open(member,memmap=False) as ff:
            ff.verify("exception")
            need(len(ff)==1 and ff[0].data.shape==(ref["height"],ref["width"]) and
                 ref["referenceFrame"]=="ICRS" and len(ref["sentinels"])==5,"INPUT_STRUCTURE:"+name)
            image=ff[0].data
            sky=WCS(ff[0].header).celestial
            separations=[]
            for x,y,value,ra,dec in ref["sentinels"]:
                need(float(image[y,x])==value,"FITS_SENTINEL_PIXEL:"+name)
                point=SkyCoord(ra,dec,unit="deg",frame="icrs")
                error=float(sky.pixel_to_world(x,y).icrs.separation(point).arcsec)
                need(error<=0.001,"FITS_SENTINEL_WCS:"+name)
                separations.append(error)
            fields[name]=dict(inputSha256=item["inputFitsSha256"],shape=list(image.shape),
                              pixelSentinels=len(separations),maxWcsErrorArcsec=max(separations))
    wrapper=root/"BKL046-MARS-ZTF-V9-Preflight-Pacchetto-SCM-20261207/Collauda-SCM-Sonda-v2.ps1"
    need(digest(wrapper)==SCM,"SCM_WRAPPER_SHA")
    return dict(schema="BKL046_NATIVE_INPUT_AND_ARCHIVE_READBACK_V1",manifestSha256=MANIFEST,
                membersVerified=len(names),archives=observers,fields=fields,scmWrapperSha256=SCM,
                operation=plan["operation"],verifiedUsingAstropy=True,
                pixInsightOrientationQualified=False,nativeAdmissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    report=validate(Path(sys.argv[1]),dict(H=Path(sys.argv[2]),K=Path(sys.argv[3])))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

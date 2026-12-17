"""Compress only the five ZTF working FITS verified against both archives."""
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from zipfile import ZipFile

FIXTURES = {
    "BKL046-ZTF-M20-PS1-Continuo-i-20261207": ("stack.wt.fits","stack.fits"),
    "BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207":
        ("stack.mask.fits","stack.wt.fits","stack.fits"),
}
HELPER = Path("O:/BKL046-MARS-v9-Capacita-NTFS-20261208/ricomprimi-2.py")
H = Path("U:/coordinatore-r4-bkl046")
K = Path("O:/BKL046-archivi-ricollocati-K-20261201")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def main(output):
    require(os.environ["COMPUTERNAME"].upper()=="DSG-SHARED","VM")
    helper_code = HELPER.read_bytes()
    scope = dict(__name__="ntfs_replica_helper")
    exec(compile(helper_code,str(HELPER),"exec"),scope)
    identity, allocated = (scope[name] for name in ("identity","allocate_bytes"))
    todo = []
    for folder,names in FIXTURES.items():
        name = f"{folder}.zip"
        a,b = H/name,K/name
        archive_hash=digest(a)
        require(archive_hash==digest(b),"ARCHIVES_DIFFER")
        with ZipFile(b) as source:
            for leaf in names:
                path=Path("O:/")/folder/leaf
                ident=identity(path)
                require(not path.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_COMPRESSED,
                        "ALREADY_COMPRESSED")
                matches=[item for item in source.infolist() if Path(item.filename).name==leaf]
                require(len(matches)==1 and matches[0].file_size==ident[2],"ARCHIVE_MEMBER")
                with source.open(matches[0]) as member:
                    expected=file_digest(member,"sha256").hexdigest()
                require(digest(path)==expected and identity(path)==ident,"WORKING_FITS_DIFFERS")
                todo.append((path,ident,expected,name,archive_hash))
    before=shutil.disk_usage("O:\\").free
    rows=[]
    compact=Path(os.environ["SystemRoot"])/"System32"/"compact.exe"
    for path,ident,expected,archive,archive_hash in todo:
        require(digest(path)==expected and identity(path)==ident,"PRE_COMPRESSION_DRIFT")
        old=allocated(path)
        run=subprocess.run([str(compact),"/C","/Q",str(path)],cwd=path.parent,stdin=subprocess.DEVNULL,
                           capture_output=True,timeout=150)
        require(run.returncode==0,"COMPACT_FAILED")
        require(path.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_COMPRESSED and
                identity(path)==ident and digest(path)==expected,"POST_COMPRESSION_DRIFT")
        rows.append(dict(path=str(path),sha256=expected,archive=archive,archiveSha256=archive_hash,
                         logicalBytes=ident[2],allocatedBefore=old,allocatedAfter=allocated(path)))
    after=shutil.disk_usage("O:\\").free
    data=dict(schema="BKL046_MARS_V9_ZTF_NTFS_CAPACITY_V1",freeBefore=before,freeAfter=after,
              files=rows, helperSha256=sha256(helper_code).hexdigest(),
              outputVolumeMinimumBytes=698503168,trackedArtifactCapacityPass=after>=698503168,
              nativePeakMeasured=False,canonicalRegistryAccessed=False,nativeAdmissionRequested=False)
    with output.open("x", encoding="utf-8") as file:
        json.dump(data,file,indent=2,sort_keys=True)
        file.write("\n")
    print(json.dumps({key:value for key,value in data.items() if key!="files"}))


if __name__=="__main__":
    main(Path(sys.argv[1]))
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import zipfile


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data)


def unpack(archive, target, keep):
    copies = 0
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, archive.name)
        for entry in z.infolist():
            if entry.is_dir():
                continue
            path = PurePosixPath(entry.filename)
            require(not path.is_absolute() and ".." not in path.parts and "\\" not in entry.filename,
                    entry.filename)
            leaf = keep(path)
            if leaf is not None:
                write(target / leaf,z.read(entry))
                copies += 1
    return copies


def main(root, h, k):
    audit = {}
    def paired(name):
        left,right=h/name,k/name
        sha=digest(left)
        require(sha==digest(right), name)
        audit[name]=sha
        return left

    candidate=paired("BKL046-M20-Consegna-Candidata-20261208.zip")
    docs=root/"candidata"
    files=unpack(candidate,docs,lambda p:p if p.parts[0]=="docs" else None)
    require(files == 173,"candidate paths")
    actual=docs/"docs"/"project"
    def location(slug):
        return actual/f"bkl046-ztf-m20-{slug}-20261208"
    frozen=location("complete-frozen-cohort")
    local=location("local-masked-background")
    stamp=location("irsa-center-psf")
    reference=location("gaussian-seeing-sensitivity")
    stellar=location("local-stellar-psf")
    model=location("local-psf-holdout")
    centre_cross=location("empirical-cross-convolution")
    local_cross=location("local-psf-cross-convolution")
    q_noise=location("noise-after-local-psf")
    propagated=location("propagated-shot-noise")
    supplementary=root/"dipendenza-rumore-nativo"

    def survey(stem):
        return paired(f"BKL046-ZTF-M20-{stem}-20261208.zip")

    ingressi=root/"ingressi"
    manifests=("acquisizione.json","recupero.json",*(f"recupero-{i}.json" for i in range(2,9)),"piano.json")
    for stem in ("Replica-Pulita-2020-2025","Replica-Pulita-Recupero","Recupero-Prodotti-Interi",
                 "Ultimo-Controllo","Piano-Copertura-Completa"):
        unpack(survey(stem),ingressi,lambda p:p.name if p.suffix==".fits" or p.name in manifests else None)
    require(len(list(ingressi.glob("*.fits")))==112,"FITS count")
    for name in manifests:
        require((ingressi/name).is_file(),name)
    # Downloaded survey data are intentionally supplied by the archives, while code and reports
    # are supplied by the exact Git candidate. The one additional code dependency is recorded.
    unpack(survey("PSF-IRSA"),stamp,lambda p:p if p.parts[0]=="stampe" and p.suffix==".fits" else None)
    unpack(survey("PSF-Locale"),stellar,lambda p:p if p.name=="ps1-m20.csv" else None)
    unpack(survey("Rumore-Nativo"),supplementary,
           lambda p:p if p.name in ("misura.py","protocollo.json") else None)
    require(not (location("native-pixel-noise")/"misura.py").is_file(), "supplement changed")
    installed=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
    require(installed.is_dir(),"installed Astropy runtime")
    completed={}
    results=root/"risultati"
    results.mkdir()

    def run(label, code, arguments, expected):
        path=results/f"{label}.json"
        log=results/f"{label}.log"
        with log.open("xb") as f:
            subprocess.run([sys.executable,"-I","-S","-B",str(code),
                            *(str(a) for a in arguments),str(path)],stdout=f,stderr=subprocess.STDOUT,check=True)
        require(path.read_bytes()==expected.read_bytes(),label)
        completed[label]={"sha256":digest(path),"matchedCandidateExactly":True}
        return path

    intensity=run("intensita",frozen/"misura.py",(ingressi,local),frozen/"riscontro.json")
    write(ingressi/"riscontro-finale.json",intensity.read_bytes())
    run("psf-locale",stellar/"misura.py",(stellar,ingressi,stamp,reference,local),stellar/"riscontro-finale.json")
    run("modelli-psf",model/"misura.py",(model,ingressi,stellar,reference,local),model/"riscontro.json")
    run("convoluzione-fondo",local_cross/"misura.py",
        (local_cross,ingressi,model,centre_cross,reference,local),local_cross/"riscontro.json")
    run("convoluzione-rumore",q_noise/"misura.py",
        (q_noise,ingressi,model,centre_cross,local_cross,reference,supplementary,local),q_noise/"riscontro.json")
    work=root/"propagazione"
    work.mkdir()
    write(work/"protocollo.json",(propagated/"protocollo.json").read_bytes())
    run("propagazione-rumore",propagated/"misura.py",
        (work,ingressi,model,centre_cross,local_cross,reference,supplementary,local,q_noise),
        propagated/"riscontro.json")

    proof=dict(schema="BKL046_M20_CLEAN_BRANCH_ARCHIVE_REPLAY_V1",candidateFiles=files,
               fitsInputs=112, pairedArchiveSha256=audit, matchedResults=completed,
               supplementalCode={"path":"docs/project/bkl046-ztf-m20-native-pixel-noise-20261208",
                                 "files":["misura.py","protocollo.json"]},
               installedRuntime=str(installed),nativeExecutions=0,scientificClosures=0)
    write(root/"riscontro.json",(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(proof["matchedResults"],sort_keys=True))


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
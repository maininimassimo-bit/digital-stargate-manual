"""Exercise the result reader on an explicitly synthetic FITS package."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

root, runtime = map(Path,sys.argv[1:])
script = root/"rileggi-risultato-scipost.py"
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

with tempfile.TemporaryDirectory(prefix="scipost-output-fixture-",dir=root) as temp:
    tmp = Path(temp)
    evidence = tmp/"guest"
    evidence.mkdir()
    delivery = tmp/"consegna.json"
    delivery.write_text(json.dumps({"stage":"fixture-A826","transfer":{"sha256":"7"*64}}),encoding="utf-8")
    (evidence/"ingressi.json").write_text(json.dumps({"stage":"fixture-A826","verifiedMembers":32,"transferSha256":"7"*64,
        "pluginSha256":"a7ea7cbd63cb8e4b6c261f4ff870df7806f4eccc8696a1055844b8e021c7167a",
        "seedReceiptSha256":sha256(delivery.read_bytes()).hexdigest()}),encoding="utf-8")
    values=np.arange(60,dtype=np.float32).reshape((3,4,5))
    data=fits.ImageHDU(values,name="DATA")
    for i,axis in enumerate(("RA---TAN","DEC--TAN","AWAV"),1):
        data.header[f"CTYPE{i}"]=axis
    fits.HDUList([fits.PrimaryHDU(),data,fits.ImageHDU(np.ones_like(values),name="STAT")]).writeto(evidence/"DATACUBE_FINAL.fits")
    for name in ("IMAGE_FOV_0001.fits","OBJECT_RESAMPLED.fits","PIXTABLE_REDUCED_0001.fits","fov_clean.fits"):
        fits.PrimaryHDU(values[0]).writeto(evidence/name)
    (evidence/"products.sha256").write_text("".join(
        f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(evidence.glob("*.fits"))
    ),encoding="ascii")
    (evidence/"execution.log").write_text("".join(
        f'Loading pixel table "/mnt/dsg-scipost/input/PIXTABLE_OBJECT_0001-{i:02}.fits"\n'
        for i in range(1,25)
    )+"Starting sky subtraction\n",encoding="utf-8")
    for suffix in ("before","after"):
        (evidence/f"counters-{suffix}.txt").write_text("pswpin 1\npswpout 2\noom_kill 0\n",encoding="ascii")
    (evidence/"packages.txt").write_text("fixture\n",encoding="ascii")
    (evidence/"resource-samples.txt").write_text("1 2 3 4 5\n",encoding="ascii")
    (evidence/"exit-code.txt").write_text("0\n",encoding="ascii")
    disk=tmp/"result.raw"
    with tarfile.open(disk,"w",format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(evidence.iterdir()):
            tar.add(path,arcname=path.name)
    raw=disk.read_bytes()
    serial=tmp/"serial.log"
    log=("DSG_SCIPOST_INPUT_VERIFIED\nDSG_SCIPOST_BEGIN\n"
         f"DSG_SCIPOST_RESULT {len(raw)} {sha256(raw).hexdigest()}\nDSG_SCIPOST_OK\n")
    serial.write_text(log,encoding="ascii")
    cli=[sys.executable,"-I","-S","-B",str(script),str(serial),str(disk),
         str(delivery),str(runtime),str(root)]
    dest=tmp/"archived"
    call=subprocess.run([*cli,str(dest)],text=True,capture_output=True,timeout=60)
    if call.returncode: raise ValueError(call.stderr)
    verified=json.loads((dest/"riscontro-scipost.json").read_bytes())
    if "fov_clean.fits" not in verified["products"] or not verified["archiveContentVerified"] or verified["verifiedInputIfus"]!=24 or verified["products"]["DATACUBE_FINAL.fits"]["shapeZYX"]!=[3,4,5]:
        raise ValueError(f"Synthetic readback differs: {call}")
    def refuse(label, message):
        leaf=tmp/label
        x=subprocess.run([*cli,str(leaf)],text=True,capture_output=True,timeout=60)
        if x.returncode!=1 or leaf.exists() or message not in x.stderr:
            raise ValueError(f"Expected refusal for {label}: {x}")
    serial.write_text(log.replace("DSG_SCIPOST_OK\n",""),encoding="ascii")
    refuse("unfinished","Guest did not confirm")
    serial.write_text(log,encoding="ascii")
    disk.write_bytes(raw[:-1]+bytes([raw[-1]^255]))
    refuse("changedDisk","TAR SHA-256")
    disk.write_bytes(raw)
    delivery.write_text('{"stage":"unrelated"}',encoding="ascii")
    refuse("unrelatedDelivery","frozen input delivery differ")
result={"scope":"synthetic FITS result and receipt","productsRechecked":len(verified["products"]),
        "allFixtureIfuLogEntries":verified["verifiedInputIfus"],
        "shapeZYX":verified["products"]["DATACUBE_FINAL.fits"]["shapeZYX"],
        "unfinishedRefused":True,"changedDiskRefused":True,"unrelatedDeliveryRefused":True,
        "guestExecutionVerified":False,"scientificEquivalenceVerified":False}
with (root/"archiviazione-scipost-verificato.json").open("x", encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(result))
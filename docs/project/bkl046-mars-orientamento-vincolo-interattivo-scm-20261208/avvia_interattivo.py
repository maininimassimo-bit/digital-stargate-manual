"""Enter the protected interactive roles under the sealed package and reviewed plans."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

ROOT=Path("C:/Program Files/DSG-MARS-v13-OperatorSigner/orientation")
PIN=re.compile(r"[a-f0-9]{64}")
ENTRY="avvia_interattivo.py"
SEALED=(
    "import hashlib,sys;from pathlib import Path;"
    "p=Path(sys.argv.pop(1));s=p.read_bytes();assert hashlib.sha256(s).hexdigest()==sys.argv.pop(1);"
    "exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})"
)


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def read(path,pin,maximum=65536):
    need(path.resolve(strict=True)==path and PIN.fullmatch(pin),"ZTF_INTERACTIVE_BOOT_PATH")
    with path.open("rb") as stream:
        raw=stream.read(maximum+1)
    need(0<len(raw)<=maximum and sha256(raw).hexdigest()==pin,"ZTF_INTERACTIVE_BOOT_PIN")
    return raw


def service_image_sha(bootstrap, loader, manifest, plan, trust):
    need(all(PIN.fullmatch(pin) for pin in (bootstrap,loader,manifest,plan,trust)),
         "ZTF_INTERACTIVE_BOOT_IMAGE_PIN")
    python=r"C:\Program Files\DSG-MARS-v12-Signer\python\python.exe"
    source=str(ROOT/"avvio-protetto.py")
    exact=f'"{python}" -I -S -B -c "{SEALED}" "{source}" {bootstrap} {loader} {manifest} {plan} {trust}'
    return sha256(exact.encode("utf-8")).hexdigest()

def main(args):
    need(len(args)==7 and args[0] in ("verify","controller","parent","observer") and
         all(PIN.fullmatch(item) for item in args[1:]) and Path(__file__)==ROOT/ENTRY and
         sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,
         "ZTF_INTERACTIVE_BOOT_ARGUMENT")
    role,launcher,loader,manifest,service_pin,trust,image=args
    read(ROOT/ENTRY,launcher)
    source=ROOT/"carica_scm.py"
    ns={"__name__":"sealed_orientation_loader","__file__":str(source)}
    exec(compile(read(source,loader),str(source),"exec"),ns)
    bootstrap=sha256((ROOT/"avvio-protetto.py").read_bytes()).hexdigest()
    need(service_image_sha(bootstrap,loader,manifest,service_pin,trust)==image, "ZTF_INTERACTIVE_BOOT_IMAGE")
    service=read(ROOT/"plan.json",service_pin)
    settings=json.loads(service)
    need(settings["interactiveLauncherSha256"]==launcher, "ZTF_INTERACTIVE_BOOT_LAUNCHER")
    plan_pin=settings["interactivePlanSha256"]
    interactive=read(ROOT/"interactive.json",plan_pin)

    def command(child_role):
        return [sys.executable,"-I","-S","-B","-c",SEALED,str(ROOT/ENTRY),launcher,
                child_role,launcher,loader,manifest,service_pin,trust,image]

    for name in ("NODE_OPTIONS", "NODE_PATH"):
        os.environ.pop(name,None)
    with ns["open_package"](ROOT,manifest,expose_guard=True) as (_, verify):
        from ingresso_interattivo import run_role
        result=run_role(role,package=ROOT,manifest_pin=manifest,launcher_pin=launcher,service_plan=service,
                        service_plan_pin=service_pin,interactive_plan=interactive,trust_pin=trust,image_pin=image,
                        self_command=command,verify_custody=verify)
    if role in ("verify","controller"):
        print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1:])

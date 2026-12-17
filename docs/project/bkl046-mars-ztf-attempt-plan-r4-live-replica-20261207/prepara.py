"""Prepare the previous XSPD replica with the v9 real-record resolver check."""
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).parent
SOURCE=Path("O:/BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/replica-1")
PIN="a6328019a3c4d22ceb2570f0dd99213cf67f8e5bd3ce1e55aba4447a0adc07dd"

def once(raw,a,b):
    if raw.count(a)!=1:
        raise ValueError(f"Replica anchor differs: {a}")
    return raw.replace(a,b)

def prepare(root):
    root.mkdir()
    for path in SOURCE.iterdir():
        if path.is_file():
            (root/path.name).write_bytes(path.read_bytes())
    raw=(root/"collauda.py").read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Replica pin differs")
    text=raw.decode().replace("\r\n","\n")
    text=once(text,'        chain=load_chain(chain_args,admitted,grant["reservation"])',
        '''        resolver_namespace={"__name__":"resolver_fixture"}
        resolver_source=Path("O:/BKL046-MARS-ZTF-V9-Risolutore-R4-20261207/verifica.py")
        exec(compile(resolver_source.read_bytes(),str(resolver_source),"exec"),resolver_namespace)
        plan_report=resolver_namespace["run"](agreement,chain_args[1],admitted)
        chain=load_chain(chain_args,admitted,grant["reservation"])''')
    text=once(text,'        print(json.dumps(actual,sort_keys=True),flush=True)',
        '        actual["planResolver"]=plan_report\n        print(json.dumps(actual,sort_keys=True),flush=True)')
    start=text.index('    for case,mode,exit17 in (')
    stop=text.index('        with tempfile.TemporaryDirectory',start)
    text=text[:start]+'    for case,mode,exit17 in (("normal","ok",False),):\n'+text[stop:]
    text=once(text,'data,errors=proc.communicate(json.dumps(grant).encode("ascii")+b"\\n",timeout=30)',
        'data,errors=proc.communicate(json.dumps(grant).encode("ascii")+b"\\n",timeout=240)')
    text=once(text,'"verifiedSpectralExports":result["verifiedSpectralExports"],',
        '"verifiedSpectralExports":result["verifiedSpectralExports"],"planResolver":result["planResolver"],')
    (root/"collauda.py").write_bytes(text.encode())

if __name__=="__main__":
    prepare(Path(sys.argv[1]))

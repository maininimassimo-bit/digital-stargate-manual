"""Assemble the side-by-side MARS v13 candidate by reusing the pinned v12 assembler."""
from hashlib import sha256
from pathlib import Path
import sys


ORIGINAL=Path("O:/BKL046-MARS-custodia-v12/prepara-staging.py")
PIN="07f965fd5a8a8807252cbfd9498079f68ef3730bb87bf92ac56d0b2104991b6d"
SELECTOR="e756e96861f6ec7b97bbc09f7758bbf6e660cb00c351ab853e7009ae14b16d05"
INVENTORY="f046d94b7ca54b50ddb929b0ee5cacab0ddcc731f79a80c38eb5b0125431c0da"


def replace_one(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"Unexpected builder boundary: {old}")
    return source.replace(old,new)


def main():
    directory,selector=map(Path,sys.argv[1:])
    directory=directory.resolve(strict=True)
    selector=selector.resolve(strict=True)
    if sha256(selector.read_bytes()).hexdigest()!=SELECTOR:
        raise ValueError("Selector differs")
    text=ORIGINAL.read_bytes()
    if sha256(text).hexdigest()!=PIN:
        raise ValueError("Prior builder differs")
    source=text.decode()
    updates=(
        ('HERE=Path(__file__).resolve().parent',f'HERE=Path({str(directory)!r})'),
        ('OLD=Path("C:/Program Files/DSG-MARS-UI-v11")','OLD=Path("C:/Program Files/DSG-MARS-UI-v12")'),
        ('NEW=Path("C:/Program Files/DSG-MARS-UI-v12")','NEW=Path("C:/Program Files/DSG-MARS-UI-v13")'),
        ('INV_PIN="f8cc0073f7a644a9987c682957b0ae68e7e23c48636919abaaa05bd3044eeb3b"',f'INV_PIN="{INVENTORY}"'),
        ('CANDIDATE=Path("O:/BKL046-MARS-v11-seq1-4cbfc473-riscontro/protocollo-candidato.py")',
         f'CANDIDATE=Path({str(selector)!r})'),
        ('CANDIDATE_PIN="17c3f42ffe72bd5cb29e79dfe26eb41471b2a28677b82d738e6ef9fb20ac978f"',
         f'CANDIDATE_PIN="{SELECTOR}"'),
        ('value.replace("DSG-MARS-UI-v11","DSG-MARS-UI-v12").replace("DSG-MARS-UI-control-v11","DSG-MARS-UI-control-v12")',
         'value.replace("DSG-MARS-UI-v12","DSG-MARS-UI-v13").replace("DSG-MARS-UI-control-v12","DSG-MARS-UI-control-v13")'),
        ('br"DSG-MARS-UI-(?:control-)?v11"', 'br"DSG-MARS-UI-(?:control-)?v12"'),
        ('f"{PART}/desktop-qt-manifest.json",f"{PART}/rilettura-2/manifest-runtime.json",',
         'f"{PART}/desktop-qt-manifest.json",f"{PART}/rilettura-2/manifest-runtime.json",\n'
         '        f"{PART}/selettore.ps1",f"{PART}/supervisore.py",'),
        ('BKL046_MARS_PROTECTED_PROGRAM_V12_STAGING','BKL046_MARS_PROTECTED_PROGRAM_V13_STAGING'),
    )
    for before,after in updates:
        source=replace_one(source,before,after)
    before='''    if proposed!=mutable[protocol].replace(b"#engine ECMA6",b"#engine v8"):
        raise ValueError("Unexpected qualification protocol delta")
    write(protocol,proposed)
    set_text(relative,replace_one(relocate_text(relative),by_path[protocol]["sha256"],CANDIDATE_PIN))
    name=f"{PART}/ingresso.py"
    set_text(name,replace_one(relocate_text(name),by_path[relative]["sha256"],staged[relative]["sha256"]))'''
    after='''    if bytes([0]) in proposed or b"AutomationIdProperty" not in proposed or b"MARS_QUALIFY_TRANSCRIPT_ABSENT" not in proposed:
        raise ValueError("Unexpected console selector")
    selector_name=f"{PART}/selettore.ps1"
    supervisor=f"{PART}/supervisore.py"
    write(selector_name,proposed)
    set_text(supervisor,replace_one(relocate_text(supervisor),by_path[selector_name]["sha256"],CANDIDATE_PIN))
    set_text(protocol,relocate_text(protocol))
    set_text(relative,replace_one(relocate_text(relative),by_path[protocol]["sha256"],staged[protocol]["sha256"]))
    name=f"{PART}/ingresso.py"
    code=replace_one(relocate_text(name),by_path[relative]["sha256"],staged[relative]["sha256"])
    set_text(name,replace_one(code,by_path[supervisor]["sha256"],staged[supervisor]["sha256"]))'''
    if '\r\n' in source:
        source=source.replace('\r\n','\n')
    source=replace_one(source,before,after)
    namespace={"__name__":"pinned_staging_builder","__file__":str(ORIGINAL)}
    exec(compile(source,str(ORIGINAL),"exec"),namespace)
    namespace["main"]()


if __name__=="__main__":
    main()

from hashlib import file_digest
import ast
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).parent
ROOT = HERE.parent
FIELD = ROOT / "BKL046-F656N-SN1987A-parallelo-20261205"
ENGINE = ROOT / "BKL046-NGC1850-F656N-flussi-ripetuti-v699" / "misura-flussi.py"

def pinned(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Pin differs: {path.name}")
    return path

def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Source layout differs: {before}")
    return source.replace(before, after, 1)

def main():
    chip, astropy, output = sys.argv[1:]
    chip_number = int(chip)
    registration_pin = "94cfb64adea8347886ec13a80e9b526b0845922e6c33bd13386b5a3b56b7dfc5"
    registration = json.loads(pinned(HERE / "gruppi.json", registration_pin).read_bytes())
    # The array is produced in detector order by the pinned registration run.
    dx, dy = registration["chips"][chip_number - 1]["trainingShiftXY"]
    if (dx, dy) != {1: (1, 3), 2: (1, 2)}[chip_number]:
        raise ValueError("Frozen relative shift differs")
    engine_pin = "bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
    source = pinned(ENGINE, engine_pin).read_text(encoding="utf-8")
    node, = (x for x in ast.parse(source).body if isinstance(x, ast.FunctionDef) and x.name == "load")
    tagged = ast.get_source_segment(source, node)
    tagged = replace_once(tagged, 'h.header["CCDCHIP"]==2', f'h.header["CCDCHIP"]=={chip}')
    tagged = replace_once(tagged, "        xy=wcs.all_world2pix(positions,0,quiet=True)",
                          '        xy=wcs.all_world2pix(positions,0,quiet=True)\n'
                          '        if label == "icd602d1q":\n'
                          '            xy=relative_seeds(positions)')

    def install_relative(fits, wcs_type, engine):
        second = pinned(FIELD / "icd603g1q-flc.fits",
                        "3e06a9d764c11f5fae70e1c81edfb9ff3b30b8532cdf1c83dc4145e637348dac")
        def relative_seeds(positions):
            with fits.open(second) as image:
                sci, = (h for h in image if h.name == "SCI" and h.header["CCDCHIP"] == chip_number)
                return wcs_type(sci.header, fobj=image).all_world2pix(positions, 0, quiet=True) - [dx, dy]
        namespace = engine["load"].__globals__
        namespace["relative_seeds"] = relative_seeds
        exec(compile(tagged, str(ENGINE), "exec"), namespace)
        engine["load"] = namespace["load"]

    original = pinned(FIELD / "verifica.py", "039f554143b32543b36b6a0eac538242847fa031ce7979817ef303e323193f3e")
    outer = runpy.run_path(str(original))
    library = outer["main"].__globals__
    leaf, pin = library["MODE"][chip]
    adapter = pinned(ROOT / "BKL046-F656N-HH399-candidati-20261205" / leaf, pin)
    method_layout = '    scope={"__name__":"hh399_frozen_uvis'+chip+'"'
    source_adapter = adapter.read_text(encoding="utf-8")
    source_adapter = replace_once(source_adapter, method_layout,
        '    previous=previous.replace("    all_ids=", '
        '"    install_relative(fits,WCS,engine)\\n    all_ids=",1)\n'
        '    scope={"install_relative":install_relative,"__name__":"hh399_frozen_uvis'+chip+'"')
    outer_source = original.read_text(encoding="utf-8")
    outer_source = replace_once(outer_source, '    text=raw.decode()', '    text=source_adapter')
    outer_source = replace_once(outer_source, '"__file__":__file__,"__name__":"__main__"',
                                '"__file__":__file__,"__name__":"__main__","install_relative":install_relative')
    sys.argv = [str(original), chip, astropy, output]
    exec(compile(outer_source, str(original), "exec"),
         {"__file__": str(original), "__name__": "__main__",
          "source_adapter": source_adapter, "install_relative": install_relative})

if __name__ == "__main__":
    main()
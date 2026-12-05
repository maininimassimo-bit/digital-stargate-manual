"""Apply the already frozen HH 399 field adapter to the independent SN 1987A pair."""
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
MODE={
   "1": ("verifica-uvis1.py","0bc68a02226c72d5cb9e6660f6af09b1cf6152a02674826ad5dcfeb12d9403e0"),
   "2": ("verifica.py","9b9e4d8d57db5feec50b815205f245767a148ad2566c7e4b5136b54e1c69a65c"),
}
SHA_MAP={
    "3ab91eae1af02203fd1953f9b70a0b68b0d1705d9cdee499cbed8ce7db3bf138":
       "f8d494a46d6f7ee1880c2b42a1ee5eaf844b5ddd290393f7bedbd822777204eb",
    "f88ef83042e4d99f027052437103a3e07a85627dbc560da1376e8211a06808e0":
       "8d16ae30783770e48314bc4f357b56546c7b29a18682b318770a6b9b265d0165",
    "4344cd0603bc0f77ac7b2885286b8791397e1504272402914b2de7720afad911":
       "631a1e1f9bd6a017e7682883be38f85c881a29b4c86123bf1196003c5fc69f63",
    "60451d9dc2e5c4f7879323f5ab011c680ea67ed2b3d92ad9c781fb0973453343":
       "73bd2c5ecae1b7bfe38d986595f6e569e1d6291f30a0a8dfedf4e947560cdbee",
    "f77354b84070b69a8dd600ec4f1d2e8e3cfc39b2f9364d416f3e951d1d2a9dbb":
       "3e06a9d764c11f5fae70e1c81edfb9ff3b30b8532cdf1c83dc4145e637348dac",
}


def main():
    chip, astropy, output = sys.argv[1:]
    leaf,pin=MODE[chip]
    source=ROOT/"BKL046-F656N-HH399-candidati-20261205"/leaf
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("Field adapter pin differs")
    text=raw.decode()
    mappings=SHA_MAP | {
        "ifrp11vxq":"icd602d1q",
        "ifrp12a8q":"icd603g1q",
        '["files"]}':'["observations"]}',
        "prefixSha256":"headerSha256",
        '"program":18209':'"program":13401',
        f"BKL046_HH399_F656N_UVIS{chip}_RESERVED_FIELD_V1":
            f"BKL046_SN1987A_PARALLEL_F656N_UVIS{chip}_RESERVED_FIELD_V1",
    }
    for old,new in mappings.items():
        if text.count(old)!=1:
            raise ValueError(f"Adapter layout differs: {old}")
        text=text.replace(old,new,1)
    sys.argv=[sys.argv[0],astropy,output]
    exec(compile(text,str(source),"exec"),{"__file__":__file__,"__name__":"__main__"})


if __name__=="__main__":
    main()

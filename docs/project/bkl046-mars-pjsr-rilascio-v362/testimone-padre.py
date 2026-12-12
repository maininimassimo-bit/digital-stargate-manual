from hashlib import sha256
import json
from os import getpid
from pathlib import Path
import sys

file=Path(__file__).parent.parent/"BKL046-MARS-roundtrip-padre-figlio-v1/identita.py"
raw=file.read_bytes()
assert sha256(raw).hexdigest()=="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
api={}
exec(compile(raw,str(file),"exec"),api)
with api["LiveProcess"](getpid()) as hold:
    print(json.dumps(hold.observe()),flush=True)
raise SystemExit(0 if sys.stdin.buffer.readline()==b"done\n" else 13)

from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).parent
ORIGINAL=Path("O:/BKL046-API-probe-R4-Soggetto-Comune-R18-20261208")
PINS={
    "coordinator.py":"d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df",
    "handoff.cjs":"10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049",
    "original-parent-adapter.cjs":"3b281c80edcd0db69aadbbeb7bebe9547e3d3dedaa0d365a5e5718833c63a312",
}


def main():
    for name,pin in PINS.items():
        raw=(ORIGINAL/name).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"SOURCE_PIN: {name}")
        if name=="original-parent-adapter.cjs":
            src=raw.decode("utf-8")
            anchor=" guard.on('error',fence);\n"
            if src.count(anchor)!=1:
                raise ValueError("PIPE_HANDLER_ANCHOR")
            src=src.replace(anchor,anchor+""" // Stream write callbacks and emitted errors are distinct in Node.
 for(const pipe of [guard.stdin,guard.stdout,guard.stderr])pipe.on('error',fence);
""")
            raw=src.encode("utf-8")
        with (ROOT/name).open("xb") as file:
            file.write(raw)


if __name__=="__main__":
    main()

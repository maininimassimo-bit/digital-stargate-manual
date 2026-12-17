"""Use the same broker fixture with a delay before opening each Win32 pipe."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from time import sleep
from types import ModuleType


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-MARS-DECam-Broker-Operatore-V4-20261210"
BROKER = PRIOR / "broker.py"
FIXTURE = PRIOR / "fixture.py"


def pinned(path, digest):
    source = path.read_bytes()
    if sha256(source).hexdigest() != digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return source


def main():
    frozen = pinned(BROKER, "0ad045b7ab60fe90f94471880bf69f05c0fc8a6fc03b901bc7e2bc655c0494bd")
    pinned(FIXTURE, "1de17e558c77392dc1da6f17834005380a66d03791f2f4316addb1b1eb3ae6da")
    broker = ModuleType("broker")
    broker.__file__ = str(BROKER)
    exec(compile(frozen, str(BROKER), "exec"), broker.__dict__)
    original = broker.load

    def load(file, digest):
        dependency = original(file, digest)
        if file != broker.PIPE:
            return dependency
        serve = dependency["serve"]

        @contextmanager
        def delayed(*args, **kwargs):
            sleep(0.35)
            with serve(*args, **kwargs) as handle:
                yield handle

        return {**dependency, "serve": delayed}

    broker.load = load
    sys.modules["broker"] = broker
    runpy.run_path(str(FIXTURE), run_name="__main__")


if __name__ == "__main__":
    main()

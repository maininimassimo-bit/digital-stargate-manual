"""Run the pinned guardian against a fresh registry owned by this witness."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
from subprocess import PIPE, DEVNULL, Popen, TimeoutExpired
import sys
from threading import Thread
from uuid import UUID

OPERATION = "BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001"
SCRIPT_PIN = "4b861e6c1826e28440198087007a0415d3645938103f3a47c24aa581ffd31e74"


def digest(raw):
    return sha256(raw).hexdigest()


class Guardian:
    def __init__(self, process, registry):
        self.process, self.registry = process, registry
        self.responses = Queue()

        def read():
            for line in process.stdout:
                self.responses.put(line)
            self.responses.put(None)

        Thread(target=read, daemon=True).start()
        ready = self.receive("LEASE_READY")
        self.reservation = str(UUID(ready["reservation"]))
        if ready["reservation"] != self.reservation:
            raise ValueError("R4_RESERVATION_FORMAT")

    def record(self, name):
        return (self.registry / f"{self.reservation}-{name}.json").read_bytes()

    def receive(self, expected):
        value = self.responses.get(timeout=12)
        if value is None:
            raise ValueError(f"R4_ENDED_BEFORE_{expected}")
        response = json.loads(value)
        if response["status"] != expected:
            raise ValueError(f"R4_EXPECTED_{expected}")
        return response

    def send(self, **command):
        self.process.stdin.write(json.dumps(command).encode() + b"\n")
        self.process.stdin.flush()

    def bind(self, identity):
        self.send(command="BIND_ORIGINAL", pid=identity["pid"], creationFiletime=identity["creationFiletime"])
        bound = self.receive("ORIGINAL_BOUND")
        self.acquired, self.original = self.record("acquired"), self.record("original")
        acquired = json.loads(self.acquired)
        original = json.loads(self.original)
        if (bound["pid"], bound["creationFiletime"], bound["callerPid"]) != (
            identity["pid"], identity["creationFiletime"], os.getpid()
        ) or (original["pid"], str(original["creationFiletime"]), original["callerPid"]) != (
            identity["pid"], identity["creationFiletime"], os.getpid()
        ) or (acquired["reservation"], acquired["operation"], acquired["coordinatorPid"]) != (
            self.reservation, OPERATION, self.process.pid
        ):
            raise ValueError("R4_RECORD_SCOPE")
        return dict(registry=str(self.registry), reservation=self.reservation, operation=OPERATION,
                    callerPid=os.getpid(), acquiredSha256=digest(self.acquired), originalSha256=digest(self.original))

    def guard(self):
        if self.process.poll() is not None or (
            (self.registry / "active.json").read_bytes() != self.acquired or
            self.record("acquired") != self.acquired or self.record("original") != self.original
        ):
            raise ValueError("R4_LEASE_OR_BINDING_CHANGED")

    def release(self, exit_code, output):
        self.guard()
        if exit_code != 0:
            raise ValueError("R4_WITNESS_EXIT")
        self.send(command="RELEASE")
        self.receive("LEASE_RELEASED")
        raw = self.record("released")
        if self.process.wait(timeout=8) != 0 or (self.registry / "active.json").exists() or (
            self.record("acquired") != self.acquired or self.record("original") != self.original
        ):
            raise ValueError("R4_RELEASE_UNCERTAIN")
        released = json.loads(raw)
        if released["parentExitCode"] != exit_code or any(
            released.get(k) != v for k, v in json.loads(self.acquired).items()
        ):
            raise ValueError("R4_RELEASE_SCOPE")
        for name, body in (("acquired", self.acquired), ("original", self.original), ("released", raw)):
            with (output / f"r4-{name}.json").open("xb") as file:
                file.write(body)
        return digest(raw)


@contextmanager
def isolated_guardian(work):
    script = Path(__file__).with_name("r4-fixture.py")
    if digest(script.read_bytes()) != SCRIPT_PIN:
        raise ValueError("R4_FIXTURE_CHANGED")
    registry = work / "r4-fixture-state"
    with Popen([sys.executable, "-I", "-S", "-B", str(script), str(registry)],
               stdin=PIPE, stdout=PIPE, stderr=DEVNULL) as process:
        try:
            yield Guardian(process, registry)
        finally:
            process.stdin.close()
            if process.poll() is None:
                try:
                    process.wait(timeout=5)
                except TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

"""Compare separate native process observations with the GUI witness self-report."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
inspect = run_path(str(ROOT / "ispeziona.py"))["inspect"]
BASE = ROOT.parent / "BKL046-Drizzle-Identita-Nativa-20261210"
CANDIDATE = BASE / "build-a/candidate"
FIXTURE = BASE / "DrizzleConsoleWitness.exe"
PIN = "280e88f7af9a40d24db603f15a8815f878c291e38e20e2420b9b769c33543850"


def refuse(action, reason, *, windows_exit=False):
    try:
        action()
    except ValueError as error:
        assert reason in str(error), str(error)
    except OSError as error:
        if not windows_exit or error.winerror not in (6, 87, 1168):
            raise
    else:
        raise AssertionError("invalid native observation accepted")


def main():
    assert sha256(FIXTURE.read_bytes()).hexdigest() == PIN
    with TemporaryDirectory() as directory:
        marker = Path(directory) / "marcatore.txt"
        marker.write_text("Testimone di identità Windows di BKL-046", encoding="utf-8")
        with subprocess.Popen([str(FIXTURE), str(marker)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8") as child:
            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    line = pool.submit(child.stdout.readline).result(timeout=8).strip()
                    hwnd, pid, session, birth, thread = line.split("|")
                    expected = dict(pid=int(pid), creationFiletime=birth, session=int(session),
                                    thread=int(thread), hwnd=int(hwnd))
                    assert expected["pid"] == child.pid and expected["session"] > 0
                    arguments = (CANDIDATE, child.pid, birth, int(session), FIXTURE, PIN)
                    for _ in range(2):
                        result = inspect(*arguments)
                        assert result["identity"] == expected
                        assert result["executableSha256"] == PIN and Path(result["image"]) == FIXTURE
                    refuse(lambda: inspect(CANDIDATE, child.pid, str(int(birth) + 1), int(session), FIXTURE, PIN),
                           "observed process generation differs")
                    refuse(lambda: inspect(CANDIDATE, child.pid, birth, int(session) + 1, FIXTURE, PIN),
                           "observed process session differs from expected")
                    refuse(lambda: inspect(CANDIDATE, child.pid, birth, int(session), FIXTURE, "0" * 64),
                           "expected executable bytes differ")
                finally:
                    if child.poll() is None:
                        child.stdin.write("stop\n")
                        child.stdin.flush()
                    assert child.wait(timeout=8) == 0
            refuse(lambda: inspect(*arguments), "original process exited", windows_exit=True)
    print(json.dumps({"schema": "BKL046_DRIZZLE_INDEPENDENT_WINDOWS_OBSERVER_V1",
                      "matchesSelfReportedWindow": 2, "wrongGenerationRejected": True, "wrongSessionRejected": True,
                      "wrongExecutableDigestRejected": True, "exitedProcessRejected": True,
                      "session": int(session), "normalExit": True, "nativeHandleQueryOnly": True,
                      "admissionRequested": False, "pixInsightStarted": False}, sort_keys=True))


if __name__ == "__main__":
    main()

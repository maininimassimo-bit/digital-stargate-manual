"""Exercise the volume observer with a controlled Windows child."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "osserva.py"
loader = importlib.util.spec_from_file_location("mars_observer", SCRIPT)
obs = importlib.util.module_from_spec(loader)
loader.loader.exec_module(obs)

WITNESS = """
import os, sys, time
from pathlib import Path
if sys.stdin.readline().strip() != "write":
    raise ValueError("fixture signal")
for root in sys.argv[1:]:
    with (Path(root) / "data.bin").open("xb", buffering=0) as f:
        for i in range(8):
            f.write(os.urandom(1024 * 1024))
        os.fsync(f.fileno())
time.sleep(1)
"""


def main(output):
    roots = ("C:/", "O:/")
    assert min(shutil.disk_usage(root).free for root in roots) > 750 * 1024**2
    with tempfile.TemporaryDirectory(dir=roots[0], prefix="bkl046-io-observation-") as c_dir, \
         tempfile.TemporaryDirectory(dir=roots[1], prefix="bkl046-io-observation-") as o_dir:
        with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", WITNESS, c_dir, o_dir],
                              stdin=subprocess.PIPE, text=True) as peer:
            try:
                handle = obs.open_process(obs.QUERY_AND_WAIT, False, peer.pid)
                obs.check(handle)
                try:
                    creation, image = obs.identity(handle)
                finally:
                    obs.close_handle(handle)
                for create, exe in ((creation + 1, image), (creation, image.with_name("another.exe"))):
                    try:
                        obs.monitor(peer.pid, create, exe, roots, 0.05, 0.1)
                    except ValueError as exc:
                        assert str(exc) == "original live process identity differs"
                    else:
                        raise AssertionError("incorrect identity accepted")
                preliminary = obs.monitor(peer.pid, creation, image, roots, 0.05, 0.1)
                assert not preliminary["originalProcessExited"] and peer.poll() is None

                def proceed():
                    peer.stdin.write("write\n")
                    peer.stdin.flush()

                report = obs.monitor(peer.pid, creation, image, roots, 0.05, 10, notify=proceed)
                assert report["originalProcessExited"] and peer.wait(timeout=1) == 0
                assert report["processWriteBytesObservedDelta"] >= 16 * 1024**2
                assert all(report["initialFreeBytes"][root] - minimum >= 4 * 1024**2
                           for root, minimum in report["minimumObservedFreeBytes"].items())
                assert all((Path(folder) / "data.bin").stat().st_size == 8 * 1024**2
                           for folder in (c_dir, o_dir))
            finally:
                if peer.poll() is None:
                    peer.kill()
                    peer.wait()
    summary = {"schema": "BKL046_MARS_V9_VOLUME_OBSERVER_WINDOWS_FIXTURE_V1",
               "verifiedVolumes": ["C:", "O:"], "wrongCreationRejected": True,
               "wrongImageRejected": True, "timeoutLeftWitnessLive": True,
               "processExitObserved": True, "minimumObservedOnBothVolumes": True,
               "trackedChildWriteAtLeast16MiB": True, "samplePeriodSeconds": 0.05,
               "cleanupComplete": not Path(c_dir).exists() and not Path(o_dir).exists(),
               "actualPixInsightPeakMeasured": False, "nativeAdmissionRequested": False}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(summary, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

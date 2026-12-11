"""Keep the original native process while allowing service-side observation."""

from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OWNER = ROOT / "processo.py"
OWNER_SHA = "1e9d139da3dc6cc794131acfe22d4f4584339d13520164d0576f5d8b55616ffd"
ACCESS = ROOT / "accesso.py"
ACCESS_SHA = "b822b765b1f6da1b433a1cebd47b86e2c0805df2663c5df0e6eb0da4a3ec9648"


def load(file, expected):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("DECAM_NATIVE_ACCESS_DEPENDENCY")
    pinned = {"__name__": "pinned_native_access", "__file__": str(file)}
    exec(compile(raw, str(file), "exec"), pinned)
    return pinned


def owner_type():
    original = load(OWNER, OWNER_SHA)
    grant = load(ACCESS, ACCESS_SHA)["grant_query_and_wait"]

    class ServiceVisibleProcess(original["OwnedProcess"]):
        def launch(self, argv, *, cwd, env, stdout, stderr):
            child = super().launch(argv, cwd=cwd, env=env, stdout=stdout, stderr=stderr)
            current = self.observe()
            grant({key: current[key] for key in ("pid", "creationFiletime", "session")})
            if self.child is not child or self.observe() != current:
                raise ValueError("DECAM_NATIVE_ACCESS_ORIGINAL_DRIFT")
            return child

    return ServiceVisibleProcess, original


def pixinsight_owner(session, assert_live):
    owner, original = owner_type()
    return owner(image=original["PIXINSIGHT"], image_sha256=original["PIXINSIGHT_SHA"],
                 session=session, assert_live=assert_live)

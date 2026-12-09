"""Fence the differential startup at the original parent and signed start target."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from time import time_ns

from render import K_ARCHIVE, LIBRARY_SHA, OPERATION, PI, PLAN_SHA, REVIEW_SHA, canon, need


PI_HASH = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
SLOT = 221
FRAGMENT_SHA = "82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499"
PROFILE_CONTRACT_SHA = "fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986"


def digest(value):
    return sha256(value).hexdigest()


def write_once(path, data):
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


class DifferentialNativeStart:
    """Keep preparation locks until the original process exit is independently checked."""

    def __init__(self, owner, *, check_image, open_locks, scan_pixinsight):
        self._owner = owner
        self._check_image = check_image
        self._open_locks = open_locks
        self._scan = scan_pixinsight
        self._attempted = False
        self._dispatched = False
        self._locks = None

    @property
    def dispatch_may_have_started(self):
        return self._dispatched

    def start(self, *, scope, material, issue_start, consume_start, assert_running,
              observe, check_custody, check_profile, check_storage):
        need(not self._attempted, "DECAM_START_ALREADY_ATTEMPTED")
        self._attempted = True
        scope, material = deepcopy((scope, material))
        launcher = material["launcher"]
        payload = material["payload"]
        fragment = material["fragment"]
        authority = launcher["authority"]
        directory = Path(launcher["cwd"])
        scratch = K_ARCHIVE / "decam-scratch" / scope["reservation"]
        startup = directory / "decam-orion-startup.js"
        spectral = directory / "decam-fragment.xspd"
        binding = directory / "launch-binding.json"
        argv = (str(PI), f"--new={SLOT}", "--automation-mode", "--no-startup-check-updates",
                "--startup-script=" + str(startup))
        temp = {"TEMP": str(scratch), "TMP": str(scratch)}
        need(scope["operation"] == OPERATION and scope["originalParentPid"] == os.getpid()
             and type(scope["session"]) is int and scope["session"] > 0
             and authority["parentPid"] == os.getpid()
             and all(type(authority[key]) is type(scope[key]) and authority[key] == scope[key]
                     for key in ("operation", "reservation", "session")),
             "DECAM_START_ORIGINAL_PARENT")
        need(directory.is_absolute() and directory.drive.upper() == "O:"
             and directory.name == scope["reservation"] and str(directory) == launcher["cwd"]
             and ".." not in directory.parts, "DECAM_START_DIRECTORY")
        need(type(payload) is bytes and payload.startswith(b"#engine v8\n")
             and launcher["argv"] == list(argv) and launcher["tempEnvironment"] == temp
             and launcher["planSha256"] == PLAN_SHA and launcher["librarySha256"] == LIBRARY_SHA
             and launcher["reviewSha256"] == REVIEW_SHA and launcher["installedRuntimeSha256"] == PI_HASH,
             "DECAM_START_LAUNCHER")
        fragment_ref = dict(path=spectral.as_posix(), sha256=FRAGMENT_SHA, byteLength=len(fragment))
        need(type(fragment) is bytes and 0 < len(fragment) <= 1024**2
             and digest(fragment) == FRAGMENT_SHA
             and canon(launcher["profileFragment"]) == canon(fragment_ref), "DECAM_START_PROFILE_FRAGMENT")
        need(launcher["profileContractSha256"] == PROFILE_CONTRACT_SHA,
             "DECAM_START_PROFILE_CONTRACT")
        binding_bytes = canon(launcher)
        target = dict(action="START_NATIVE", operation=OPERATION, reservation=scope["reservation"],
                      session=scope["session"], slot=SLOT, bindingSha256=digest(binding_bytes),
                      entrySha256=digest(payload))
        need(canon(material["mandateTarget"]) == canon(target), "DECAM_START_TARGET")
        library, separator, entry = payload.rpartition(b"\nrunDecamDifferentialEntry(")
        need(separator and entry.endswith(b");\n"), "DECAM_START_ENTRY_POINT")
        need(digest(library.removeprefix(b"#engine v8\n")) == LIBRARY_SHA, "DECAM_START_LIBRARY_DIGEST")
        frozen = json.loads(entry.removesuffix(b");\n"))
        expected_scope = {key: scope[key] for key in ("operation", "reservation", "session", "request")}
        need(canon(frozen["plan"]["scope"]) == canon(expected_scope)
             and canon(frozen["authority"]) == canon(authority)
             and frozen["directory"] == directory.as_posix() + "/", "DECAM_START_ENTRY_SCOPE")
        def guard():
            need(canon(observe()) == canon(authority)
                 and check_custody(deepcopy(launcher["physicallyHeldMaterial"])) is True
                 and check_profile(deepcopy(frozen["profile"]), PROFILE_CONTRACT_SHA) is True
                 and check_storage(directory, scratch) is True,
                 "DECAM_START_LIVE_CUSTODY")

        def fence(expires=None):
            guard()
            need(self._scan() == () and (expires is None or time_ns() // 1_000_000 < expires),
                 "DECAM_START_LAST_FENCE")

        fence()
        need(directory.resolve(strict=True) == directory and not any(directory.iterdir()),
             "DECAM_START_DIRECTORY_NOT_EMPTY")
        need(self._check_image(PI, PI_HASH) is True, "DECAM_START_IMAGE")
        write_once(startup, payload)
        write_once(spectral, fragment)
        write_once(binding, binding_bytes)
        self._locks = self._open_locks(
            [dict(path=startup.as_posix(), sha256=target["entrySha256"], byteLength=len(payload)),
             fragment_ref,
             dict(path=binding.as_posix(), sha256=target["bindingSha256"], byteLength=len(binding_bytes))],
            guard=guard,
        )
        try:
            with (directory / "native-stdout.log").open("xb") as output, \
                    (directory / "native-stderr.log").open("xb") as errors:
                self._locks.verify()
                fence()
                permit = deepcopy(issue_start(dict(target)))
                need(type(permit) is dict and type(permit.get("expiresMs")) is int
                     and canon(permit) == canon(dict(target, expiresMs=permit["expiresMs"])),
                     "DECAM_START_PERMIT")
                expires = permit["expiresMs"]
                self._locks.verify()
                fence(expires)
                need(consume_start(dict(permit), dict(target)) is True, "DECAM_START_CONSUMPTION")
                fence(expires)
                need(assert_running(scope["reservation"]) is True, "DECAM_START_RUNNING_GATE")
                need(time_ns() // 1_000_000 < expires, "DECAM_START_LAST_FENCE")
                self._dispatched = True
                self._owner.launch(argv, cwd=directory, env=dict(os.environ, **temp), stdout=output, stderr=errors)
        finally:
            if not self._dispatched:
                self._locks.release()
                self._locks = None
        return target

    def release_original(self, confirm_exit):
        need(self._dispatched and self._locks is not None and confirm_exit(self._owner) is True,
             "DECAM_START_EXIT_UNPROVEN")
        self._locks.release()
        self._locks = None

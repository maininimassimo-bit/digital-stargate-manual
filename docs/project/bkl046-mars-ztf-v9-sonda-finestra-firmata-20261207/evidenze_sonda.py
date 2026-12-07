"""Read the orientation close evidence and retain an independent Windows process handle."""
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path

from chiudi_sonda import FRAME, FRAME_CAP, INTENT, PENDING, RECEIPT_CAP, digest, read_held, read_observation
from conferma import require, wire
from finestra_nativa import describe, owned_visible, user
from fonte_r4 import ProcessWitness, from_pairs, identity, kernel
from verifica import OPERATION


class ProcessBasicInformation(ct.Structure):
    _fields_ = [
        ("exit_status", w.LONG), ("peb", ct.c_void_p), ("affinity", ct.c_size_t),
        ("priority", w.LONG), ("pid", ct.c_size_t), ("parent", ct.c_size_t),
    ]


query = ct.WinDLL("ntdll").NtQueryInformationProcess
query.argtypes = (w.HANDLE, w.ULONG, ct.c_void_p, w.ULONG, ct.POINTER(w.ULONG))
query.restype = w.LONG
exit_code = kernel.GetExitCodeProcess
exit_code.argtypes = (w.HANDLE, ct.POINTER(w.DWORD))
exit_code.restype = w.BOOL


class OrientationEvidence:
    def __init__(self, *, work, admitted, claim, read_live, verify_image, script_sha256, max_arcsec, title, window_class):
        self.root = Path(work)
        self.root_pin = identity(self.root, directory=True)
        self.admitted, self.claim = dict(admitted), dict(claim)
        self.read_live, self.verify_image = read_live, verify_image
        self.script_sha256, self.max_arcsec = script_sha256, max_arcsec
        self.title, self.window_class = title, window_class
        self.witness = self.close_pin = self.intent_pin = None
        require(self.root.name == admitted["reservation"] and admitted["operation"] == OPERATION,
                "ZTF_PROBE_EVIDENCE_SCOPE")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.witness is not None:
            self.witness.close()
            self.witness = None

    def _guard(self):
        require(self.read_live() == self.admitted and identity(self.root, directory=True) == self.root_pin,
                "ZTF_PROBE_EVIDENCE_LIVE")

    def _read(self):
        self._guard()
        pending = read_held(self.root / PENDING, RECEIPT_CAP)
        row = json.loads(pending[0], object_pairs_hook=from_pairs)
        require(set(row) == {"schema", "request", "window"} and wire(row) == pending[0] and
                row["schema"] == "BKL046_ZTF_ORIENTATION_CLOSE_OBSERVATION_V1", "ZTF_PROBE_EVIDENCE_OBSERVATION")
        window = row["window"]
        original = {key: window[key] for key in ("pid", "creationFiletime", "session")}
        require(original["session"] == self.admitted["session"] and window["title"] == self.title and
                (self.window_class is None or window["windowClass"] == self.window_class), "ZTF_PROBE_EVIDENCE_WINDOW")
        raw, receipt_pin, scope = read_observation(self.root, self.admitted, original,
                                                   self.script_sha256, self.max_arcsec)
        frame = read_held(self.root / FRAME, FRAME_CAP)
        require(frame[0].startswith(bytes.fromhex("89504e470d0a1a0a")), "ZTF_PROBE_EVIDENCE_PNG")
        request = dict(action="CLOSE_ORIENTATION_PROBE", operation=OPERATION, reservation=scope["reservation"],
                       request=scope["request"], hwnd=window["hwnd"], **original, observationSha256=digest(raw),
                       screenshotSha256=digest(frame[0]), windowSha256=digest(wire(window)), scriptSha256=self.script_sha256,
                       claimSha256=self.claim["claimSha256"])
        require(row["request"] == request, "ZTF_PROBE_EVIDENCE_REQUEST")
        self._guard()
        return request, window, (pending, frame, receipt_pin)

    def read_close(self):
        request, window, pin = self._read()
        if self.witness is None:
            self.witness = ProcessWitness(request["pid"], int(request["creationFiletime"]), request["session"])
        witness = self.witness
        require((witness.pid, str(witness.creation), witness.session) ==
                (request["pid"], request["creationFiletime"], request["session"]), "ZTF_PROBE_EVIDENCE_PID")
        witness.check()
        info = ProcessBasicInformation()
        require(query(witness.handle, 0, ct.byref(info), ct.sizeof(info), None) == 0 and
                info.pid == witness.pid and info.parent == self.admitted["originalParentPid"] and
                self.verify_image(witness) is True, "ZTF_PROBE_EVIDENCE_PARENT")
        observed = describe(request["hwnd"], witness.pid)
        require(window == dict(observed, pid=witness.pid, creationFiletime=str(witness.creation), session=witness.session) and
                owned_visible(witness.pid) == [request["hwnd"]], "ZTF_PROBE_EVIDENCE_WINDOW")
        witness.check()
        require(self._read()[2] == pin and (self.close_pin is None or pin == self.close_pin),
                "ZTF_PROBE_EVIDENCE_DRIFT")
        self.close_pin = pin
        return request

    def read_release(self):
        request, window, pin = self._read()
        witness = self.witness
        require(witness is not None and pin == self.close_pin, "ZTF_PROBE_EVIDENCE_CLOSE_REQUIRED")
        intent = read_held(self.root / INTENT, RECEIPT_CAP)
        require(intent[0] == wire(dict(schema="BKL046_ZTF_ORIENTATION_CLOSE_INTENT_V1", request=request,
                                      window=window)) and (self.intent_pin is None or intent == self.intent_pin),
                "ZTF_PROBE_EVIDENCE_INTENT")
        code = w.DWORD()
        times = [w.FILETIME() for _ in range(4)]
        require(kernel.WaitForSingleObject(witness.handle, 0) == 0 and
                exit_code(witness.handle, ct.byref(code)) and code.value == 0 and
                kernel.GetProcessTimes(witness.handle, *(ct.byref(item) for item in times)) and
                ((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime) == witness.creation and
                not user.IsWindow(request["hwnd"]) and not owned_visible(witness.pid),
                "ZTF_PROBE_EVIDENCE_EXIT")
        require(self._read()[2] == pin and read_held(self.root / INTENT, RECEIPT_CAP) == intent,
                "ZTF_PROBE_EVIDENCE_DRIFT")
        self.intent_pin = intent
        return dict(request, exitCode=0, windowGone=True, originalHandleVerified=True)

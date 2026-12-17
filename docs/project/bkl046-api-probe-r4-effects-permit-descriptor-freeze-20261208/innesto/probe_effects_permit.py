"""One-operation effects release owned by the original probe parent."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import threading

from .probe_effects_file import FINAL, publish

GATE = r"""
(function() {
   var cfg=__PERMIT__, timer=new ElapsedTime, last=0, wall=Date.now();
   function check() {
      var now=Date.now(), elapsed=timer.value;
      if (!isFinite(now) || now<wall || !isFinite(elapsed) || elapsed<last ||
          elapsed>=cfg.wait || now>=cfg.deadline || File.exists(cfg.root+'/cancel.json'))
         throw Error('CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED');
      wall=now;last=elapsed;
   }
   var path=cfg.root+'/'+cfg.leaf, permit;
   for (;;) {
      check();
      if (File.exists(path)) {
         var attempt=new File;
         try {
            attempt.openForReading(path);
            permit=attempt;
            break;
         } catch(openError) {
            // Close this exact owner once even if opening threw. Any close
            // failure escapes immediately and leaves the probe on hold.
            attempt.close();
         }
      }
      System.msleep(25);
   }
   try {
      check();
      if (permit.size!==32)
         throw Error('CAL_API_EFFECTS_PERMIT_SIZE');
      var raw=permit.read(15,32);
      if (raw.length!==32 || permit.size!==32 ||
          new CryptographicHash(256).hash(raw).toHex()!==cfg.sha256)
         throw Error('CAL_API_EFFECTS_PERMIT_PIN');
   } finally {
      permit.close();
   }
   check();
})();
"""


def need(condition, reason):
    if not condition:
        raise ValueError("API_PROBE_EFFECTS_" + reason)


class EffectsPermit:
    def __init__(self, render, root, scope):
        self._render = render
        self._root = Path(root)
        self._scope = dict(scope)
        self._actor = threading.current_thread()
        self._token = None
        self._pin = None
        self._attempted = False
        self._published = False

    def render(self, sources, scope, root, *, deadline_epoch_milliseconds, maximum_seconds):
        need(threading.current_thread() is self._actor and self._token is None and
             not self._attempted and scope == self._scope and Path(root) == self._root, "RENDER_SCOPE")
        original = self._render(sources, scope, root, deadline_epoch_milliseconds=deadline_epoch_milliseconds,
                                maximum_seconds=maximum_seconds)
        marker = b"(function(){try {\r\n"
        need(original.count(marker) == 1, "EXACT_PROLOGUE")
        token = secrets.token_bytes(32)
        config = json.dumps(dict(root=root, leaf=FINAL, deadline=deadline_epoch_milliseconds,
                                 wait=min(maximum_seconds, 30), sha256=sha256(token).hexdigest()),
                            separators=(",", ":"), ensure_ascii=True)
        guard = GATE.replace("__PERMIT__", config).replace("\n", "\r\n").encode("ascii")
        entry = original.replace(marker, marker + guard, 1)
        self._token = token
        self._pin = dict(path=(self._root / "entry.js").as_posix(), byteLength=len(entry),
                         sha256=sha256(entry).hexdigest())
        return entry

    def grant(self, session, process, custody):
        need(threading.current_thread() is self._actor and not self._attempted, "SINGLE_ATTEMPT")
        self._attempted = True
        token, self._token = self._token, None
        need(token is not None, "MISSING_PREPARED_TOKEN")
        held = session.held
        identity = session.native_identity

        def verify():
            need(session.state == "START_CONSUMED" and session.process is process and
                 session.held is held and held._process is process and session.native_identity == identity and
                 held.identity() == identity and session.preparation["entryPin"] == self._pin and
                 session.preparation["work"] == self._root.as_posix(), "ORIGINAL_PROCESS_OR_ENTRY")
            status = held.observe()
            need(status["identityTrusted"] is True and status["processObservation"] == "HELD_RUNNING",
                 "ORIGINAL_PROCESS_NOT_LIVE")
            session._guard("NATIVE_EFFECTS_PERMIT")
            custody.verify_after_capture(process)
            return True

        publish(self._root, token, verify)
        self._published = True

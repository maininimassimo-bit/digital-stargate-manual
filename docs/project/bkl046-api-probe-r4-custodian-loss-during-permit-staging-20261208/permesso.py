"""Render an offline candidate that waits for a one-use release before any source body."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parent
BASELINE = "dc9ffa78836edb9db1ae89bb1f66dd6898ca6127e4c7adc44c248b30bb1655a9"
LEAF = "native-effects-permit.bin"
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


def require(condition, label):
    if not condition:
        raise ValueError(label)


def entry(sources, binding, workspace, *, deadline_ms, maximum_seconds, wait_seconds):
    require(type(wait_seconds) is int and 0 < wait_seconds <= min(maximum_seconds, 30), "PERMIT_WAIT")
    baseline = (ROOT / "fonti" / "probe_entry.py").read_bytes()
    require(sha256(baseline).hexdigest() == BASELINE, "BASELINE")
    namespace = {"__name__": "frozen_probe_entry_builder"}
    exec(compile(baseline, "probe_entry.py", "exec"), namespace)
    original = namespace["render_entry"](sources, binding, workspace, deadline_epoch_milliseconds=deadline_ms,
                                         maximum_seconds=maximum_seconds)
    # This point is inside the original diagnostic handler and before any supplied JavaScript source.
    split = b"(function(){try {\r\n"
    require(original.count(split) == 1, "EXACT_PROLOGUE")
    token = secrets.token_bytes(32)
    config = json.dumps(dict(root=workspace, leaf=LEAF, deadline=deadline_ms, wait=wait_seconds,
                             sha256=sha256(token).hexdigest()), separators=(",", ":"), ensure_ascii=True)
    guard = GATE.replace("__PERMIT__", config).replace("\n", "\r\n").encode("ascii")
    return original.replace(split, split + guard, 1), token


def publish(workspace, token, verify_original):
    """Lab publisher. Caller supplies the actual bound, original-process recheck in an integration."""
    workspace = Path(workspace)
    require(os.name == "nt" and workspace.is_absolute() and workspace.resolve(strict=True) == workspace and
            workspace.is_dir() and type(token) is bytes and len(token) == 32, "PERMIT_PUBLICATION_SCOPE")
    target = workspace / LEAF
    temporary = workspace / (".effects-permit-" + secrets.token_hex(16) + ".pending")
    require(not target.exists() and verify_original() is True, "PERMIT_ORIGINAL_PRECHECK")
    # Keep the stage file private to the operation directory. No replace of an existing permit.
    file = temporary.open("xb")
    try:
        with file:
            require(file.write(token) == len(token), "PERMIT_PARTIAL_WRITE")
            file.flush()
            os.fsync(file.fileno())
        require(verify_original() is True, "PERMIT_ORIGINAL_POSTCHECK")
        os.rename(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)

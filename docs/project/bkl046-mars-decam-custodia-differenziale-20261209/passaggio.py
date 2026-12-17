"""Retain both paths while handing the independently verified XISF to MGC."""
from copy import deepcopy
from pathlib import Path
import re
from types import MappingProxyType

from custodia import NativeReadLocks, file_identity
from verifica_xisf import input_pin, verify

HEX = re.compile("[0-9a-f]{64}")
FIELDS = {"operation","request","reservation","session","field","invocation",
          "inputFitsSha256","xisfSha256"}


class HeldDecamModelInput:
    def __init__(self, *, scope, source, product, identities, assert_admission):
        if type(scope) is not dict or set(scope) not in (FIELDS, FIELDS | {"arm"}):
            raise ValueError("MGC_HANDOFF_SCOPE")
        arm = scope.get("arm")
        if (not isinstance(scope["field"], str)
                or ("arm" in scope and not isinstance(arm, str))
                or not isinstance(scope["inputFitsSha256"], str)
                or input_pin(scope["field"], arm) != scope["inputFitsSha256"]
                or type(scope["xisfSha256"]) is not str or not HEX.fullmatch(scope["xisfSha256"])
                or type(scope["session"]) is not int or scope["session"] < 1
                or any(type(scope[name]) is not str or not 1<=len(scope[name])<=200
                       for name in ("operation","request","reservation","invocation"))):
            raise ValueError("MGC_HANDOFF_SCOPE")
        scope = dict(scope)
        self.scope = MappingProxyType(scope)
        self.paths = (Path(source),Path(product))
        self.identities = identities
        self.assert_admission = assert_admission
        self.phase = "preparing"
        if (any(not path.is_absolute() for path in self.paths)
                or [p.suffix.lower() for p in self.paths]!=[".fits",".xisf"]
                or type(identities) is not tuple or len(identities)!=2
                or any(type(row) is not tuple or len(row)!=5
                       or any(type(v) is not int for v in row) for row in identities)
                or identities[0][:2]==identities[1][:2]
                or not 0<identities[0][-1]<=40*1024**2
                or not 0<identities[1][-1]<=80*1024**2):
            raise ValueError("MGC_HANDOFF_PATHS")
        self.locks = NativeReadLocks(
            [dict(path=p.as_posix(),sha256=scope[key],byteLength=i[-1])
             for p,i,key in zip(self.paths,identities,("inputFitsSha256","xisfSha256"))],
            guard=self.verify_paths, progress_guard=self.require_admission)
        try:
            self.proof = MappingProxyType(verify(
                scope["field"], self.paths[0].read_bytes(), self.paths[1].read_bytes(),
                scope["xisfSha256"], arm=arm))
            self.locks.verify()
        except BaseException:
            self.locks.release()  # No dispatch has been attempted.
            raise
        self.phase = "verified"

    def require_admission(self):
        if self.assert_admission(self.scope) is not True:
            raise ValueError("MGC_HANDOFF_ADMISSION")

    def verify_paths(self):
        self.require_admission()
        if tuple(map(file_identity,self.paths)) != self.identities:
            raise ValueError("MGC_HANDOFF_PATH_DRIFT")

    def dispatch(self, invoke):
        """Invoke once. Exceptions retain files until the parent proves child exit."""
        if self.phase != "verified":
            raise ValueError("MGC_HANDOFF_ALREADY_ATTEMPTED")
        self.locks.verify()
        self.phase = "retained"
        result = invoke(self.paths[1],dict(self.scope),dict(self.proof))
        if (type(result) is not dict or result.get("scope") != self.scope
                or result.get("inputReadComplete") is not True
                or type(result.get("startOrdinal")) is not int
                or type(result.get("endOrdinal")) is not int
                or not 0<=result["startOrdinal"]<result["endOrdinal"]):
            raise ValueError("MGC_HANDOFF_RESULT")
        self.locks.verify()
        self.phase = "complete-held"
        return deepcopy(result)

    def close_without_dispatch(self):
        if self.phase != "verified":
            raise ValueError("MGC_HANDOFF_EXIT_REQUIRED")
        self.locks.release()
        self.phase = "closed"

    def close_after_verified_exit(self, confirm_exit):
        if self.phase not in ("retained","complete-held") or confirm_exit(self.scope) is not True:
            raise ValueError("MGC_HANDOFF_EXIT_REQUIRED")
        self.locks.release()
        self.phase = "closed"

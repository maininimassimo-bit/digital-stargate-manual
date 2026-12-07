"""Hold the science inputs from preflight to the verified exit of the bound child."""
from hashlib import sha256
import msvcrt
import os
from pathlib import Path
import re
from threading import Lock


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


class HeldInputs:
    def __init__(self, rows, *, safe_path, api, live):
        self._rows = tuple(dict(row) for row in rows)
        need(len(self._rows)==8 and all(set(row)=={"path","bytes","sha256"} and
            type(row["bytes"]) is int and 0<row["bytes"] and
            re.fullmatch(r"[a-f0-9]{64}",row["sha256"]) for row in self._rows), "ZTF_INPUT_PIN")
        need(len({row["path"].casefold() for row in self._rows})==8, "ZTF_INPUT_ALIAS")
        self._safe,self._api,self._live=safe_path,api,live
        self._state="NEW"
        self._held=[]
        self._witness=None
        self._read_lock=Lock()

    def _guard(self):
        need(self._live() is True,"ZTF_INPUT_ADMISSION")

    def _open(self,path):
        need(self._safe(path)==path,"ZTF_INPUT_PATH")
        handle=self._api.open(path)
        try:
            fd=msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
        except BaseException:
            self._api.close(handle)
            raise
        try:
            return os.fdopen(fd,"rb")
        except BaseException:
            os.close(fd)
            raise

    def acquire(self):
        need(self._state=="NEW","ZTF_INPUT_ACQUIRE_ORDER")
        self._state="ACQUIRING"
        try:
            identities=set()
            for row in self._rows:
                self._guard()
                path=Path(row["path"])
                stream=self._open(path)
                self._held.append((path,stream,None))
                handle=msvcrt.get_osfhandle(stream.fileno())
                original=self._api.info(handle)
                need(original[:3] not in identities,"ZTF_INPUT_ALIAS")
                identities.add(original[:3])
                self._held[-1]=(path,stream,original)
                length=(original[3]<<32)|original[4]
                need(length==row["bytes"],"ZTF_INPUT_LENGTH")
                count=0
                digest=sha256()
                while data:=stream.read(8*1024**2):
                    count+=len(data)
                    digest.update(data)
                    self._guard()
                need(count==length and digest.hexdigest()==row["sha256"] and self._api.info(handle)==original,
                     "ZTF_INPUT_HASH_OR_IDENTITY")
            self._state="HELD"
            self.verify()
        except BaseException:
            self._close()
            raise

    def verify(self):
        need(self._state in {"HELD","BOUND"},"ZTF_INPUT_NOT_HELD")
        self._guard()
        if self._witness is not None:
            self._witness.check()
        for path,stream,expected in self._held:
            handle=msvcrt.get_osfhandle(stream.fileno())
            need(self._api.info(handle)==expected and self._safe(path)==path,"ZTF_INPUT_IDENTITY")
            probe=self._api.open(path)
            try:
                need(self._api.info(probe)==expected,"ZTF_INPUT_PATH_DRIFT")
            finally:
                self._api.close(probe)
        self._guard()

    def check_matching(self,path,pin):
        self._guard()
        need(self._state in {"HELD","BOUND"},"ZTF_INPUT_NOT_HELD")
        for row,(fixed,stream,expected) in zip(self._rows,self._held,strict=True):
            if row["path"]==path and row["sha256"]==pin:
                handle=msvcrt.get_osfhandle(stream.fileno())
                need(self._api.info(handle)==expected and self._safe(fixed)==fixed,"ZTF_INPUT_IDENTITY")
                probe=self._api.open(fixed)
                try:
                    need(self._api.info(probe)==expected,"ZTF_INPUT_PATH_DRIFT")
                finally:
                    self._api.close(probe)
                if self._witness is not None:
                    self._witness.check()
                self._guard()
                return True
        raise ValueError("ZTF_INPUT_NOT_PINNED")

    def read_matching(self,path,pin,cap):
        with self._read_lock:
            self.check_matching(path,pin)
            for row,(_,stream,_) in zip(self._rows,self._held,strict=True):
                if row["path"]==path:
                    need(type(cap) is int and 0<row["bytes"]<=cap,"ZTF_INPUT_READ_SIZE")
                    count=row["bytes"]
                    stream.seek(0)
                    raw=stream.read(count+1)
                    need(len(raw)==count and sha256(raw).hexdigest()==pin and self.check_matching(path,pin),
                         "ZTF_INPUT_REREAD_PIN")
                    return raw
        raise ValueError("ZTF_INPUT_NOT_PINNED")


    def bind_original(self,witness):
        need(self._state=="HELD","ZTF_INPUT_BIND_ORDER")
        # Mark the binding before checking. A failed check after spawn must keep the original file handles.
        self._state="BOUND"
        self._witness=witness
        self.verify()

    def release_after_exit(self,witness,verify_exit):
        need(self._state=="BOUND" and witness is self._witness and verify_exit(witness) is True,
             "ZTF_INPUT_EXIT_UNPROVEN")
        self._close()

    def abandon_before_launch(self):
        need(self._state in {"NEW","HELD"},"ZTF_INPUT_ABANDON_ORDER")
        self._close()

    def _close(self):
        self._state="CLOSED"
        for _,stream,_ in reversed(self._held):
            stream.close()
        self._held.clear()

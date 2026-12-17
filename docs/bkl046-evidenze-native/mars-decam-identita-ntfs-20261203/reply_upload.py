"""Receive and publish bounded metadata from the original client over NTFS."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import monotonic

from spfc_pipe import SpfcDuplex, canonical

class PublishingDuplex(SpfcDuplex):
    def __init__(self, listener, original_peer, *, directory, **arguments):
        super().__init__(listener,original_peer,**arguments)
        self._directory=Path(directory)
        self._published={}

    def publish_reply(self,slot,deadline,assert_directory):
        field=slot["field"]
        if self._fenced or field in self._published or field not in self._spfc:
            raise ValueError("DECAM_REPLY_PUBLICATION_ORDER")
        self._fenced=True
        sequence={"Orion":1,"M20":2}[field]

        def take():
            remaining=min(deadline-monotonic(),self._seconds)
            if remaining<=0:
                raise ValueError("DECAM_REPLY_PUBLICATION_DEADLINE")
            self._peer.check_spfc(self._connection,field)
            if not self._connection.poll(remaining):
                raise ValueError("DECAM_REPLY_PUBLICATION_DEADLINE")
            return self._connection.recv_bytes(4096)

        header=take()
        info=json.loads(header)
        size=info.get("byteLength")
        digest=info.get("replySha256")
        expected=dict(slot,sequence=sequence,nonce=self._nonce,descriptorSha256=self._descriptor,
                      schema="BKL046_DECAM_REPLY_UPLOAD_V1",byteLength=size,replySha256=digest)
        if (type(size) is not int or not 1<=size<=65536 or not isinstance(digest,str) or
                re.fullmatch("[0-9a-f]{64}",digest) is None or header!=canonical(expected)):
            raise ValueError("DECAM_REPLY_PUBLICATION_HEADER")
        chunks=bytearray()
        while len(chunks)<size:
            part=take()
            if not part or len(part)>size-len(chunks):
                raise ValueError("DECAM_REPLY_PUBLICATION_LENGTH")
            chunks.extend(part)
        raw=bytes(chunks)
        if not raw.isascii() or sha256(raw).hexdigest()!=digest:
            raise ValueError("DECAM_REPLY_PUBLICATION_DIGEST")
        body=json.loads(raw,object_pairs_hook=unique,parse_constant=reject_constant)
        if (not isinstance(body,dict) or body.get("schema")!="BKL046_DECAM_STAGE_REPLY_V1" or
                type(body.get("sequence")) is not int or body["sequence"]!=sequence or
                body.get("scope")!=dict(slot) or body.get("nonce")!=self._nonce or
                body.get("descriptorSha256")!=self._descriptor):
            raise ValueError("DECAM_REPLY_PUBLICATION_BINDING")
        temporary=self._directory/f"stage-{sequence}-reply.incoming"
        target=self._directory/f"stage-{sequence}-reply.json"
        assert_directory()
        self._peer.check_spfc(self._connection,field)
        with temporary.open("xb") as stream:
            try:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
                assert_directory()
                self._peer.check_spfc(self._connection,field)
                os.link(temporary,target)
            finally:
                # The exclusive open above established this attempt's staging file.
                stream.close()
                temporary.unlink()
        assert_directory()
        self._peer.check_spfc(self._connection,field)
        ack=canonical(dict(schema="BKL046_DECAM_REPLY_PUBLISHED_V1",sequence=sequence,replySha256=digest))
        self._connection.send_bytes(f"{len(ack):04x}".encode("ascii")+ack)
        self._published[field]=digest
        self._fenced=False
        return True

    def authenticate(self,slot,raw):
        if self._published.get(slot["field"])!=sha256(raw).hexdigest():
            self._fenced=True
            raise ValueError("DECAM_REPLY_PUBLICATION_READBACK")
        if super().authenticate(slot,raw) is not True:
            return False
        if self._artifact_inventory is not None:
            try:
                self._artifact_inventory.register_final(slot,json.loads(raw)["artifacts"])
            except BaseException:
                self._fenced=True
                raise
        return True

def unique(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):
        raise ValueError("DECAM_REPLY_PUBLICATION_DUPLICATE_KEY")
    return result

def reject_constant(_):
    raise ValueError("DECAM_REPLY_PUBLICATION_NONFINITE")

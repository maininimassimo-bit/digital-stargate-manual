"""Bind a genuine interactive observation channel to a fixture SCM peer."""
from base64 import b64decode, b64encode
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess

from canale_osservatore_sonda import serve_observer
from conferma import require
from consegna_fixture import NONCE, PIN, replica_root, write_once
from emittente_fixture_scm import LOGON, endpoint, service_sid
from firma_osservatore import bind_observer_signing
from fonte_r4 import ProcessWitness, from_pairs, identity, open_record, record_identity
from identita_emittente import _configuration, _opened, _status
from ingresso_padre import local_facts
from osserva_permesso import bind_live_probe_observer
from pipe_locale import LocalPipe
from sicurezza_canale_sonda import endpoint_attributes
from vault_dpapi import NODE, NODE_PIN, primitives

GENERATOR = ("const c=require('node:crypto');const k=c.generateKeyPairSync('ed25519');"
             "console.log(JSON.stringify({pub:k.publicKey.export({format:'der',type:'spki'}).toString('base64'),"
             "pri:k.privateKey.export({format:'der',type:'pkcs8'}).toString('base64')}));")


def parse_peer(row, nonce):
    require(type(row) is dict and row.keys() == {"nonce", "imageSha256", "issuer"} and
            row["nonce"] == nonce and type(row["imageSha256"]) is str and PIN.fullmatch(row["imageSha256"]),
            "ZTF_QT_OBSERVER_PEER_FRAME")
    issuer = row["issuer"]
    require(type(issuer) is dict and issuer.keys() == {"pid", "creation", "session"} and
            type(issuer["pid"]) is int and issuer["pid"] > 0 and
            type(issuer["creation"]) is int and issuer["creation"] > 0 and
            type(issuer["session"]) is int and issuer["session"] == 0, "ZTF_QT_OBSERVER_PEER_IDENTITY")
    return issuer


@contextmanager
def listener(nonce, logon_sid):
    require(type(nonce) is str and NONCE.fullmatch(nonce) and LOGON.fullmatch(logon_sid) and
            local_facts()["session"] > 0, "ZTF_QT_OBSERVER_LISTENER_SCOPE")
    address = endpoint(nonce, "observer")
    sid = service_sid("DSGZtfR3Op" + nonce)
    with endpoint_attributes(logon_sid=logon_sid, service_sid=sid, service_is_server=False) as attrs:
        with LocalPipe(address, attrs) as pipe:
            pipe.begin_accept()
            yield pipe


def generate_key(path):
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    expected = identity(NODE)
    with open_record(NODE) as held:
        require(record_identity(os.fstat(held.fileno())) == expected and
                file_digest(held, "sha256").hexdigest() == NODE_PIN and identity(NODE) == expected,
                "ZTF_QT_OBSERVER_NODE_PIN")
        material = subprocess.run([str(NODE), "-e", GENERATOR], input=b"", capture_output=True,
                                  check=True, timeout=15, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    require(not material.stderr, "ZTF_QT_OBSERVER_KEYGEN")
    key = json.loads(material.stdout, object_pairs_hook=from_pairs)
    require(type(key) is dict and key.keys() == {"pub", "pri"}, "ZTF_QT_OBSERVER_KEY_FORMAT")
    public = b64decode(key.pop("pub"), validate=True)
    secret = bytearray(b64decode(key.pop("pri"), validate=True))
    crypt, _, _ = primitives()
    try:
        protected = bytes(crypt(secret, True))
        blob_pin = write_once(path, identity(path.parent, directory=True), protected)
    finally:
        secret[:] = bytes(len(secret))
    return public, blob_pin


def run_observer(nonce, *, work, logon_sid, authority, admitted, claim, evidence, start_request,
                 report_ready, read_peer):
    root = replica_root(nonce)
    private = root / "observer-vault"
    require(work == root and root.resolve(strict=True) == root and private.resolve(strict=True) == private and
            admitted["session"] == local_facts()["session"] > 0 and authority.read() == admitted,
            "ZTF_QT_OBSERVER_ATTEMPT")
    blob = private / "observer-fixture.dpapi"
    public, blob_pin = generate_key(blob)
    public_pin = sha256(public).hexdigest()
    calls = 0
    name = "DSGZtfR3Op" + nonce
    with bind_observer_signing(path=blob, blob_sha256=blob_pin, public_der=public, public_sha256=public_pin,
            admitted=admitted, claim=claim, read_live=authority.read) as signer, listener(nonce, logon_sid) as pipe:
        report_ready(dict(publicKey=b64encode(public).decode("ascii"), sha256=public_pin))
        peer = read_peer()
        fields = parse_peer(peer, nonce)
        issuer = ProcessWitness(**fields)
        try:
            def sign(body):
                nonlocal calls
                signed = signer(body)
                calls += 1
                return signed

            with _opened(name) as handle:
                def check():
                    _configuration(handle, name, peer["imageSha256"])
                    current = _status(handle)
                    issuer.check()
                    require(current.state == 4 and current.pid == issuer.pid and authority.read() == admitted,
                            "ZTF_QT_OBSERVER_SERVICE_DRIFT")
                    return True

                check()
                observe = bind_live_probe_observer(evidence=evidence, read_start=lambda: start_request, sign=sign)
                serve_observer(pipe, issuer=issuer, check=check, observe=observe, seconds=60)
        finally:
            issuer.close()
    return dict(signedEvidence=calls, nonce=nonce, reservation=admitted["reservation"])

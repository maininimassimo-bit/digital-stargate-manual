"""Bind a single protected request to the observer and the DPAPI vault."""
from threading import Lock

from conferma import require
from osservazione import bind_observation
from vault_dpapi import bind_service_vault, validate_body

R4_KEYS=("operation","reservation","session","activeSha256","originalSha256","originalParentPid")


def _bind_transaction(*, scope, observer_public, observer_sha256, operator_public,
                      read_live, request_observation, make_vault):
    require(callable(read_live) and callable(request_observation) and callable(make_vault),
            "ZTF_VAULT_TRANSACTION_CONFIG")
    scope=dict(scope)
    pending=None
    issued=[]
    failed=False
    lock=Lock()

    def compare_live():
        actual=read_live()
        require(all(actual.get(key)==scope[key] for key in R4_KEYS),"ZTF_VAULT_TRANSACTION_ADMISSION")

    def read_authorized():
        require(pending is not None,"ZTF_VAULT_TRANSACTION_PENDING")
        return pending()

    vault=make_vault(read_authorized)
    compare_live()

    def sign(raw):
        nonlocal pending,failed
        require(lock.acquire(blocking=False),"ZTF_VAULT_TRANSACTION_BUSY")
        try:
            require(not failed,"ZTF_VAULT_TRANSACTION_FENCED")
            body=validate_body(raw)
            action=body["action"]
            require(len(issued)<2 and action==("START_NATIVE","CLOSE_NATURAL")[len(issued)] and
                    all(body[key]==scope[key] for key in ("operation","reservation","session",
                                                         "sessionNonce","operatorGrantSha256")),
                    "ZTF_VAULT_TRANSACTION_SCOPE")
            compare_live()
            packet=request_observation(bytes(raw))
            compare_live()
            require(type(packet) is bytes and 0<len(packet)<=8192,"ZTF_VAULT_TRANSACTION_OBSERVATION")
            pending=bind_observation(scope=scope,observer_public=observer_public,observer_sha256=observer_sha256,
                operator_public=operator_public,read_live=read_live,read_packet=lambda:packet,expected_action=action)
            signature=vault(raw)
            compare_live()
            require(type(signature) is bytes and len(signature)==64,"ZTF_VAULT_TRANSACTION_SIGNATURE")
            issued.append(action)
            return signature
        except BaseException:
            failed=True
            raise
        finally:
            pending=None
            lock.release()
    return sign


def bind_protected_signer(*, scope, observer_public, observer_sha256, operator_public,
                          read_live, request_observation, read_sealed, blob_sha256):
    def make_vault(read_authorized):
        return bind_service_vault(read_sealed=read_sealed,blob_sha256=blob_sha256,
            operator_public=operator_public,read_authorized=read_authorized)

    return _bind_transaction(scope=scope,observer_public=observer_public,observer_sha256=observer_sha256,
        operator_public=operator_public,read_live=read_live,request_observation=request_observation,
        make_vault=make_vault)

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

def serve_scientific_signer(*,authority,claim,protected_scope,observer,observer_public,observer_sha256,
                            operator_public,blob_sha256,read_sealed,issuer_process,configuration,
                            prepared_start,read_transcript,observe_original,observe_window,invocation,
                            service_sid,observer_sid,client_sid,observer_ready,permit_ready,run_seconds):
    """Connect the admitted parent's permit channel to the protected observation and vault."""
    from time import monotonic

    from autorita_delegata import DelegatedAuthority
    from pipe_firmatario import serve_production_permits
    from pipe_osservatore import open_production_observation_channel

    require(0<run_seconds<=3600,"ZTF_VAULT_TRANSACTION_DEADLINE")
    deadline=monotonic()+run_seconds
    admitted=authority.read()
    require(all(protected_scope.get(key)==admitted[key] for key in R4_KEYS) and
            protected_scope.get("sessionNonce")==claim["sessionNonce"],"ZTF_VAULT_TRANSACTION_ADMISSION")
    with open_production_observation_channel(authority=authority,claim=claim,observer=observer,
            service_sid=service_sid,observer_sid=observer_sid,ready=observer_ready,
            run_seconds=deadline-monotonic()) as observations:
        sign=bind_protected_signer(scope=protected_scope,observer_public=observer_public,observer_sha256=observer_sha256,
            operator_public=operator_public,read_live=authority.read,request_observation=observations.request,
            read_sealed=read_sealed,blob_sha256=blob_sha256)
        issuer=DelegatedAuthority(issuer_process,configuration,read_live=authority.read,original_window=observe_window,
            verify_exit=None,fetch_packet=None,invocation=invocation,vault_sign=sign)
        require(issuer.join_claim(admitted["reservation"],claim) is True and
                issuer.bind_prepared_start(prepared_start) is True and
                issuer.bind_terminal_source(read_transcript,observe_original) is True,"ZTF_VAULT_TRANSACTION_BIND")
        exchanges=serve_production_permits(authority=authority,claim=claim,service_sid=service_sid,client_sid=client_sid,
            emit=issuer.issue,ready=permit_ready,run_seconds=deadline-monotonic())
        require(issuer.shutdown() is True,"ZTF_VAULT_TRANSACTION_SHUTDOWN")
        return exchanges

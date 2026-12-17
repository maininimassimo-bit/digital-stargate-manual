"""Run an independent observer with the sealed key for its attested public role."""
from firma_osservatore import bind_observer_signing
from osservatore_operativo import observe_attempt


def observe_with_vault(*, authority, admitted, claim, work, nonce, live_token, configuration,
                       profile_directory, parameters, observer_public, observer_sha256, blob, blob_sha256,
                       image_sha256, logon_sid, service_sid, verify_custody, ready):
    with bind_observer_signing(path=blob,blob_sha256=blob_sha256,public_der=observer_public,
                              public_sha256=observer_sha256,admitted=admitted,claim=claim,
                              read_live=authority.read) as sign:
        return observe_attempt(authority=authority,admitted=admitted,claim=claim,work=work,nonce=nonce,
            live_token=live_token,configuration=configuration,profile_directory=profile_directory,
            parameters=parameters,observer_public=observer_public,observer_sha256=observer_sha256,
            sign=sign,image_sha256=image_sha256,logon_sid=logon_sid,service_sid=service_sid,
            verify_custody=verify_custody,ready=ready)

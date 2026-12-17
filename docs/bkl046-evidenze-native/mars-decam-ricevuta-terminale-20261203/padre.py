"""Compose the already-admitted DECam parent on its original connection."""
from hashlib import sha256

from accettazione_padre import ParentAcceptance
from custodia_output import HeldArtifacts
from identita_artefatti import ArtifactIdentityLedger
from profilo_padre import ProfilePipe
from reply_upload import PublishingDuplex
from sequenza import DecamSequence
from trasporto import DecamMailbox
from terminale import TerminalEvidence

def require(value,error):
    if not value:
        raise ValueError(error)

class OriginalConnection:
    """Hand the connection already used for profile approval to the science protocol."""
    def __init__(self,connection):
        self._wire=connection
        self._consumed=False

    def accept(self,seconds):
        require(not self._consumed and 0<seconds<=5,"DECAM_PARENT_PIPE_REPLAY")
        self._consumed=True
        return self._wire

class AdmittedDecamParent:
    def __init__(self,connection,peer,*,directory,scope,invocations,nonce,descriptor_sha256,settings,
                 settings_sha256,gaia_sha256,fragment_sha256,factory,csv,curve,verify_product,safe_path,api,
                 assert_live,assert_profile_custody):
        self._scope=dict(scope)
        self._slots=dict(invocations)
        self._guard=assert_live
        self._attempted=False
        require(set(self._slots)=={"Orion","M20"} and len(set(self._slots.values()))==2,
                "DECAM_PARENT_SLOTS")
        require(settings_sha256==sha256(settings).hexdigest(),"DECAM_PARENT_SETTINGS")
        self._profile=ProfilePipe(connection,peer,directory=directory,scope=self._scope,settings=settings,
                    settings_sha256=settings_sha256,gaia_sha256=gaia_sha256,fragment_sha256=fragment_sha256,
                    descriptor_sha256=descriptor_sha256,nonce=nonce,factory=factory,csv=csv,curve=curve,
                    assert_custody=assert_profile_custody)
        inventory=ArtifactIdentityLedger(directory,scope=self._scope,invocations=self._slots,assert_live=assert_live)
        self._custody=HeldArtifacts(directory,scope=self._scope,invocations=self._slots,safe_path=safe_path,api=api,
                                    assert_live=assert_live,attested_identity=inventory.read_identity)
        self._duplex=PublishingDuplex(OriginalConnection(connection),peer,directory=directory,custody=self._custody,
                      verify_product=verify_product,nonce=nonce,descriptor_sha256=descriptor_sha256,
                      artifact_inventory=inventory)
        self._terminal=TerminalEvidence(directory,self._scope,self._slots,nonce,descriptor_sha256,
                      assert_live=assert_live,assert_stage=self._custody.verify_stage)
        self._acceptance=ParentAcceptance(scope=self._scope,nonce=nonce,descriptor_sha256=descriptor_sha256,
                      slots=self._slots,authenticate=self._duplex.authenticate,publish=self._duplex.publish_acceptance)
        self._mailbox=DecamMailbox(directory,nonce=nonce,descriptor_sha256=descriptor_sha256,live=assert_live,
                          before_reply=self._duplex.before_reply,publish_reply=self._duplex.publish_reply,
                          authenticate=self._accept_reply,read_artifact=self._custody.read)

    def _accept_reply(self,slot,raw):
        if self._acceptance.authenticate_reply(slot,raw) is not True:
            return False
        self._terminal.observe_authenticated(slot,raw)
        return True

    def run(self,*,profile_seconds=20,stage_seconds=30):
        require(not self._attempted,"DECAM_PARENT_CONSUMED")
        self._attempted=True
        require(self._guard(self._scope) is True,"DECAM_PARENT_ADMISSION")
        spectral=self._profile.run(seconds=profile_seconds)
        require(self._guard(self._scope) is True,"DECAM_PARENT_ADMISSION")
        outcome=DecamSequence().execute(session_scope=self._scope,invocations=self._slots,spectral=spectral,
            acquire=lambda slot:self._acceptance.acquire(slot,self._mailbox,seconds=stage_seconds),
            assert_live=self._guard,assert_custody=self._custody.verify_stage)

        self._terminal.seal(outcome,self._mailbox.sequence)
        return outcome

    def close_receipt(self):
        return self._terminal.for_close()

    def release_original(self,confirm_exit):
        self._custody.release_original(confirm_exit)
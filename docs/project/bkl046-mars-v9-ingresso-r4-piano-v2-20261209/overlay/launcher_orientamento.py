"""Drive one startup of the orientation service through the bound R4 controller."""
from uuid import uuid4

from conferma import PIN, require
from consegna_scm import publish_pending, service_endpoints
from controllo_custodito import hold_controller
from custodia_processi import grant_issuer_observation
from controller_dispatch import run_orientation
from identita_emittente import start_orientation_service


def _launch(*, run, start_service, controller, configuration, parent_argv, python, work_base, r4_proposal, r4_proposal_sha256,
            observer, observer_witness, configure_observer, pending, pending_identity, logon_sid,
            service_sid, image_sha256, verify_host, seconds):
    require(PIN.fullmatch(image_sha256) and callable(configure_observer), "ZTF_LAUNCHER_ORIENTATION_CONFIG")
    launch_nonce, live_token = uuid4().hex, uuid4().hex + uuid4().hex
    requested = False

    def preflight():
        require(verify_host() is True and controller.preflight() is True,
                "ZTF_LAUNCHER_ORIENTATION_PREFLIGHT")
        return True

    def custody(parent, guardian, authority):
        return grant_issuer_observation(parent=parent,guardian=guardian,observer=observer,
                                        authority=authority,observer_witness=observer_witness,
                                        service_sid=service_sid)

    def dispatch(authority, handoff):
        nonlocal requested
        require(not requested and preflight(), "ZTF_LAUNCHER_ORIENTATION_REPLAY")
        admitted = authority.read()
        require(admitted == handoff["admission"], "ZTF_LAUNCHER_ORIENTATION_ADMISSION")
        issuer_endpoint, observer_endpoint = service_endpoints(launch_nonce)
        require(configure_observer(authority, handoff, launch_nonce, live_token, observer_endpoint) is True,
                "ZTF_LAUNCHER_ORIENTATION_OBSERVER")
        require(observer_endpoint != issuer_endpoint and authority.read() == admitted,
                "ZTF_LAUNCHER_ORIENTATION_ADMISSION")
        pin = publish_pending(pending,pending_identity,authority=authority,handoff=handoff,
                              configuration=configuration,observer=observer_witness,launch_nonce=launch_nonce,
                              logon_sid=logon_sid,preflight=preflight)
        require(PIN.fullmatch(pin) and authority.read() == admitted and preflight(),
                "ZTF_LAUNCHER_ORIENTATION_REQUEST")
        requested = True
        require(start_service(image_sha256) is True and authority.read() == admitted,
                "ZTF_LAUNCHER_ORIENTATION_SERVICE")
        return dict(subjectSha256=configuration["subjectSha256"],request="orientation-"+launch_nonce,
                    nonce=launch_nonce,liveToken=live_token)

    return run(python=python,r4_proposal=r4_proposal,r4_proposal_sha256=r4_proposal_sha256,parent_argv=parent_argv,work_base=work_base,controller_claim=controller,
               dispatch=dispatch,preflight=preflight,seconds=seconds,process_custody=custody)


def launch_orientation(*, controller_args, parent_argv, python, work_base, r4_proposal, r4_proposal_sha256, observer,
                       observer_witness, configure_observer, pending, pending_identity,
                       logon_sid, service_sid, image_sha256, verify_host, seconds):
    with hold_controller(**controller_args) as (controller,configuration):
        return _launch(run=run_orientation,start_service=start_orientation_service,controller=controller,
                       configuration=configuration,parent_argv=parent_argv,python=python,work_base=work_base,
                       r4_proposal=r4_proposal,r4_proposal_sha256=r4_proposal_sha256,
                       observer=observer,observer_witness=observer_witness,configure_observer=configure_observer,
                       pending=pending,pending_identity=pending_identity,logon_sid=logon_sid,
                       service_sid=service_sid,image_sha256=image_sha256,verify_host=verify_host,seconds=seconds)


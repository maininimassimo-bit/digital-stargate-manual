"""Bind every listener in the v9 startup to its original-process handler."""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from applicazione import ApplicationSupervisor

from assembla import build,validate_channels,wire
from conferma import require
from supervisori import Channel,SupervisorGroup

FIELDS=("Orion","M20")
CORE=("operation","request","reservation","session")


@dataclass(frozen=True)
class Services:
    confirmation: object
    admission: object
    gaia: object
    spfc: dict
    mars: dict
    identity: dict
    orion: object


class ParentChannels:
    def __init__(self, *, plan, admitted, services, verify_handoff, capture_gaia,
                 run_xspd, run_terminal, consent, record_stage=None):
        self._plan=deepcopy(plan)
        self._admitted=dict(admitted)
        self._verify_handoff=verify_handoff
        self._capture_gaia=capture_gaia
        self._run_xspd=run_xspd
        self._run_terminal=run_terminal
        self._consent=consent
        self._record_stage=record_stage
        self._services=Services(services.confirmation,services.admission,services.gaia,
            dict(services.spfc),dict(services.mars),dict(services.identity),services.orion)
        for group in (services.spfc,services.mars,services.identity):
            require(set(group)==set(FIELDS),"ZTF_PARENT_FIELDS")
        scope=self._plan["scope"]
        require(all(admitted[key]==scope[key] for key in ("operation","session","reservation")) and
                self._plan["fields"]["Orion"]["invocation"]!=self._plan["fields"]["M20"]["invocation"],
                "ZTF_PARENT_SCOPE")
        self._confirmation=services.confirmation.launch_pin()
        self._live=services.admission.launch_pin()

        def pin(service):
            result=service.launch_pin()
            require(service.endpoint==result["endpoint"],"ZTF_PARENT_LISTENER_PIN")
            return result
        channels=dict(terminal=plan["endpoint"],xspd=plan["xspdEndpoint"],
                      gaia=pin(services.gaia),orion=pin(services.orion))
        for name in ("spfc","mars","identity"):
            group=getattr(services,name)
            channels[name]={field:pin(group[field]) for field in FIELDS}
        require(services.confirmation.endpoint==self._confirmation["endpoint"] and
                services.admission.endpoint==self._live["endpoint"],"ZTF_PARENT_LISTENER_PIN")
        validate_channels(channels,plan=self._plan,nonce=self._plan["nonce"],
                          confirmation=self._confirmation,live_admission=self._live)
        self._channels=deepcopy(channels)

    def startup_inputs(self):
        return dict(resolved_plan=wire(self._plan),nonce=self._plan["nonce"],channels=deepcopy(self._channels),
                    confirmation=dict(self._confirmation),live_admission=dict(self._live))

    def verify_startup(self,pins):
        require(pins["resolvedPlanSha256"]==sha256(wire(self._plan)).hexdigest() and
                pins["bindingSha256"]==self._plan["signedBindingSha256"] and
                pins["supervisorChannelsSha256"]==sha256(wire(self._channels)).hexdigest(),
                "ZTF_PARENT_STARTUP_PIN")

    def stage_application(self, *, custody, sources, lock_files, registered_parent, read_live, seconds, bind_inputs=None, profile):
        receipt=custody.handoff_receipt()
        profile.assert_before_launch()
        body,pins=build(receipt=receipt,native_profile=profile.startup_pin(),**sources,**self.startup_inputs())
        self.verify_startup(pins)
        custody.stage_startup(body,pins["startupScriptSha256"],lock_files)
        checked=custody.verify_before_launch()
        require(all(checked[key]==pins[key] for key in
            ("bindingSha256","resolvedPlanSha256","startupScriptSha256")),"ZTF_PARENT_STARTUP_CUSTODY")
        group=self.compose(seconds=seconds)
        return ApplicationSupervisor(group=group,custody=custody,registered_parent=registered_parent,
            admission=self._admitted,read_live=read_live,bind_inputs=bind_inputs,profile=profile)

    def _need_current(self,read,field=None):
        require(read()==self._admitted,"ZTF_PARENT_ADMISSION_CHANGED")
        if field=="M20":
            require(self._consent(self._plan["scope"].copy(),self._plan["fields"]["M20"]["invocation"]) is True,
                    "ZTF_PARENT_M20_NOT_ADMITTED")
        return True

    def _science(self,name,field,service,expected):
        endpoint=self._channels[name] if field is None else self._channels[name][field]
        def run(pipe,original,read):
            def guard(proposed):
                require(proposed==expected,"ZTF_PARENT_SUPERVISOR_SCOPE")
                return self._need_current(read,field)
            result=service.serve(pipe,assert_peer_and_admission=guard)
            if self._record_stage is not None:
                self._record_stage(name,field,result)
            return result
        label=name if field is None else f"{name}:{field}"
        return Channel(label,endpoint["endpoint"],run)

    def compose(self,*,seconds):
        services=self._services
        startup=self.startup_inputs()
        core={name:self._plan["scope"][name] for name in CORE}

        def confirmation(pipe,original,read):
            return services.confirmation.confirm(pipe,original=original,read_live=read,
                                                verify_held=self._verify_handoff)
        def live(pipe,original,read):
            return services.admission.serve(pipe,original=original,read_live=read)
        def gaia(pipe,original,read):
            return services.gaia.serve(pipe,assert_peer_and_admission=lambda:self._need_current(read),
                                       capture_observation=self._capture_gaia)
        channels=[
            Channel("confirmation",startup["confirmation"]["endpoint"],confirmation),
            Channel("live",startup["live_admission"]["endpoint"],live),
            Channel("gaia",self._channels["gaia"]["endpoint"],gaia),
            Channel("xspd",self._channels["xspd"],self._run_xspd),
            Channel("terminal",self._channels["terminal"],self._run_terminal),
        ]
        for field in FIELDS:
            row=self._plan["fields"][field]
            slot={**core,"field":field,"invocation":row["invocation"]}
            spfc={**core,"subjectSha256":self._plan["scope"]["subjectSha256"],"field":field,
                  "inputSha256":row["spfc"]["inputFitsSha256"]}
            channels.extend((self._science("spfc",field,services.spfc[field],spfc),
                self._science("mars",field,services.mars[field],slot),
                self._science("identity",field,services.identity[field],slot)))
        orion={**core,"field":"Orion","invocation":self._plan["fields"]["Orion"]["invocation"]}
        channels.append(self._science("orion",None,services.orion,orion))
        return SupervisorGroup(channels,seconds=seconds)
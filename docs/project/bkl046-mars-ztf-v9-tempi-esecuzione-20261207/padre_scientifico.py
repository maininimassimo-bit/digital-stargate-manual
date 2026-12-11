"""Compose the reviewed v9 scientific stages with one authority and one artifact custodian."""
from copy import deepcopy
from hashlib import sha256
from functools import partial
from pathlib import Path
from threading import Lock

from ammissione import LiveAdmission
from avvio_produzione import NativeLaunch
from chiusura_padre import close_from_parent
from rilascio import write_exit_evidence
from custodia_profilo import ProfileCustody
from canale_xspd import XspdServer
from canali_padre import ParentChannels,Services
from conferma import HandoffConfirmation,require
from custodia import encode
from custodia_ztf import HeldArtifacts,identity,stat_identity
from dn_spfc import VerifiedSpfcBaseline,compare
from gaia_attestation import capture_observation
from gaia_pipe import GaiaChannel
from identita import IdentityExport,IdentitySupervisor,compare_export
from mars_custodia import MarsModelStage,ATLAS_SHA256,ATLAS_LEAF
from mars_supervisore import MarsSupervisor
from m20_evidence import M20AfterSnapshot
from orion_supervisore import OrionSupervisor
from spfc_supervisore import SpfcSupervisor
from terminale_padre import TerminalCoordinator
from trattamento_orion import OrionTreatment


class ScientificParent:
    def __init__(self, *, plan, custody, inputs, admitted, read_live, api, safe_path, lock_files,
                 spectral_verifier, spfc_properties, fits, np, WCS, parse_xisf, verify_orion, read_model,
                 factory_catalog, permit_m20, review_console, verify_diagnostic, verify_terminal, seconds, profile_directory):
        self._plan=deepcopy(plan)
        self._scope=dict(plan["scope"])
        self._profile=ProfileCustody(profile_directory,self._scope,plan["xspd"]["slot"])
        self._core={key:self._scope[key] for key in ("operation","session","reservation","request")}
        invocations={field:plan["fields"][field]["invocation"] for field in ("Orion","M20")}
        self._slots={field:dict(self._core,field=field,invocation=inv) for field,inv in invocations.items()}
        self._admitted=dict(admitted)
        self._read_live=read_live
        self._custody=custody
        self._inputs=inputs
        self._lock_files=lock_files
        self._seconds=seconds
        self.application=None
        self.native_launch=None
        root=Path(plan["xspd"]["directory"])
        require(root==custody.directory and root.as_posix()+"/"==plan["xspd"]["directory"] and
                safe_path(root)==root,"ZTF_SCIENCE_PARENT_ROOT")
        inputs.verify()
        atlas=Path("U:/coordinatore-r4-bkl046/MARS-DR2-download")/ATLAS_LEAF
        require(inputs.check_matching(atlas.as_posix(),ATLAS_SHA256),"ZTF_SCIENCE_PARENT_ATLAS")
        registered={}
        lock=Lock()

        def guarded(binding):
            return all(binding.get(key)==value for key,value in self._core.items()) and self._read_live()==self._admitted

        def register(slot,role,item):
            key=(slot["field"],role)
            with lock:
                require(key not in registered and slot==self._slots[slot["field"]] and
                        not any(item[:2]==other[:2] for other in registered.values()),"ZTF_SCIENCE_PARENT_ARTIFACT")
                registered[key]=item

        def registered_id(slot,role):
            return registered[slot["field"],role]

        self.owner=HeldArtifacts(root,scope=self._core,invocations=invocations,safe_path=safe_path,api=api,
                                 assert_live=guarded,attested_identity=lambda slot,role,*_:registered_id(slot,role))
        nonce=plan["nonce"]
        descriptor=plan["launchDescriptorSha256"]
        self.terminal=TerminalCoordinator(plan=plan,admitted=admitted,owner=self.owner,identity_for=registered_id,
            permit_m20=permit_m20,review_console=review_console,verify_diagnostic=verify_diagnostic,
            verify_terminal=verify_terminal,seconds=seconds)
        self.xspd=XspdServer(plan=plan,owner=self.owner,factory=factory_catalog,verifier=spectral_verifier,
            read_fragment=lambda name,pin:inputs.read_matching(name,pin,1024**2),register=register,admitted=guarded,
            consent=self.terminal.consent,seconds=seconds)

        endpoints=[plan["endpoint"],plan["xspdEndpoint"]]
        receipt=custody.handoff_receipt()
        require(receipt["resolvedPlanSha256"]==sha256(encode(plan)).hexdigest(),"ZTF_SCIENCE_PARENT_PLAN")
        proof={**receipt,"descriptorSha256":descriptor,"nonce":nonce}
        confirmation=HandoffConfirmation(scope=self._scope,proof=proof,admitted=admitted,signed_plan_endpoints=endpoints)
        endpoints.append(confirmation.endpoint)
        live=LiveAdmission(scope=self._scope,admission=admitted,nonce=nonce,endpoints=endpoints,seconds=seconds,profile=self._profile)
        endpoints.append(live.endpoint)
        gaia=GaiaChannel(nonce,endpoints)
        endpoints.append(gaia.endpoint)

        def verify_handoff(original):
            require(self.application and self.application.process.pid==original.pid,"ZTF_SCIENCE_PARENT_ORIGINAL")
            inputs.verify()
            checked=custody.verify_original(self.application.process)
            return {**checked,"descriptorSha256":descriptor,"nonce":nonce}

        def capture_gaia(raw):
            inputs.verify()
            return capture_observation(raw,root=root,slot=self._slots["Orion"],subject_sha256=self._scope["subjectSha256"],
                descriptor_sha256=descriptor,nonce=nonce,paths=plan["gaiaDatabasePaths"],
                cone_ids=[row["id"] for field in ("Orion","M20") for row in plan["gaiaCones"][field]["cones"]],owner=self.owner,safe_path=safe_path,
                assert_live=guarded,stat_identity=stat_identity,bind_created=register)

        def input_path(slot,pin):
            row=plan["fields"][slot["field"]]["spfc"]
            require(row["inputFitsSha256"]==pin,"ZTF_SCIENCE_PARENT_FITS")
            return row["inputFits"]

        def read_source(slot,pin):
            return inputs.read_matching(input_path(slot,pin),pin,80*1024**2)

        def source_current(slot,pin):
            return inputs.check_matching(input_path(slot,pin),pin)

        def spectral_pins(slot):
            all_pins=self.xspd.consumed_profiles()
            selected=[row for row in all_pins if row["field"]==slot["field"]]
            for row in selected:
                role={"before":"xspdBefore","after":"xspdAfter"}[row["phase"]]
                require(self.owner.stage_pin(slot,role)=={key:row[key] for key in ("objectId","sha256","byteLength")},
                        "ZTF_SCIENCE_PARENT_SPECTRA")
            return selected

        baselines={}
        spfc={}
        mars={}
        exporters={}
        for field,row in plan["fields"].items():
            slot=self._slots[field]
            fr=row["spfc"]
            tolerance=fr["orientationPolicy"]["maxArcsec"]
            baseline=VerifiedSpfcBaseline(root=root,slot=slot,source_sha256=fr["inputFitsSha256"],owner=self.owner,
                api=api,safe_path=safe_path,identity=identity,verified_stage=spfc_properties["verified_stage"],
                property_types={spfc_properties["PREFIX"]+name:spec[0] for name,spec in spfc_properties["TYPES"].items()},
                assert_live=guarded,assert_source=source_current,register=register,held_input=read_source,profiles=spectral_pins,
                compare_dn=partial(compare,parse=parse_xisf,fits=fits,np=np,WCS=WCS,max_arcsec=tolerance))
            baselines[field]=baseline
            service=SpfcSupervisor(scope=self._scope,plan=fr,nonce=nonce,used_endpoints=endpoints,baseline=baseline,
                source=lambda binding,_:guarded(binding) and source_current(binding,binding["inputSha256"]),
                spectra=self.xspd.consume_for_spfc,live_seconds=seconds)
            spfc[field]=service
            endpoints.append(service.endpoint)
            exporter=IdentityExport(slot=slot,root=root,owner=self.owner,safe_path=safe_path,identify=identity,
                register=register,verify_pair=partial(compare_export,parse=parse_xisf,np=np,WCS=WCS,
                                                     max_arcsec=tolerance,properties=spfc_properties))
            ids=IdentitySupervisor(slot=slot,nonce=nonce,endpoints=endpoints,exporter=exporter,seconds=seconds)
            exporters[field]=ids
            endpoints.append(ids.endpoint)
            after=M20AfterSnapshot(root=root,slot=slot,owner=self.owner,safe_path=safe_path,identify=identity,
                register=register,assert_live=guarded) if field=="M20" else None
            model=MarsModelStage(root=root,slot=slot,atlas=atlas,scope=slot,owner=self.owner,
                safe_path=safe_path,identify=identity,register=register,live=guarded,
                verified_spectra=lambda candidate:len(spectral_pins(candidate))==2 and
                    self.owner.stage_pin(candidate,"identityExport") is not None,
                atlas_custody=lambda path,pin:pin==ATLAS_SHA256 and inputs.check_matching(path,pin),
                continuation=lambda candidate:self.terminal.consent(self._scope,candidate["invocation"]),
                read_model=read_model,capture_after=after.capture if after else None)
            models=MarsSupervisor(scope=slot,nonce=nonce,used_endpoints=endpoints,stage=model,live_seconds=seconds)
            mars[field]=models
            endpoints.append(models.endpoint)
        self._baselines=baselines
        treatment=OrionTreatment(root=root,slot=self._slots["Orion"],owner=self.owner,safe_path=safe_path,identify=identity,
            register=register,assert_live=guarded,read_source=read_source,verify_product=verify_orion,
            allowed_wcs_arcsec=plan["fields"]["Orion"]["spfc"]["orientationPolicy"]["maxArcsec"])
        orion=OrionSupervisor(scope=self._slots["Orion"],nonce=nonce,used_endpoints=endpoints,
            treatment=treatment,live_seconds=seconds)
        self.channels=ParentChannels(plan=plan,admitted=admitted,services=Services(confirmation,live,gaia,spfc,mars,exporters,orion),
            verify_handoff=verify_handoff,capture_gaia=capture_gaia,run_xspd=self.xspd.serve,run_terminal=self.terminal.serve,
            consent=self.terminal.consent,record_stage=self.terminal.record_stage)

    def prepare(self, sources, parent):
        require(self.application is None,"ZTF_SCIENCE_PARENT_REPLAY")
        self.application=self.channels.stage_application(custody=self._custody,sources=sources,lock_files=self._lock_files,
            registered_parent=parent,read_live=self._read_live,seconds=self._seconds,
            bind_inputs=self._inputs.bind_original,profile=self._profile)
        return self.application

    def prepare_native(self,sources,parent,descriptor_bytes):
        self.prepare(sources,parent)
        self.native_launch=NativeLaunch(plan=self._plan,custody=self._custody,
            descriptor_bytes=descriptor_bytes,lock_files=self._lock_files,
            read_live=self._read_live,admitted=self._admitted)
        return self.application

    def start_native(self,*,authorize,consume):
        require(self.application is not None and self.native_launch is not None,
                "ZTF_SCIENCE_PARENT_NATIVE_PREPARATION")
        return self.native_launch.start(self.application,authorize=authorize,consume=consume)

    def close_native(self,*,node,title,expected_class,authorize,consume,seconds):
        require(self.application is not None and self.native_launch is not None and
                isinstance(expected_class,str) and expected_class,
                "ZTF_SCIENCE_PARENT_NATIVE_CLOSURE")
        channels=self.application.finish_channels()
        require(channels["terminal"]["transcriptSha256"]==sha256(self.terminal.read_transcript()).hexdigest(),
                "ZTF_SCIENCE_PARENT_TERMINAL_PIN")
        scope={**self._core,"nonce":self._plan["nonce"],"slot":1,
               "bindingSha256":self._plan["signedBindingSha256"],
               "descriptorSha256":self._plan["launchDescriptorSha256"]}
        return close_from_parent(root=self._custody.directory,scope=scope,
            invocation=self._slots["M20"]["invocation"],application=self.application,terminal=self.terminal,
            node=node,read_live=self._read_live,admitted=self._admitted,title=title,expected_class=expected_class,
            authorize=authorize,consume=consume,exit_seconds=seconds)

    def finish_native(self,proof,authorize_release):
        require(self.application is not None and self.native_launch is not None and
                self._read_live()==self._admitted,"ZTF_SCIENCE_PARENT_FINISH_ADMISSION")
        actual=self.application.verify_exit()
        require(proof["pid"]==actual["pid"] and proof["creationFiletime"]==str(actual["creationFiletime"]) and
                proof["exitCode"]==actual["exitCode"]==0 and actual["session"]==self._core["session"],
                "ZTF_SCIENCE_PARENT_FINISH_EXIT")
        evidence=self._custody.directory/"exit-release-evidence.json"
        pin=write_exit_evidence(evidence,admitted=self._admitted,proof=proof,authorize_release=authorize_release)
        self.owner.release_original(lambda scope:scope==self._core and self.application.verify_exit()==actual)
        self.application.release_inputs(self._inputs,actual)
        self._custody.release_after_exit(self.application.process)
        require(self.native_launch.release_after_exit(self.application)==actual and
                self._read_live()==self._admitted,"ZTF_SCIENCE_PARENT_FINISH_CUSTODY")
        return {"evidenceSha256":pin,"originalExitVerified":True}
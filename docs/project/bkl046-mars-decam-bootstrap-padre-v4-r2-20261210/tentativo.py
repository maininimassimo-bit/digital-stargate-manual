"""Compose the reviewed native parent inside a live, already admitted R4 grant."""

from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic

from artefatti import FILES, NativeReadLocks, file_identity
from autorita_padre import ParentAuthority
from avvio import DifferentialNativeStart, PI_HASH
from chiusura import DifferentialClose
from custodia_materiali import DifferentialMaterialCustody
from finestra import wait_window_gone, window_call
from osserva import ROOT as R4_ROOT, observe_existing, r4
from padre import DifferentialScientificParent
from pipe_locale import LocalPipe
from proprietario import pixinsight_owner
from profilo import ProfileCustody
from profilo_negoziazione import ProfilePipe
from render import ARMS, DESCRIPTOR_SHA, K_ARCHIVE, OPERATION, PI, PLAN_SHA, canon, expected_material, need, pinned, render
from storage import AttemptStorage
from verifica import FACTORY, implementation, source_csv
from verifica_prodotto import bind_product_verifier
from verifica_xisf import product


BUDGET_SHA = "998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f"


class AdmittedNativeAttempt:
    """Keep process and file handles if an action fails with uncertain outcome."""

    def __init__(self, *, source, sink, package, paths, safe_path, file_api):
        self._source,self._sink=source,sink
        self._package=Path(package)
        self._paths=dict(paths)
        self._safe,self._file_api=safe_path,file_api
        self._used=False
        self._custody=ExitStack()
        self.owner=None
        self._starter=None
        self._storage=None

    @property
    def dispatch_may_have_started(self):
        return self._starter is not None and self._starter.dispatch_may_have_started

    def diagnostic_directory(self):
        directory=self._storage.directory
        need(self._storage.check(directory,self._storage.scratch),"DECAM_NATIVE_DIAGNOSTIC_STORAGE")
        return directory

    def run(self, *, scope, ack, grant, guardian_pid, nonce, reviewed_ui, invocations):
        need(not self._used,"DECAM_NATIVE_PARENT_NO_RETRY")
        self._used=True
        need(scope["operation"]==OPERATION and scope["originalParentPid"]==os.getpid(),
             "DECAM_NATIVE_PARENT_ORIGINAL")
        plan_file=self._package/"piano.json"
        plan=json.loads(pinned(plan_file,PLAN_SHA))
        descriptor_file=self._package/"descrittore-Gaia-v3.json"
        descriptor=json.loads(pinned(descriptor_file,DESCRIPTOR_SHA))
        budget_raw=pinned(self._package/"budget.json",BUDGET_SHA)
        settings_file=self._package/"settings-candidata.json"
        fragment_file=self._package/"decam-fragment.xspd"
        settings=pinned(settings_file,plan["settingsSha256"])
        spectral=json.loads(settings)["spectralBinding"]
        factory=pinned(PI.parent.parent/"library/filters.xspd",FACTORY)
        csv,curve=source_csv(),implementation()
        need(sha256(csv).hexdigest()==spectral["responseCsvSha256"],"DECAM_NATIVE_CURVE_PIN")
        scope=dict(scope)
        reservation=scope["reservation"]
        bridge=ParentAuthority(self._source,self._sink,scope)
        observe=self._custody.enter_context(observe_existing(scope=scope,ack=ack,grant=grant,
                                                             guardian_pid=guardian_pid))
        launch_authority=observe()["renderer"]

        def admitted():
            return observe()["renderer"]==launch_authority

        assets=K_ARCHIVE/"BKL046-MARS-DECam-Custodia-FITS-20261209"
        archive=Path("U:/coordinatore-r4-bkl046")
        mars=archive/"MARS-DR2-download"/plan["mars"]["leaf"]
        gaia=archive/"Gaia-DR3-SP-PixInsight-small-1.0.0"
        materials=expected_material(plan,descriptor,assets,mars,gaia)
        material_custody=DifferentialMaterialCustody(materials,safe_path=self._safe,api=self._file_api,
                                                     assert_scope=admitted)
        material_custody.acquire()
        self._materials=material_custody
        preferences=ProfileCustody(self._package/"contratto-profilo.json",
                        ordinary=Path(os.environ["APPDATA"])/"Pleiades",open_locks=NativeReadLocks,observe=admitted)
        preferences.acquire()
        self._preferences=preferences
        directory=Path(self._paths["output"])/reservation
        scratch=K_ARCHIVE/"decam-scratch"/reservation
        need(self._safe(directory.parent)==directory.parent and self._safe(scratch.parent)==scratch.parent,
             "DECAM_NATIVE_PARENT_STORAGE_ROOT")
        directory.mkdir()
        scratch.mkdir()
        storage=AttemptStorage(directory,scratch,reservation=reservation,safe_path=self._safe)
        self._storage=storage
        storage.before_launch(directory,scratch)
        core={key:scope[key] for key in ("operation","reservation","session","request")}
        native_scope=dict(core,nonce=nonce,descriptorSha256=PLAN_SHA)
        verify_product=bind_product_verifier(assets,self._package/"verifica_xisf.py",session_scope=core,
                      invocations=invocations,assert_live=lambda row:row==core and admitted())
        payload=render(plan_file=plan_file,library_file=self._package/"libreria.js",
                       review_file=self._package/"soggetto-scientifico.json",previous_descriptor=descriptor_file,
                       scope=core,authority=launch_authority,nonce=nonce,invocations=invocations,
                       directory=directory,scratch=scratch,assets=assets,mars=mars,gaia=gaia,
                       held_material=materials,settings_file=settings_file,fragment_file=fragment_file)
        payload=preferences.bind(payload)
        payload["launcher"]["timeBudgetSha256"]=BUDGET_SHA
        payload["mandateTarget"]["bindingSha256"]=sha256(canon(payload["launcher"])).hexdigest()
        endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+nonce
        listener=self._custody.enter_context(LocalPipe(endpoint))
        listener.begin_accept()
        next_check = 0.0
        def active():
            nonlocal next_check
            now=monotonic()
            if now>=next_check:
                if not admitted():
                    return False
                next_check=now+.10
            return True

        owner=pixinsight_owner(session=scope["session"],assert_live=active)
        self.owner=owner
        starter=DifferentialNativeStart(owner,check_image=lambda path,pin:bool(pinned(path,pin)),
                         open_locks=NativeReadLocks,scan_pixinsight=lambda:tuple(r4.scan_pixinsight()))
        self._starter=starter
        need(bridge.verify_reviewed_trial(PLAN_SHA,reviewed_ui) is True,"DECAM_NATIVE_PARENT_REVIEW")
        target=starter.start(scope=scope,material=payload,issue_start=bridge.issue_start,
                      observe=lambda:observe()["renderer"],
                      check_custody=material_custody.check,check_profile=preferences.check,
                      check_storage=storage.before_launch,consume_start=bridge.consume_start,
                      assert_running=bridge.assert_running)

        def connect_guard():
            need(admitted() and owner.observe()["session"]==scope["session"],"DECAM_NATIVE_PARENT_CONNECT")

        connection=listener.accept_until(monotonic()+60,connect_guard)
        facts=owner.observe()

        def assert_directory(path):
            return path==directory and storage.check(directory,scratch)

        def attest_file(slot,kind,ref):
            number=ARMS.index(slot["arm"])+1
            leaf=directory/f"stage-{number}-{FILES[kind][0]}"
            return file_identity(leaf)

        def verify_profile(conn,peer):
            return ProfilePipe(conn,peer,directory=directory,scope=core,settings=settings,
                settings_sha256=plan["settingsSha256"],gaia_sha256=plan["configuredGaiaSha256"],
                fragment_sha256=spectral["spectralFragmentSha256"],descriptor_sha256=PLAN_SHA,
                nonce=nonce,factory=factory,csv=csv,curve=curve,
                assert_custody=lambda:active() and material_custody.check(materials))

        def read_product(raw,pin):
            need(sha256(raw).hexdigest()==pin,"DECAM_NATIVE_PRODUCT_PIN")
            return product(raw)

        parent=DifferentialScientificParent(connection,owner,plan_file=plan_file,scope=native_scope,
                launch_facts=facts,invocations=invocations,directory=directory,binding_sha256=target["bindingSha256"],
                make_profile=verify_profile,assert_admitted=lambda row:row==native_scope and active(),
                assert_directory=assert_directory,attested_identity=attest_file,
                verify_product=verify_product,read_xisf=read_product,budget_raw=budget_raw,budget_sha256=BUDGET_SHA)
        self._parent=parent
        receipt=parent.run()
        window=owner.wait_original_window(20)
        window_target={key:window[key] for key in ("pid","hwnd","session","creationFiletime","title")}
        window_target.update(operation=OPERATION,reservation=reservation,request=nonce,scientificRequest=core["request"],
                  descriptorSha256=PLAN_SHA,claimSha256=target["bindingSha256"],imageSha256=PI_HASH,
                  registry=str(R4_ROOT/"state"),acquiredSha256=launch_authority["activeSha256"],
                  originalSha256=launch_authority["originalSha256"],callerPid=launch_authority["callerPid"],
                  parentPid=launch_authority["parentPid"],parentCreationFiletime=launch_authority["parentFiletime"])
        closer=DifferentialClose(window_call=window_call,wait_window_gone=wait_window_gone,open_locks=NativeReadLocks)
        self._closer=closer

        def after_exit():
            state=owner.inspect_handle()
            return (state["state"]=="ORIGINAL_HANDLE_EXIT_OBSERVED" and state["originalHandleExitCode"]==0
                    and admitted() and material_custody.check(materials)
                    and preferences.check_exit_integrity() and assert_directory(directory))

        closure=closer.run(terminal=parent,directory=directory,target=window_target,observe_original=owner.inspect_handle,
                     authorize=bridge.issue_close,consume=bridge.consume_close,check_custody=admitted,
                     wait_original_exit=lambda:owner.wait_original_exit(20),verify_after_exit=after_exit)
        need(closure["terminalSha256"]==receipt["receiptSha256"] and bridge.finish(closure) is True,
             "DECAM_NATIVE_PARENT_SIGNED_OUTCOME")
        parent.release_original(lambda checked:checked==core and after_exit())
        starter.release_original(lambda item:item is owner and after_exit())
        preferences.release(after_exit)
        material_custody.release(lambda:owner.inspect_handle()["originalHandleExitCode"]==0 and admitted())
        self._custody.close()
        return {"receipt":receipt,"close":closure,"artifactsDirectory":str(directory),"scratchDirectory":str(scratch)}

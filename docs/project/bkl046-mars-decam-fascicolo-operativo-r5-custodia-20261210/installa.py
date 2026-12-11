"""Install the three reviewed DECam R5 components without starting a service."""
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from time import time_ns


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
CANDIDATE="BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210"
ARCHIVE_PIN="c9077ec300fc83bc28b53231de4af04f8aaa337eee6fc98bc0441bec2cffe81e"
DIST=(f"{CANDIDATE}/distribuzione.py","c9cd26b71b0e17bc10281bb4148927a2b09e0712b822abac9cfb81710112daf8")
ADMIN=(f"{CANDIDATE}/controllore.py","fff46b27229794f5e10116cbb50c788fe24c9a6166ed4dd9130bbbccaf5f698e")
OPERATOR=("BKL046-MARS-DECam-Operatore-Amministrativo-R5-Scadenze-20261210/installa-inattivo.py",
          "baa532bf282a3ac9cb4aaa848e8c1af28e49954bf40aae69b9b7c7b46d024e15")
CUSTODY=("BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/custodia.py",
         "47f6ada8efb50f2859a06570163c1ae54595268799da4f175aa828031ed903cc")
DEPLOYMENT_INSTALLER=("BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/installa-deployment.py",
                      "bf83b2bd4642d429eca5f5d67218342158901c70962fa33439aa1fab7a962de1")
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
RELEASE_VERIFIER=ROOT/"verifica-rilascio.cjs"
RELEASE_VERIFIER_PIN="3177156a5310650f08caa6f4ce2045b82522df715fac90201ca2fbcfc88b0780"
TARGET=Path("C:/ProgramData/DSG-DECam-V4")
OUTPUT=Path("O:/BKL046-MARS-DECam-operazioni-v4")
OWNER="S-1-5-32-544"
READER="S-1-5-21-3375017807-3726148932-4092082785-1002"
JOURNAL="installation-composition-r5"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    need(path.resolve(strict=True)==path and path.is_file() and path.stat().st_nlink==1,
         "DECAM_R5_INSTALL_SOURCE_PATH")
    raw=path.read_bytes()
    need(digest(raw)==pin,"DECAM_R5_INSTALL_SOURCE_PIN")
    return raw


def load(spec):
    leaf,pin=spec
    path=BASE/leaf
    module={"__name__":"pinned_dec_r5_install","__file__":str(path)}
    exec(compile(read(path,pin),str(path),"exec"),module)
    return module


def install_transaction(root,output,*,check,verify_review,save,installers,readback):
    journal=root/JOURNAL
    names=("controller-composition-r5","deployment-r5","operativo-r5","custody-r5")
    destinations=tuple(root/name for name in names[:3])+tuple(output/name for name in
        ("deployment-issuance-r5","launcher-enrolled-r5","operator-actions-r5"))
    need(not os.path.lexists(journal) and not any(os.path.lexists(path) for path in destinations),
         "DECAM_R5_INSTALL_PREEXISTING_RECONCILE")
    check()
    approval=verify_review()
    check()
    journal.mkdir()
    save(journal,"01-intent",{"archiveSha256":ARCHIVE_PIN,"approval":approval,"targets":list(names)})
    completed=[]
    try:
        for index,(name,install) in enumerate(zip(names,installers,strict=True),start=2):
            check()
            need(verify_review()==approval,"DECAM_R5_INSTALL_REVIEW_DRIFT")
            result=install(check)
            check()
            completed.append(name)
            save(journal,f"{index:02d}-{name}",result)
        persist=readback()
        check()
        result={"components":completed,"readback":persist,"archiveSha256":ARCHIVE_PIN,"approval":approval,
                "servicesStarted":False,"serviceConfigurationChanged":False,"admissionRequested":False}
        save(journal,"06-installed-inactive",result)
        return result
    except Exception as error:
        save(journal,"90-retained",{"completed":completed,"failure":type(error).__name__,
                                    "inspectBeforeRetry":True,"admissionRequested":False})
        raise


def install_inactive(root,output,archive,*,owner,reader,verify_review):
    distribution,admin,operator,custody=map(load,(DIST,ADMIN,OPERATOR,CUSTODY))
    helper=load(DEPLOYMENT_INSTALLER)
    ship,api,deploy_scm=(helper["load"](helper[key]) for key in ("SHIP","ACCESS","SCM"))
    deploy_scm["NAME"]=helper["SERVICE"]
    guarded=admin["load"](admin["DEPLOY"])
    scm=operator["read"](operator["SCM"],operator["SCM_PIN"])
    ops={"__name__":"pinned_operator_scm","__file__":str(operator["SCM"])}
    exec(compile(scm,str(operator["SCM"]),"exec"),ops)
    expected=distribution["inspect"](archive)
    deploy_files=helper["material"]()
    operator_files,_=operator["material"]()

    def files_match(path,files):
        for name,raw in files.items():
            need(read(path/name,digest(raw))==raw,"DECAM_R5_INSTALL_READBACK")

    with ExitStack() as stack:
        fences=[stack.enter_context(ship["retained"](path))[1] for path in (root,output)]
        stack.enter_context(guarded["lock"](root/"installation-composition-r5.lock",api))
        signer=stack.enter_context(deploy_scm["opened"]())
        worker=stack.enter_context(ops["opened"]())
        deploy_before=guarded["snapshot"](deploy_scm,signer)
        guarded["commissioning"](deploy_before)
        operator_before=operator["commissioning"](ops,worker)

        def verify():
            for fence in fences:
                fence()
            need(guarded["snapshot"](deploy_scm,signer)==deploy_before and
                 operator["commissioning"](ops,worker)==operator_before,"DECAM_R5_INSTALL_SCM_DRIFT")

        def check_acl(path,zone,principal):
            with ship["retained"](path) as (handle,confirm):
                helper["verify_acl"](handle,helper["sddl"](owner,principal,zone),api)
                confirm()

        def files_controller(path):
            files_match(path,expected)
            check_acl(path,"install",reader)

        def start_controller(check):
            def validate(path):
                check()
                files_controller(path)
            target=distribution["stage"](root,archive,ARCHIVE_PIN,owner=owner,reader=reader,verify_stage=validate)
            files_controller(target)
            return {"files":len(expected)}

        def files_deployment(path,store):
            files_match(path,deploy_files)
            for leaf,zone in ((path,"install"),(path/"inbox","inbox"),(path/"outbox","outbox"),(store,"issuance")):
                check_acl(leaf,zone,helper["DEPLOYMENT"])
            identity=custody["issuance_identity"](store)
            policy=json.loads((path/"policy.json").read_bytes())
            need(policy=={"schema":"BKL046_DECAM_DEPLOYMENT_POLICY_R5_V1",
                          "consumptionIdentity":identity["node"]},
                 "DECAM_R5_INSTALL_DEPLOYMENT_POLICY")

        def start_deployment(check):
            return helper["stage"](parent=root,output=output,files=deploy_files,
                owner=owner,reader=helper["DEPLOYMENT"],ship=ship,api=api,still_stopped=check,
                verify_stage=files_deployment,identify_store=custody["issuance_identity"])

        def files_operator(path):
            files_match(path,operator_files)
            check_acl(path,"install",operator["OPERATOR"])

        def start_operator(check):
            operator["install"](root/"operativo-r5",operator_files,make_root=lambda path:
                operator["create_protected"](path,owner,operator["OPERATOR"]),check_stage=files_operator,
                verify_parent=verify,verify_commissioning=check)
            return {"files":len(operator_files)}

        roles=dict(owner=owner,launcher=reader,operator=operator["OPERATOR"],deployment=helper["DEPLOYMENT"],
                   ship=ship,helper=helper,api=api)

        def start_custody(check):
            return {"identities":custody["create"](output,check=check,**roles)}

        def readback():
            files_controller(root/distribution["NAME"])
            files_deployment(root/helper["DESTINATION"],output/helper["STORE"])
            files_operator(root/"operativo-r5")
            return {"controllerFiles":len(expected),"deploymentFiles":len(deploy_files)+1,
                    "operatorFiles":len(operator_files),"policyLinkedToIssuanceIdentity":True,
                    "custodyIdentities":custody["verify"](output,**roles)}

        journal=admin["load"](admin["OPERATE"])["durable"]
        return install_transaction(root,output,check=verify,verify_review=verify_review,save=journal,
               installers=(start_controller,start_deployment,start_operator,start_custody),readback=readback)


def main(raw):
    need(socket.gethostname().casefold()=="dsg-shared" and ct.windll.shell32.IsUserAnAdmin()
         and Path(sys.executable)==PYTHON,"DECAM_R5_INSTALL_ADMIN_CONTEXT")
    read(PYTHON,PYTHON_PIN)
    need(0<len(raw)<=393216,"DECAM_R5_INSTALL_LENGTH")
    admin=load(ADMIN)
    report=admin["decode"](raw)
    need(type(report) is dict and set(report)=={"nonce","subjectSha256","composition","release","scientificChain"}
         and type(report["nonce"]) is str and admin["NONCE"].fullmatch(report["nonce"])
         and type(report["subjectSha256"]) is str and admin["HEX"].fullmatch(report["subjectSha256"])
         and type(report["composition"]) is dict and set(report["composition"])==set(admin["FIELDS"])
         and type(report["release"]) is dict and set(report["release"])==set(admin["FIELDS"])
         and type(report["scientificChain"]) is dict,"DECAM_R5_INSTALL_FORMAT")
    config={key:report[key] for key in ("nonce","subjectSha256","composition")}
    archive=read(BASE/CANDIDATE/"controller-runtime.zip",ARCHIVE_PIN)
    distribution=load(DIST)
    manifest=admin["packet"](config["composition"]["manifestRaw"],65536)
    need(digest(manifest)==distribution["COMPOSITION_PIN"],"DECAM_R5_INSTALL_COMPOSITION")
    trust=admin["load"](admin["DELIVERY"])["observe_trust"]()
    need(trust["status"]=="ATTESTED","DECAM_R5_INSTALL_ATTESTATION")
    approval=admin["verify_composition"](config,report["scientificChain"])
    release_input=json.dumps({"composition":report["composition"],"release":report["release"],
                              "chain":report["scientificChain"]},separators=(",",":")).encode()

    def verify_review():
        need(time_ns()//1_000_000<approval["expiresAtMs"],"DECAM_R5_INSTALL_APPROVAL_EXPIRED")
        read(NODE,NODE_PIN)
        read(RELEASE_VERIFIER,RELEASE_VERIFIER_PIN)
        env={key:value for key,value in os.environ.items() if not key.upper().startswith("NODE_")}
        child=subprocess.run([NODE,RELEASE_VERIFIER],input=release_input,capture_output=True,timeout=10,env=env)
        need(child.returncode==0 and 0<len(child.stdout)<=4096,"DECAM_R5_INSTALL_RELEASE_VERIFICATION")
        outer=admin["decode"](child.stdout)
        need(outer["sessionNonce"]==config["nonce"] and outer["expiresAtMs"]==approval["expiresAtMs"] and
             outer["manifestSha256"]==digest(admin["packet"](report["release"]["manifestRaw"],65536)) and
             outer["compositionSubjectSha256"]==digest(admin["packet"](report["release"]["subjectRaw"],16384)),
             "DECAM_R5_INSTALL_RELEASE_SCOPE")
        return outer

    return install_inactive(TARGET,OUTPUT,archive,owner=OWNER,reader=READER,verify_review=verify_review)


if __name__=="__main__":
    try:
        need(len(sys.argv)==1,"DECAM_R5_INSTALL_ARGUMENTS")
        print(json.dumps(main(sys.stdin.buffer.read(393217)),sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_R5_INSTALL_FAILED",file=sys.stderr)
        raise SystemExit(13)

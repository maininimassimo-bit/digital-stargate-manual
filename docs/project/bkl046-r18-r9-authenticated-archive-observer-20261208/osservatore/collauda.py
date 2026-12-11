from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
SCRATCH=Path(r"O:\dsg-shared-runtime-v3")
BASE=ROOT.parent
OPERATION="c"*32
coordinator=runpy.run_path(str(ROOT/"coordinator.py"))
archive=runpy.run_path(str(BASE/"BKL046-R18-Vincolo-Registro-Riconciliazione-20261208"/"candidato/release_custody.py"))


def exercise(folder):
    common=folder/"common"
    state=common/"state"
    permanent=folder/"archive"
    state.mkdir(parents=True)
    permanent.mkdir()
    guard=common/"coordinator.py"
    source=(ROOT/"coordinator.py").read_bytes()
    guard.write_bytes(source)
    lease=coordinator["Lease"]("BKL-051",OPERATION,state=state,scanner=lambda:[],checked_release=True).acquire()
    reservation=lease.record["reservation"]
    lease.write_record(reservation+"-original.json",dict(pid=44,callerPid=43,creationFiletime=134398481352154997))
    files=coordinator["WindowsFiles"]()
    with files.directory(permanent) as handle:
        permanent_id=files.identity(handle)
    with coordinator["ExitStack"]() as holds:
        ids=[coordinator["identity_record"](files.identity(holds.enter_context(files.directory(path))))
             for path in (*reversed(state.parents),state)]
    observer=dict(protocol="DSG_R4_ARCHIVE_OBSERVER_V1",stateIds=ids,
                  lockId=coordinator["identity_record"](files.identity(lease.handle)),
                  archiveId=coordinator["identity_record"](permanent_id))
    doc=dict(protocol="DSG_PI_COMMON_COORDINATION_R4",state="COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS",
             identityProtocol="DSG_PARENT_IDENTITY_FD3_V2",root=str(common),sharedState=str(state),
             reviewedGuardianSha256=sha256(source).hexdigest(),
             newScientificPlanBindingRequired=True,recoveryOrAutomaticRetryProvided=False,archiveObserver=observer)
    current=common/"CURRENT.json"
    initial=write_current(current,doc)
    writer=archive["ArchivePublication"](files=files,root=permanent,root_identity=permanent_id,
                  operation=OPERATION,reservation=reservation,guard=lambda phase:None)
    rows=writer.publish(b"atomically marked archive fixture",b'{"scientificAcceptance":false}')
    proof=dict(operation=OPERATION,reservation=reservation,directory=archive["identity_record"](writer.published_identity),
               records={leaf: dict(identity=archive["identity_record"](writer.published_members[leaf]),
                                    byteLength=row["byteLength"],sha256=row["sha256"]) for leaf,row in rows.items()})
    with coordinator["archive_release_custody"](permanent,permanent_id,proof,OPERATION,reservation):
        lease.release_after_exit(0,archive_proof=proof)

    def verify(expected):
        return coordinator["observations_from_current"](expected,OPERATION,reservation,
            common_root=common,archive_root=permanent,guardian_path=guard)

    result={}
    result["verified"]=verify(initial)
    assert result["verified"]=="VERIFIED_RELEASE"

    def refuses(name,expected,reason):
        try:
            verify(expected)
        except ValueError as e:
            assert str(e)==reason,str(e)
            result[name]=str(e)
        else:
            raise AssertionError(name)

    refuses("untrusted_current","a"*64,"ARCHIVE_OBSERVER_CURRENT_CHANGED")
    refuses("malformed_pin","?", "ARCHIVE_OBSERVER_CURRENT_PIN")
    guard.write_bytes(source+b"\n")
    refuses("changed_guardian",initial,"ARCHIVE_OBSERVER_GUARDIAN_CHANGED")
    guard.write_bytes(source)
    doc.pop("archiveObserver")
    refuses("observer_not_attested",write_current(current,doc),"ARCHIVE_OBSERVER_POLICY_REQUIRED")
    doc["archiveObserver"]=observer
    observer["lockId"][1]="1"*32
    result["different_lock"]=verify(write_current(current,doc))
    assert result["different_lock"]=="PRESERVE_UNCERTAIN"
    return result


def write_current(path,value):
    raw=json.dumps(value,sort_keys=True).encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


def main():
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-observer-current-") as work:
        result=exercise(Path(work))
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_R18_REVIEWED_OBSERVER_POLICY_V1",cases=result,
                       canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False),
                  out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()


from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).parent
PARENT=Path("O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/"
            "vm-dsg-shared-candidata-python-custodia-r18-20261208")
AUTH=Path("O:/BKL046-API-probe-R4-Autorita-R18-20261208")


def read(path,digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"SOURCE_PIN: {path}")
    return raw.decode("utf-8").replace("\r\n","\n")


def once(src,old,new):
    if src.count(old)!=1:
        raise ValueError(f"SOURCE_LAYOUT: {old}")
    return src.replace(old,new)


def main():
    owner=read(PARENT/"probe_common_owner_r3.cjs","af1407da5a055114e1924130bacc39eb342d358d41e758d06163e781cc85af33")
    root=read(PARENT/"probe_root_operator_r3.cjs","9d431b0ee339e36022195b4e1b723a79681169d808a445848fa8278457381eec")
    pack=read(AUTH/"reviewed_probe_package.cjs","405c9ee257e5a723adeaaa1c10fbe569ba05c487b0b7143bca0d4ebfbf2a5c12")
    authority=read(AUTH/"review_authority.cjs","41b12ae96d94c8cbfd5cd8cdf090f2ddf1612e43e706ea609b38f9bc70ef059e")
    owner=once(owner," constructor(host,operation){"," #bindCoordinator;\n constructor(host,operation,bindCoordinator){\n  need(typeof bindCoordinator==='function','PINNED_COORDINATOR_REQUIRED');\n  this.#bindCoordinator=bindCoordinator;")
    start=owner.index("const vm=require")
    end=owner.index("function need(",start)
    owner=owner[:start]+"""const ROOT='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
"""+owner[end:]
    start=owner.index(" authenticate(){")
    end=owner.index(" async start(",start)
    owner=owner[:start]+""" authenticate(){
  this.custody();
  const start=this.#bindCoordinator(this.operation,child=>this.capture('guardian',child));
  need(typeof start==='function','BOUND_COORDINATOR');
  return start;
 }
"""+owner[end:]
    owner=once(owner,"this.authenticate();this.releaseAuthentication=Object.freeze({...this.reusedAuthentication});",
               "this.authenticate();this.releaseAuthentication=Object.freeze({coordinatorRevalidated:true});")
    owner=once(owner,"   this.coordinationRecord=claim;return this.reservation;",
               """    const transfer=this.reservation.identity.launchCustody;
    need(transfer&&transfer.operation===claim.operation&&transfer.reservation===claim.reservation&&
         transfer.guardian?.[0]===claim.coordinatorPid&&claim.coordinatorPid===this.guardian.pid&&
         transfer.parent?.[0]===this.parent.pid,'OWN_ACTIVE_HANDOFF_CHANGED');
    this.coordinationRecord=claim;return this.reservation;""")
    root=once(root,"constructor(host,scope,invocation,{parse,verifyPackage,acquireStorage})",
              "constructor(host,scope,invocation,{parse,verifyPackage,acquireStorage,bindCoordinator})")
    root=once(root,"  this.#acquireStorage=acquireStorage;",
              """  this.#acquireStorage=acquireStorage;
  need(typeof bindCoordinator==='function','PINNED_COORDINATOR_REQUIRED');
  this.#bindCoordinator=bindCoordinator;""")
    root=once(root," #commit;"," #bindCoordinator;#commit;")
    root=once(root,"new OwnedCommonAdmission(this.host,this.scope.operationRef)",
              "new OwnedCommonAdmission(this.host,this.scope.operationRef,this.#bindCoordinator)")
    root=once(root,"stdio:['pipe','pipe','pipe','pipe']","stdio:['pipe','pipe','pipe','pipe','pipe','pipe']")
    pack=once(pack,"function makeFrozenProbePackage(verifyReviews){","function makeFrozenProbePackage(verifyReviews,coordinator){")
    pack=once(pack,"   verifyReviews(arb,rq,this.descriptorPin.sha256,this.descriptor.scope.operationRef);",
              "   verifyReviews(arb,rq,this.descriptorPin.sha256,this.descriptor.scope.operationRef);\n   coordinator.check(this.descriptor);")
    pack=once(pack,"{parse:parser,verifyPackage:this.assertCurrent.bind(this),acquireStorage:async()=>{",
              """{parse:parser,verifyPackage:this.assertCurrent.bind(this),
    bindCoordinator:(operation,capture)=>coordinator.bind(this.descriptor,operation,capture),
    acquireStorage:async()=>{""")
    for name,value in (("probe_common_owner_r3.cjs",owner),("probe_root_operator_r3.cjs",root),
                       ("reviewed_probe_package.cjs",pack),("review_authority.cjs",authority)):
        (ROOT/name).write_bytes(value.encode("utf-8"))


if __name__=="__main__":
    main()

import ast
import copy
from hashlib import file_digest,sha256
import json
from pathlib import Path,PurePosixPath,PureWindowsPath
import sys
import tempfile
import types
from zipfile import ZipFile

ARCHIVE, PROPOSAL, WORK, MATERIAL, SCRATCH = map(Path,sys.argv[1:])
ZIP_PIN="05be820ca32f76d13893f5d17a77e5de7aa03ebfe456b26039b5349d6ab43f62"
PROPOSAL_PIN="e2dd87770515d0a488205572914721e4e6cb628f195a4ae2319ab81831a10785"
OPERATION="05664aa9514d4debb235d72284e00693"
GROUP="CAL-SERIES-04"
REFS=[f"CAL-{i:03d}" for i in range(10,20)]
SOURCE_ROOT="K:/DigitalStarGate/BKL051/work/"
STAGING_LIMIT=119000000


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def deny(function, code):
    try:
        function()
    except Exception as error:
        if code not in str(error):
            raise
    else:
        raise RuntimeError(f"Expected refusal missing: {code}")


def install_loader(package):
    raw=(package/"bootstrap-manifest.json").read_bytes()
    meta=json.loads(raw)
    with Path(sys.executable).open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=meta["pythonExecutableSha256"] or sys.version!=meta["pythonVersion"]:
            raise ValueError("Archived Python does not match")
    script=package/"loader.py"
    layers=types.ModuleType("m51_verified_loader")
    layers.__file__=str(script)
    exec(compile(read(script,meta["loaderSha256"]),str(script),"exec"),layers.__dict__)
    index=read(package/"sources.json",meta["sourcesManifestSha256"])
    installed=layers.VerifiedSources(index,meta["sourcesManifestSha256"]).install()
    if len(installed.sources)!=125 or not installed.assert_intact():
        raise ValueError("Source inventory differs")
    return installed,meta


def create_package(package,raw):
    from io import BytesIO
    with ZipFile(BytesIO(raw)) as archive:
        for record in archive.infolist():
            parts=PurePosixPath(record.filename).parts
            if len(parts)<2 or parts[0]!="package" or record.is_dir():
                continue
            if ".." in parts or "\\" in record.filename or ":" in record.filename:
                raise ValueError("Unsafe member path")
            out=package.joinpath(*parts[1:])
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(archive.read(record))


def main():
    proposal=json.loads(read(PROPOSAL,PROPOSAL_PIN))
    if (proposal["selectedGroupRef"],proposal["operationRef"],proposal["selectedFrameCount"])!=(GROUP,OPERATION,10) or (
            [row["inputRef"] for row in proposal["selectedRows"]]!=REFS):
        raise ValueError("M51 proposal scope differs")
    archive=read(ARCHIVE,ZIP_PIN)
    with tempfile.TemporaryDirectory(prefix="M51-f06-",dir=SCRATCH) as private:
        work=Path(private)
        package=work/"package"
        create_package(package,archive)
        installed,manifest=install_loader(package)
        from tools.pixinsight.local_pilot.broker import encode
        from tools.scientific_transients import calibration_batch_contract as campaign
        from tools.scientific_transients import calibration_pair_contract as pair
        from tools.scientific_transients import calibration_runtime_binding as runtime
        from tools.scientific_transients import calibration_xisf_intake as intake
        from tools.scientific_transients import f06_storage_projection as prior
        from tools.scientific_transients.native_read_lock_set import NativeReadLockSet
        from tools.scientific_transients.native_scoped_budget import LiveScopedNativeBudget

        contract_raw=read(MATERIAL/"calibration-contract.json",pair.CONTRACT_SHA)
        design=read(MATERIAL/"calibration-pair-design.json",pair.DESIGN_SHA)
        envelope=read(MATERIAL/"calibration-envelope.json",campaign.ENVELOPE_SHA256)
        gate=read(MATERIAL/"calibration-envelope-gate.json",campaign.GATE_SHA256)
        contract=campaign.build_contract(envelope,gate)
        if encode(contract)!=contract_raw:
            raise ValueError("Original calibration contract differs")
        root=work/"m51-inputs"
        root.mkdir()
        copies=[]
        total=0
        for row in proposal["selectedRows"]:
            name=row["path"]
            if not name.startswith(SOURCE_ROOT):
                raise ValueError("Foreign source namespace")
            rel=PureWindowsPath(name[len(SOURCE_ROOT):])
            if rel.parts[:3]!=("camera-workbook-provenance-20261023-r1","flat-candidate-readonly-copy-r1","sources") or len(rel.parts)!=4:
                raise ValueError("Unexpected M51 source")
            data=read(WORK.joinpath(*rel.parts),row["sha256"])
            total+=len(data)
            if total>STAGING_LIMIT or len(data)!=row["byteLength"]:
                raise ValueError("Fixture staging budget differs")
            target=root/rel.name
            with target.open("xb") as stream:
                stream.write(data)
            if sha(target.read_bytes())!=row["sha256"]:
                raise ValueError("VM copy readback differs")
            copies.append({**{key:row[key] for key in ("inputRef","byteLength","sha256")},
                           "historicalPath":name,"path":target.as_posix()})

        info=root.stat()
        observed=dict(path=root.as_posix(),device=info.st_dev,inode=info.st_ino,creationNs=info.st_birthtime_ns)
        custody=dict(vmCopyDirectory=observed,copies=copies)
        custody_pin=sha(encode(custody))
        raw_proposal=encode(proposal)
        deny(lambda:prior.project_storage(proposal,raw_proposal,custody,custody_pin),"F06_GROUP_CARDINALITY")
        projected_source=package/"tools/scientific_transients/f06_storage_projection.py"
        source=projected_source.read_bytes()
        original=b'expected["selectedFrameCount"] == 5'
        addition=b'expected["selectedFrameCount"] == 10'
        if source.count(original)!=1:
            raise ValueError("Archived cardinality implementation differs")
        amended=types.ModuleType("candidate_m51_storage_projection")
        exec(compile(source.replace(original,addition),"m51-only-projection-fixture","exec"),amended.__dict__)

        class ExactM51Projection:
            def project(self,wanted):
                if (wanted["selectedGroupRef"]!=GROUP or wanted["operationRef"]!=OPERATION or
                        [row["inputRef"] for row in wanted["selectedRows"]]!=REFS or encode(wanted)!=raw_proposal):
                    raise ValueError("M51_ONLY_EXACT_REVIEW_PROPOSAL")
                return amended.project_storage(wanted,raw_proposal,custody,custody_pin)

        storage=ExactM51Projection()
        projection=storage.project(proposal)
        swapped=copy.deepcopy(proposal)
        swapped["selectedRows"][0],swapped["selectedRows"][1]=swapped["selectedRows"][1],swapped["selectedRows"][0]
        deny(lambda:storage.project(swapped),"M51_ONLY_EXACT_REVIEW_PROPOSAL")
        bogus=copy.deepcopy(proposal)
        bogus["selectedGroupRef"]="OTHER"
        deny(lambda:storage.project(bogus),"M51_ONLY_EXACT_REVIEW_PROPOSAL")
        budget=LiveScopedNativeBudget(240)
        events=[]
        def hold_scope():
            item=root.stat()
            if (item.st_dev,item.st_ino,item.st_birthtime_ns)!=(observed["device"],observed["inode"],observed["creationNs"]):
                raise ValueError("M51 fixture directory replaced")
        def retain(event):
            events.append(event)
            return True

        locks=NativeReadLockSet(projection["sourceLockGroups"],guard=hold_scope)
        try:
            locks.acquire()
            inspected=intake.inspect_locked_group(proposal,contract,envelope,gate,locks,budget,
                 guard=hold_scope,retain=retain,storage=storage)
            if locks.status()["heldHandles"]!=10 or len(events)!=20 or len(inspected["rows"])!=10:
                raise ValueError("Intake coverage differs")
            builder=dict(expected_version="1.9.6 build 1719",budget_seconds=240,
                         parent_deadline_utc="2026-12-04T00:00:00Z",session_nonce="1"*32,
                         process_session_ref="2"*32,anchor_sha256=sha(b"fake fixture anchor only"),
                         allow_calibration_pairs=True,pair_design_raw=design,pair_contract_raw=contract_raw,
                         pair_anchor_sha256=sha(b"fake pair fixture anchor only"),storage=storage)
            files=runtime.render_calibration_runtime_files(proposal,contract,envelope,gate,inspected,**builder)
            plan=json.loads(files["pair-plan.json"])
            config=json.loads(files["runtime-config.json"])
            if (len(plan["pairs"])!=5 or config["operationRef"]!=OPERATION or
                    len(config["calibrationStorage"]["sources"])!=10 or plan["selectedGroupRef"]!=GROUP or
                    config["pairPlanSha256"]!=sha(files["pair-plan.json"])):
                raise ValueError("Rendered M51 binding differs")
            # No buffers are installed or executed. Only the abstract content is reported.
            projected_refs=[item["inputRef"] for item in projection["producerPlan"]["groups"][0]["sources"]]
            if projected_refs!=REFS or any(row["fullSHA256PassesOnSameHandle"]!=2 for row in inspected["rows"]):
                raise ValueError("Runtime source identity differs")
            native=(package/"native/native_calibration_runtime_binding.jsh").read_text("utf-8")
            native_count_check=all(test in native for test in ("group.sources.length===5","storage.sources.length===5"))
            if not native_count_check:
                raise ValueError("Native constraint evidence differs")
            report=dict(proposalSha256=PROPOSAL_PIN,originalArchiveSha256=ZIP_PIN,group=GROUP,
                        operationRef=OPERATION,sourceRefs=REFS,frameBytes=total,pairs=[p["inputRefs"] for p in plan["pairs"]],
                        heldFileCount=locks.status()["heldHandles"],verifiedHeaderAndPayloadRows=len(inspected["rows"]),
                        everyFullFileReadTwiceOnSameHandle=True,renderedLeaves=sorted(files),
                        oldPythonProjectionRefusedTen=True,oldNativeBindingRequiresFive=True,
                        otherGroupOrSwappedSourcesRefused=True,launcherEntryChanged=False,
                        nativeExecutions=0,admissionRequested=False,scientificClosures=0)
        finally:
            locks.release()
        if locks.status()["state"]!="RELEASED":
            raise ValueError("Offline test did not release its own locks")
    return report


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True,allow_nan=False))
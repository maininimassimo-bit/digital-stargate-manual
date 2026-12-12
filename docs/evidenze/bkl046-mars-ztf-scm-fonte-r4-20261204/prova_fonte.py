from pathlib import Path
import tempfile

def verify_mutations(module,*,root,admission,acquired,original_raw):
    Need=module["need"]
    with tempfile.TemporaryDirectory(prefix="fault-",dir=root) as temp:
        state=Path(temp)
        for key,data in zip(admission.names,(acquired,acquired,original_raw),strict=True):
            (state/key).write_bytes(data)
        def new(pins=None,directory_id=None,caller=None):
            return module["ReadAuthority"](state,
                directory_id=directory_id if directory_id is not None else module["identity"](state,directory=True),
                reservation=admission.reservation,original=admission.original,guardian=admission.guardian,
                caller_pid=caller if caller is not None else admission.caller_pid,
                record_pins=pins if pins is not None else admission.record_pins)

        def refuse(call,code):
            try:
                call()
            except ValueError as error:
                if str(error)!=code:
                    raise
            else:
                raise ValueError(f"Unexpected acceptance for {code}")

        view=new()
        Need(view.read()==admission.read(),"ZTF_R4_TEST_CLONE_DIFFERS")
        refuse(new({**admission.record_pins,"active.json":"0"*64}).read,"ZTF_R4_RECORD_PIN")
        wrong=list(module["identity"](state,directory=True))
        wrong[1]+=1
        refuse(new(directory_id=wrong).read,"ZTF_R4_REGISTRY_DIRECTORY")
        refuse(new(caller=admission.caller_pid+1).read,"ZTF_R4_ORIGINAL_SCOPE")
        release=state/f"{admission.reservation}-released.json"
        release.write_bytes(b"fixture")
        refuse(view.read,"ZTF_R4_RELEASE_PRESENT")
        release.unlink()
        source=state/"active.json"
        source.unlink()
        source.write_bytes(acquired)
        refuse(view.read,"ZTF_R4_REGISTRY_RECORD_DRIFT")
        with module["open_record"](source):
            api=module["kernel"]
            handle=api.CreateFileW(str(source),0x40000000,7,None,3,0,None)
            if handle!=module["INVALID"]:
                api.CloseHandle(handle)
                raise ValueError("ZTF_R4_SNAPSHOT_WRITER_OPENED")
            Need(module["ct"].get_last_error()==32,"ZTF_R4_SNAPSHOT_SHARE_EXPECTED")
    return 6

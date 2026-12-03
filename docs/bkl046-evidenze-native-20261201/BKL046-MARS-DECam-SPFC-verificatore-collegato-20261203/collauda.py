from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from types import ModuleType, SimpleNamespace
from uuid import uuid4

from verifica_prodotto import OPERATION, bind_product_verifier, checked, digest


def module(path, pin, name):
    contents = checked(path,pin)
    result = ModuleType(name)
    result.__file__ = str(path)
    sys.modules[name] = result
    exec(compile(contents,str(path),"exec"),result.__dict__)
    return result


def main():
    directory, packages, archive, physical = map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    import numpy as np

    assets = archive/"BKL046-MARS-DECam-ingressi-piano-20261203"
    docs = physical/"BKL046-MARS-DECam-XISF-integrita-v1"
    ntfs = physical/"BKL046-MARS-DECam-identita-NTFS-20261203"
    win = module(physical/"BKL046-MARS-DECam-Gaia-preflight-comune-v1"/"custodia_gaia.py",
                 "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d","decam_test_windows")
    safe, api = win.load_windows_io(physical/"BKL051-F06-bootstrap-compose-v1"/"package")
    cust = module(ntfs/"custodia_output.py","34055c22e78753f2c496ca80ef7aeb5fea26be1ca7b1b4d71c6992f935277d90",
                  "custodia_output")
    registry = module(ntfs/"identita_artefatti.py","a134784805a431bae57458282e81362fd70315785b38995562fad550ba09c10c",
                      "identita_artefatti")
    module(physical/"BKL046-MARS-DECam-consenso-pipe-20261203"/"duplex.py",
           "f40d86a5807d55c04c9ad7c6d295e6427d81202a6eb964f14c6c1473088c4e63","duplex")
    pipe = module(ntfs/"spfc_pipe.py","1e260c51636ea6d967e9258d43395caf476b281c0b585d3ec335dbf0f6787991","spfc_pipe")
    decoder = module(docs/"verifica_xisf.py","fb26ff677fa92babc1e9450b13e54420fd03fab385d53c2a49da52c20cbb5126",
                     "verifica_xisf")
    helper = checked(docs/"test_xisf.py","dc076a580737a275d42126a2eb18e3a906a6039c5360e3dcef3576fd92c193f1").decode()
    encoder_code = helper[helper.index("def raw_file("):helper.index("\ndef change(")]
    import struct
    import xml.etree.ElementTree as ET
    encoder = dict(ET=ET,struct=struct,sha256=sha256,NS=decoder.NS,WIDTH=decoder.WIDTH,HEIGHT=decoder.HEIGHT)
    exec(compile(encoder_code,"frozen_xisf_fixture_encoder","exec"),encoder)
    verify = bind_product_verifier(assets,docs/"verifica_xisf.py")

    header, image=decoder.source("Orion",(assets/"Orion-DECam-r-pilot-epoca.fits").read_bytes())
    original=encoder["raw_file"](header,image.astype("<f4").tobytes())
    clipped=encoder["raw_file"](header,np.maximum(image,0).astype("<f4").tobytes())
    assert digest(clipped)!=digest(original) and int(np.count_nonzero(image<0))==3971731
    m20_header,m20_image=decoder.source("M20",(assets/"M20-DECam-r-pilot-epoca.fits").read_bytes())
    m20=encoder["raw_file"](m20_header,m20_image.astype("<f4").tobytes())
    control=verify(dict(field="M20",operation=OPERATION),m20)

    def test(root, product, failure):
        run=root/str(uuid4())
        run.mkdir()
        scope=dict(operation=OPERATION,reservation=run.name,session=2,request=uuid4().hex)
        slots={field:uuid4().hex for field in ("Orion","M20")}
        slot=dict(scope,field="Orion",invocation=slots["Orion"])
        ledger=registry.ArtifactIdentityLedger(run,scope=scope,invocations=slots,assert_live=lambda _:True)
        holder=cust.HeldArtifacts(run,scope=scope,invocations=slots,safe_path=safe,api=api,
                                  assert_live=lambda _:True,attested_identity=ledger.read_identity)
        path=run/"stage-1-calibrated.xisf"
        path.write_bytes(product)
        descriptor="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
        nonce=uuid4().hex
        claim=pipe.canonical(dict(slot,nonce=nonce,descriptorSha256=descriptor,
                                  schema="BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1",
                                  byteLength=len(product),xisfSha256=digest(product)))
        sent=[]
        connection=SimpleNamespace(poll=lambda _:True,recv_bytes=lambda _:claim,send_bytes=sent.append)
        listener=SimpleNamespace(accept=lambda _:connection)
        def check_peer(candidate, field):
            assert candidate is connection and field=="Orion"
        peer=SimpleNamespace(check_spfc=check_peer)
        duplex=pipe.SpfcDuplex(listener,peer,custody=holder,verify_product=verify,nonce=nonce,
                               descriptor_sha256=descriptor,artifact_inventory=ledger)
        started=monotonic()
        try:
            try:
                assert duplex.before_reply(slot,started+2) is True
            except ValueError as exc:
                if str(exc)!=failure or sent:
                    raise
                try:
                    duplex.before_reply(slot,monotonic()+2)
                except ValueError as retry:
                    assert str(retry)=="DECAM_SPFC_PIPE_ORDER",retry
                else:
                    raise AssertionError("Rejected product was retried")
                return dict(outcome=str(exc),proofPublished=False,seconds=monotonic()-started)
            if failure is not None or len(sent)!=1 or int(sent[0][:4],16)!=len(sent[0])-4:
                raise AssertionError("Unexpected proof publication")
            message=json.loads(sent[0][4:])
            assert message["claimSha256"]==digest(claim)
            proof=message["proof"]
            assert proof["samplesCompared"]==8376324 and proof["xisfSha256"]==digest(product)
            return dict(outcome="PROOF_PUBLISHED",proofPublished=True,proof=proof,seconds=monotonic()-started)
        finally:
            holder.release_original(lambda seen:seen==scope)
            path.unlink()
            run.rmdir()

    with TemporaryDirectory(prefix="BKL046-SPFC-callback-",dir=physical) as tmp:
        root=Path(tmp)
        scenarios=dict(orionUnchanged=test(root,original,None),
                       orionClippedWithValidNewHash=test(root,clipped,"XISF_PIXELS_CHANGED"),
                       wrongFieldWithValidHash=test(root,m20,"XISF_OBSERVATION_METADATA"))
    report=dict(schema="BKL046_DECAM_SPFC_ACTUAL_DECODER_CALLBACK_FIXTURE_V1",scenarios=scenarios,
                m20OfflineControl=control,syntheticXisf=True,realNtfsCustody=True,transportSimulated=True,
                usesProductionGate=False,nativePixInsight=False)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()


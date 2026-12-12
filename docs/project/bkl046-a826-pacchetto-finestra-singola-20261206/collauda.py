"""Exercise package preparation on a synthetic, explicitly non-scientific pose."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


def write_json(path,value):
    raw=(json.dumps(value,indent=2)+"\n").encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


def main(runtime,out,receiver=None):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    reader=Path(__file__).with_name("prepara.py")
    m=runpy.run_path(str(reader))
    with tempfile.TemporaryDirectory(prefix="A826-window-package-fixture-",dir=out.parent) as tmp:
        tmp=Path(tmp)
        archive=tmp/"archive"
        archive.mkdir()
        h=fits.Header()
        for key,value in {
            "CTYPE1":"RA---TAN","CTYPE2":"DEC--TAN","CTYPE3":"AWAV",
            "CUNIT1":"deg","CUNIT2":"deg","CUNIT3":"Angstrom",
            "CRPIX1":3.5,"CRPIX2":4.25,"CRPIX3":21.0,"CRVAL1":84.6,"CRVAL2":-69.15,
            "CRVAL3":6568.73876953125,
            "CD1_1":-.000055555555555555,"CD2_2":.000055555555555555,"CD3_3":1.25,
            "CD1_2":0.0,"CD2_1":0.0,"CD1_3":0.0,"CD2_3":0.0,"CD3_1":0.0,"CD3_2":0.0,
        }.items():
            h[key]=value
        rng=np.arange(41*9*8,dtype=np.float32).reshape(41,9,8)
        fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(rng,h,name="DATA"),
                      fits.ImageHDU(np.ones_like(rng),h,name="STAT")]).writeto(archive/m["CUBE"])
        wave=np.arange(6553,6584,dtype=np.float32)
        n=len(wave)
        header=fits.Header()
        header["CTYPE1"]="RA---TAN"
        header["CTYPE2"]="DEC--TAN"
        header["EXPTIME"]=600.0
        table=[fits.PrimaryHDU(header=header)]
        coordinates={"xpos":np.linspace(-.001,.001,n,dtype=np.float32),
                     "ypos":np.linspace(.001,-.001,n,dtype=np.float32)}
        columns=coordinates|{"lambda":wave,"data":np.arange(n,dtype=np.float32),
                              "stat":np.ones(n,dtype=np.float32),"dq":np.zeros(n,dtype=np.int32),
                              "origin":np.full(n,(4<<6)|7,dtype=np.int32)}
        for name,value in columns.items():
            extension=fits.ImageHDU(value,name=name)
            if name in coordinates:
                extension.header["BUNIT"]="rad"
            table.append(extension)
        fits.HDUList(table).writeto(archive/m["TABLE"])
        products={k:{"sha256":m["digest"](archive/k),"bytes":(archive/k).stat().st_size} for k in (m["CUBE"],m["TABLE"])}
        products[m["CUBE"]]["shapeZYX"]=[41,9,8]
        stage=m["STAGES"][0]
        baseline={"stage":stage,"archiveContentVerified":True,"verifiedInputIfus":24,
                  "counterDelta":{"oom_kill":0},"products":products}
        receipt=write_json(archive/m["RECEIPT"],baseline)
        compare=tmp/"full-compare.json"
        cmp={"raw":stage.removesuffix("_pst"),"archiveReceiptSha256":receipt,
             "candidateSha256":products[m["CUBE"]]["sha256"]}
        comparison=write_json(compare,cmp)
        positive=tmp/"positive"
        clone=tmp/"clone"
        make=m["prepare"]
        ok=make(runtime,archive,1,receipt,compare,comparison,positive)
        repeat=make(runtime,archive,1,receipt,compare,comparison,clone)
        def semantic(r):
            excluded={"windowTableSha256","windowTableReportSha256","wcs"}
            result={k:v for k,v in r.items() if k not in excluded}
            result["wcs"]={k:v for k,v in r["wcs"].items() if k!="sha256"}
            return result
        assert semantic(ok)==semantic(repeat) and ok["windowTableRows"]==19
        assert ok["wcs"]["selectedFullZeroBasedPlanes"]==list(range(15,26))
        assert ok["wcs"]["verifiedWorldCoordinateCount"]==99
        assert ok["recipeExecuted"] is ok["scientificEquivalenceVerified"] is False
        assert "--format=Cube" in ok["recipeOptions"] and "--format=sdpCube" not in ok["recipeOptions"]
        for filename in ("output-wcs.fits","reduced-window.fits"):
            with fits.open(positive/filename,checksum=True) as a, fits.open(clone/filename,checksum=True) as b:
                for x,y in zip(a,b,strict=True):
                    assert x.verify_checksum()==y.verify_checksum()==1
                    keys=lambda h:[(c.keyword,c.value,c.comment) for c in h.cards if c.keyword not in {"CHECKSUM","DATASUM"}]
                    assert keys(x.header)==keys(y.header) and np.array_equal(x.data,y.data)
        def cut_proof(path):
            return {k:v for k,v in json.loads((path/"window-table.json").read_bytes()).items() if k!="outputSha256"}
        assert cut_proof(positive)==cut_proof(clone)
        receiver_report=None
        if receiver:
            gate=runpy.run_path(str(receiver))["verify_package"]
            rx_failures={}
            rx_receipt=positive/"consegna-finestra.json"
            rx_sha=m["digest"](rx_receipt)
            checked=gate(positive,rx_sha,stage)
            assert checked["memberCount"]==5 and checked["recipeOptions"]==ok["recipeOptions"]

            def rx_reject(want,operation):
                try:
                    operation()
                except ValueError as exc:
                    assert want in str(exc),str(exc)
                    rx_failures[want]=True
                else:
                    raise AssertionError(f"Unexpected receiver acceptance {want}")

            rx_reject("PACKAGE_RECEIPT_DIGEST_DIFFERS",lambda:gate(positive,"b"*64,stage))
            rx_reject("PACKAGE_STAGE_DIFFERS",lambda:gate(positive,rx_sha,m["STAGES"][1]))
            rx_reject("INCOMPLETE_OR_UNEXPECTED_INPUTS",lambda:gate(archive,rx_sha,stage))
            tampered=clone/"reduced-window.fits"
            content=tampered.read_bytes()
            tampered.write_bytes(b"X"+content[1:])
            rx_reject("PACKAGE_MEMBER_DIGEST_DIFFERS",lambda:gate(clone,m["digest"](clone/"consegna-finestra.json"),stage))
            tampered.write_bytes(content)
            downgraded=repeat|{"recipeOptions":["--format=sdpCube" if opt=="--format=Cube" else opt
                                             for opt in ok["recipeOptions"]]}
            new_sha=write_json(clone/"consegna-finestra.json",downgraded)
            rx_reject("PACKAGE_RECIPE_OPTIONS_DIFFERS",lambda:gate(clone,new_sha,stage))
            receiver_report={"checkedMembers":checked["memberCount"],"rejections":rx_failures,
                             "receiverSha256":m["digest"](receiver),"installedRuntimeChecked":False}
        failures={}

        def reject(label,message,action):
            try:
                action()
            except ValueError as err:
                assert message in str(err),str(err)
                assert not (tmp/label).exists()
                failures[label]=True
            else:
                raise AssertionError(f"Accepted {label}")

        reject("wrong-pose","Archive stage",lambda:make(runtime,archive,2,receipt,compare,comparison,tmp/"wrong-pose"))
        reject("wrong-receipt","Archive receipt fingerprint",lambda:make(
            runtime,archive,1,"0"*64,compare,comparison,tmp/"wrong-receipt"))
        reject("wrong-comparison","Full comparison receipt fingerprint",lambda:make(
            runtime,archive,1,receipt,compare,"0"*64,tmp/"wrong-comparison"))
        wrong_compare=tmp/"wrong-compare.json"
        bad=write_json(wrong_compare,cmp|{"candidateSha256":"a"*64})
        reject("wrong-cube-link","Full-cube comparison binding",lambda:make(
            runtime,archive,1,receipt,wrong_compare,bad,tmp/"wrong-cube-link"))
        corrupted=archive/m["TABLE"]
        with corrupted.open("r+b") as f:
            f.seek(-1,2)
            f.write(b"X")
        reject("wrong-table","Frozen input hash mismatch",lambda:make(
            runtime,archive,1,receipt,compare,comparison,tmp/"wrong-table"))
    result={"schema":"BKL046_A826_WINDOW_PACKAGE_SYNTHETIC_QUALIFICATION_V1",
            "packageBuilderSha256":sha256(reader.read_bytes()).hexdigest(),"fixtureSynthetic":True,
            "receiverFixture":receiver_report,"deterministicSciencePayloads":True,"fitsChecksumTimestampsPreserved":True,"accepted":semantic(ok),"rejected":failures,"regeneratedCubeUsed":False,
            "nativeRecipeExecuted":False,"scientificClosure":False}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
from hashlib import sha256
from conferma import wire

def h(raw):
    return sha256(raw).hexdigest()

def transcript(scope, original, invocation, mode):
    common={**{key:scope[key] for key in
        ("operation","request","reservation","session","nonce","descriptorSha256")},"field":"M20","invocation":invocation}
    continuation=wire(dict(common,schema="BKL046_ZTF_M20_CONTINUATION_START_V1",sequence=2,
        orionProofSha256="a"*64,treatmentSha256="b"*64,grantSha256="c"*64))
    common["continuationStartSha256"]=h(continuation)

    def pin(index,digest):
        return dict(objectId=f"ntfs:{1:016x}:{index:032x}",byteLength=256,sha256=digest*64)

    claim=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_CLAIM_V2",attempted=True,
        modelValid=False,unexpectedModelFile=False,treatmentPublished=False,startOrdinal=1,endOrdinal=2,
        artifacts=dict(before=pin(1,"a"),after=pin(2,"a"),console=pin(3,"b"))))
    receipt=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_V2",
        claimSha256=h(claim),outcome="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"))
    readback=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",
        receiptSha256=h(receipt) if mode!="badReadback" else "0"*64))
    return wire(dict(original,schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3",
        continuation=continuation.decode("ascii"),claim=claim.decode("ascii"),receipt=receipt.decode("ascii"),
        readback=readback.decode("ascii"),signedBindingSha256=scope["bindingSha256"]))


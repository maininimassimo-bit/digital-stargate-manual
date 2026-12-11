from hashlib import sha256
from pathlib import Path

here=Path(__file__).parent
source=Path("O:/BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207/replica/custodia_ztf.py")
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea"
text=raw.decode().replace("\r\n","\n")
anchor="    def verify_stage(self,slot):"
assert text.count(anchor)==1
addition='''    def reread_pinned(self,slot,name,pin):
        """Read again on the existing original handle without consuming a stage reservation."""
        need(self.stage_pin(slot,name)==pin,"ZTF_ARTIFACT_REREAD_PIN")
        return self._read_held(slot,(slot["field"],name),pin["byteLength"],pin["sha256"],record=False)

'''
text=text.replace("def _read_held(self,slot,key,size,pin):","def _read_held(self,slot,key,size,pin,*,record=True):")
text=text.replace("        self._verified[key]=(size,pin)","        if record:\n            self._verified[key]=(size,pin)")
(here/"custodia_ztf.py").write_bytes(text.replace(anchor,addition+anchor).encode())

from hashlib import sha256
from pathlib import Path
import sys

source=Path(sys.argv.pop(1))
raw=source.read_bytes()
if sha256(raw).hexdigest()!="83e0672c058de060c0dd12dffb612f8210bb189241059a7f054c39db94e70ff9":
    raise ValueError("Pinned CDN extractor differs")
text=raw.decode("utf-8").replace("\r\n","\n")
start=text.index('            fields=(')
end=text.index('            raw=db.execute',start)
text=text[:start]+'            fields=("source_id","solution_id","bp_standard_deviation","rp_standard_deviation")\n'+text[end:]
start=text.index('        for band in ("bp","rp"):')
end=text.index('        record["source_id"]',start)
text=text[:start]+text[end:]
text=text.replace("BKL046_M42_DR4_XP_CDN_SPECTRA_V1","BKL046_M42_DR4_XP_STANDARD_DEVIATIONS_V1")
scope={"__file__":str(source),"__name__":"pinned_xp_extractor"}
exec(compile(text,str(source),"exec"),scope)
scope["main"]()
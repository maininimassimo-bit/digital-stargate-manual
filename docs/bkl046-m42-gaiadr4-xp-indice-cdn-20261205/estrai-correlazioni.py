"""Retrieve the full coefficient correlations alongside the archived M42 XP data."""
from hashlib import sha256
from pathlib import Path
import ssl
from time import sleep
from urllib.error import URLError

HERE=Path(__file__).parent
BASE=HERE/"estrai.py"
BASE_PIN="83e0672c058de060c0dd12dffb612f8210bb189241059a7f054c39db94e70ff9"


def retry(read):
    def attempt(*args):
        for delay in (1, 2, 4):
            try:
                return read(*args)
            except (ssl.SSLError, TimeoutError, URLError, ConnectionError):
                sleep(delay)
        return read(*args)
    return attempt


def main():
    raw=BASE.read_bytes()
    if sha256(raw).hexdigest()!=BASE_PIN:
        raise ValueError("Pinned CDN extractor differs")
    text=raw.decode("utf-8").replace("\r\n","\n")
    for old,new in (
        ('"bp_coefficient_errors","bp_n_relevant_bases"','"bp_coefficient_errors","bp_coefficient_correlations","bp_n_relevant_bases"'),
        ('"rp_coefficients","rp_coefficient_errors","rp_n_relevant_bases"','"rp_coefficients","rp_coefficient_errors","rp_coefficient_correlations","rp_n_relevant_bases"'),
        ('                for a,b in merged:','                for a,b in ((start,min(b,start+4*1024**2)) for a,b in merged for start in range(a,b,4*1024**2)):'),
        ('            if not all(len(seq)==n for seq in required):',
         '            if not all(len(seq)==n for seq in required) or len(record[f"{band}_coefficient_correlations"])!=n*(n-1)//2:'),
        ('    index=json.loads(index_raw)','    methods["range_read"]=retry(methods["range_read"])\n    index=json.loads(index_raw)'),
        ('"coefficientCorrelationsRetrieved":False','"coefficientCorrelationsRetrieved":True'),
    ):
        if text.count(old)!=1:
            raise ValueError(f"Extractor anchor differs: {old}")
        text=text.replace(old,new)
    scope={"__file__":str(BASE),"__name__":"pinned_xp_extractor","retry":retry}
    exec(compile(text,str(BASE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()
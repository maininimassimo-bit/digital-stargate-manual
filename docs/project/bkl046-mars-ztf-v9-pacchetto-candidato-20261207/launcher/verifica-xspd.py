"""Independently verify the isolated filter database before and after ZTF import."""
from base64 import b64decode, b64encode
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.pixinsight.com/xspd}"
FACTORY = "f74d3f6dbfe4e23a6a0dc6211a91b2e0e2de1733b3a6f4bde764fe571795d372"
FRAGMENT = "88bc5c5e97a7dcf91de3dc56fa9c75c75ea7f58a6e7cf5ff195bbd129a857007"
FILTER = "BKL046 ZTF r SVO Relative v1"
QE = "Ideal QE curve"
CAP = 1024**2
INSTALLED = Path("C:/Program Files/PixInsight/library/filters.xspd")
SOURCE = Path("O:/BKL046-MARS-ZTF-SPFC-preflight-v1/curva/BKL046-ZTF-r-v1.xspd")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def catalog(raw):
    need(0 < len(raw) <= CAP and b"<!DOCTYPE" not in raw.upper() and b"<!ENTITY" not in raw.upper(),
         "ZTF_PROFILE_EXPORT_SIZE_OR_TYPE")
    root = ET.fromstring(raw)
    need(root.tag == NS+"xspd" and root.get("version") == "1.0", "ZTF_PROFILE_XML")
    values = {}
    for entry in root:
        if entry.tag == NS+"CreationTime":
            continue
        need(entry.tag == NS+"Filter" and len(entry) == 0, "ZTF_PROFILE_XML")
        attrs = dict(entry.attrib)
        key = (attrs.get("name"), attrs.get("channel", ""))
        need(key[0] and key not in values, "ZTF_PROFILE_DUPLICATE_OR_MISSING")
        points = tuple(Decimal(token) for token in attrs.pop("data").split(","))
        need(len(points) >= 4 and len(points)%2 == 0 and all(token.is_finite() for token in points),
             "ZTF_PROFILE_POINTS")
        values[key] = (attrs, points)
    return values


def before_check(factory, before, fragment):
    need(digest(factory) == FACTORY and digest(fragment) == FRAGMENT, "ZTF_PROFILE_SOURCE_PIN")
    baseline, wanted = catalog(factory), catalog(fragment)
    need(catalog(before) == baseline and set(wanted) == {(FILTER,"R")} and not set(wanted)&set(baseline),
         "ZTF_PROFILE_BASELINE_OR_FRAGMENT")
    qe = baseline[(QE,"Q")][1]
    measured = wanted[FILTER,"R"][1]
    need(len(measured) == 6406 and all(0 <= value <= 1 for value in measured[1::2])
         and measured[1] == measured[-1] == 0
         and all(left < right for left,right in zip(measured[::2], measured[2::2]))
         and all(value == 1 for value in qe[1::2]), "ZTF_PROFILE_SPECTRA")
    return baseline, wanted


def semantic_digest(entries):
    data = [[key, attrs, [str(value.normalize()) if value else "0" for value in points]]
            for key, (attrs, points) in sorted(entries.items())]
    return digest(json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",",":")).encode("ascii"))


def after_check(factory, before, after, fragment):
    baseline, wanted = before_check(factory, before, fragment)
    obtained = catalog(after)
    need(obtained == (baseline | wanted), "ZTF_PROFILE_CATALOG_READBACK")
    qe = obtained[QE,"Q"][1]
    measured = obtained[FILTER,"R"][1]
    need(qe[0] <= measured[0] < measured[-2] <= qe[-2], "ZTF_PROFILE_QE_SUPPORT")
    return dict(baselineCatalogSha256=digest(before),readbackCatalogSha256=digest(after),
                spectralFragmentSha256=digest(fragment),grayFilterName=FILTER,deviceQECurveName=QE,
                factoryFiltersPreserved=len(baseline),curveSamples=len(measured)//2,qeUnitary=True,
                semanticCatalogSha256=semantic_digest(obtained))


def verify_effective_export(factory, before, merged, fragment, prior):
    observed = after_check(factory, before, merged, fragment)
    need(type(prior) is dict and set(prior) == set(observed)
         and all(prior[key] == observed[key] for key in observed if key != "readbackCatalogSha256"),
         "ZTF_PROFILE_EXPORT_DRIFT")
    return True


def fixture(factory, fragment):
    baseline = ET.fromstring(factory)
    row = ET.fromstring(fragment).find(NS+"Filter")
    baseline.append(row)
    merged = ET.tostring(baseline,encoding="utf-8")
    qe = next(item for item in baseline if item.get("name") == QE)
    qe.set("data",qe.get("data").replace("1,1,500,1","1,0.9,500,1",1))
    changed = ET.tostring(baseline,encoding="utf-8")
    reexport = ET.fromstring(merged)
    reexport.find(NS+"CreationTime").text="2026-12-07T12:00:00.000Z"
    remarshaled = ET.tostring(reexport,encoding="utf-8")
    return {key:b64encode(value).decode() for key,value in
            dict(baseline=factory,fragment=fragment,readback=merged,altered=changed,regenerated=remarshaled).items()}


if __name__ == "__main__":
    mode=sys.argv[1]
    factory, fragment = INSTALLED.read_bytes(), SOURCE.read_bytes()
    if mode == "fixture":
        before_check(factory,factory,fragment)
        output=fixture(factory,fragment)
    else:
        props={key:b64decode(value,validate=True) for key,value in json.load(sys.stdin).items()}
        try:
            if mode == "before":
                before_check(factory,props["before"],props["fragment"])
                proof=True
            elif mode == "after":
                proof=after_check(factory,props["before"],props["after"],props["fragment"])
            elif mode == "live":
                proof=verify_effective_export(factory,props["before"],props["after"],props["fragment"],json.loads(props["receipt"]))
            else:
                raise ValueError("Unsupported fixture mode")
        except (ValueError, KeyError, ET.ParseError) as err:
            output={"error":str(err)}
        else:
            output={"proof":proof}
    print(json.dumps(output))

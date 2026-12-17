"""Read an existing private GitHub delivery and verify the historical v571 capsule."""
import argparse
from contextlib import redirect_stdout
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile

NAME="BKL046-v571-v1146-capsula-locale.zip"
CAPSULE="16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
ZIP_BYTES=35754463
INNER="7b11789d0616b54cb002c506f0bd2c4e4cfb123a0569f8c409a09da67b2e567e"
INNER_BYTES=1153824341
CHECKER="996be9a9c2eb340e47a7b02642990054b608cdfb2aaed5d041ce2e4d734f492b"
REPO=re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
DIGEST=re.compile(r"[0-9a-f]{64}")


def pack(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode("utf-8")


def digest(raw):
    return sha256(raw).hexdigest()


def file_sha(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def pin_repository(repo, repo_id):
    if not REPO.fullmatch(repo) or type(repo_id) is not int or repo_id<=0:
        raise ValueError("Invalid repository identity")


class GitHub:
    def get(self, endpoint, *options):
        return json.loads(subprocess.check_output(["gh","api",endpoint,*options],timeout=45))

    def pages(self,endpoint):
        data=self.get(endpoint+"?per_page=100","--paginate","--slurp")
        if not isinstance(data,list) or any(not isinstance(page,list) for page in data):
            raise ValueError("Unexpected paginated GitHub result")
        return [item for page in data for item in page]

    def download(self,repo,asset,target):
        with target.open("xb") as stream:
            subprocess.run(["gh","api","-H","Accept: application/octet-stream",
                f"repos/{repo}/releases/assets/{asset}"],stdout=stream,check=True,timeout=180)


def observe(github,repo,repo_id):
    pin_repository(repo,repo_id)
    prefix=f"repos/{repo}"
    meta=github.get(prefix)
    actual=(meta["id"],meta["full_name"].casefold(),meta["private"],meta["visibility"],meta["archived"])
    if actual!=(repo_id,repo.casefold(),True,"private",False):
        raise ValueError("Private destination identity or visibility differs")
    return dict(repositoryId=repo_id,visibility=meta["visibility"],ownerId=meta["owner"]["id"],
        collaborators=sorted([r["id"],r["role_name"]] for r in github.pages(prefix+"/collaborators")),
        pendingInvitations=sorted(r["id"] for r in github.pages(prefix+"/invitations")),
        deployKeys=sorted(r["id"] for r in github.pages(prefix+"/keys")))


def asset_record(github,repo,release,asset):
    response=github.get(f"repos/{repo}/releases/{release}")
    if response["id"]!=release or response["draft"]:
        raise ValueError("Expected an existing non-draft release")
    hits=[row for row in response["assets"] if row["name"]==NAME]
    if len(hits)!=1:
        raise ValueError("Expected exactly one named capsule")
    hit,=hits
    if (hit["id"],hit["size"],hit["state"],hit["url"])!=(
                asset,ZIP_BYTES,"uploaded",f"https://api.github.com/repos/{repo}/releases/assets/{asset}"):
        raise ValueError("Asset identity, size or state differs")
    if hit.get("digest") not in (None,"sha256:"+CAPSULE):
        raise ValueError("Reported asset digest differs")
    return dict(id=asset,size=hit["size"],updated=hit["updated_at"],reportedDigest=hit.get("digest"))


def verify_capsule(path, checker, scratch):
    if path.stat().st_size!=ZIP_BYTES or file_sha(path)!=CAPSULE:
        raise ValueError("Readback capsule bytes differ from the historical v571 pin")
    source=checker.read_bytes()
    if digest(source)!=CHECKER:
        raise ValueError("Historical verifier does not match")
    verified={"__name__":"pinned_v571_checker"}
    exec(compile(source,str(checker),"exec"),verified)
    control=scratch/"verifica-capsula.json"
    with redirect_stdout(io.StringIO()):
        verified["verify"](path,control)
    facts=json.loads(control.read_bytes())
    main=facts["verifiedMembers"]["objects/Conoscenza-PixInsight-v1.146.json"]
    if (facts["zipSha256"]!=CAPSULE or facts["zipBytes"]!=ZIP_BYTES
            or main!={"bytes":INNER_BYTES,"sha256":INNER}
            or facts["verifiedPublisherObjects"]!=20 or facts["verifiedReusedDependencies"]!=6
            or facts["verifiedControlFiles"]!=5 or facts["scientificClosures"]!=0):
        raise ValueError("Historical inventory verification differs")
    return dict(capsuleSha256=CAPSULE,capsuleBytes=ZIP_BYTES,
                knowledgeSha256=INNER,knowledgeBytes=INNER_BYTES,
                historicalVerifierSha256=CHECKER,publisherObjects=20,dependencies=6,controlFiles=5)


def readback(github,repo,repo_id,release,asset,expected_audience,checker,out):
    if min(release,asset)<=0 or not DIGEST.fullmatch(expected_audience):
        raise ValueError("Invalid release, asset or audience fingerprint")
    before=observe(github,repo,repo_id)
    if digest(pack(before))!=expected_audience:
        raise ValueError("Observed audience differs from the expected scope")
    saved=asset_record(github,repo,release,asset)
    if out.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as loc:
        temp=Path(loc)
        capsule=temp/NAME
        github.download(repo,asset,capsule)
        integrity=verify_capsule(capsule,checker,temp)
    after=observe(github,repo,repo_id)
    if after!=before or asset_record(github,repo,release,asset)!=saved:
        raise ValueError("Audience or asset metadata changed during readback")
    receipt=dict(schema="BKL046_V571_PRIVATE_GITHUB_READBACK_V1",historicalV571Readback=True,
        repositoryId=repo_id,releaseId=release,assetId=asset,audienceSha256=expected_audience,
        integrity=integrity,scientificClosures=0)
    with out.open("xb") as stream:
        stream.write(pack(receipt))
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__)
    actions=p.add_subparsers(dest="action",required=True)
    inspect=actions.add_parser("inspect")
    verify=actions.add_parser("verify")
    for action in (inspect,verify):
        action.add_argument("repo")
        action.add_argument("repository_id",type=int)
    verify.add_argument("release",type=int)
    verify.add_argument("asset",type=int)
    verify.add_argument("audience_sha256")
    verify.add_argument("checker",type=Path)
    verify.add_argument("out",type=Path)
    args=p.parse_args()
    g=GitHub()
    if args.action=="inspect":
        state=observe(g,args.repo,args.repository_id)
        releases=g.pages(f"repos/{args.repo}/releases")
        result=dict(schema="BKL046_V571_PRIVATE_GITHUB_INSPECTION_V1",
            audienceSha256=digest(pack(state)),collaborators=len(state["collaborators"]),
            pendingInvitations=len(state["pendingInvitations"]),deployKeys=len(state["deployKeys"]),
            releases=len(releases),matchingAssets=sum(row["name"]==NAME for r in releases for row in r["assets"]),
            authorizesUpload=False,historicalV571Readback=False)
    else:
        result=readback(g,args.repo,args.repository_id,args.release,args.asset,args.audience_sha256,
                        args.checker,args.out)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()

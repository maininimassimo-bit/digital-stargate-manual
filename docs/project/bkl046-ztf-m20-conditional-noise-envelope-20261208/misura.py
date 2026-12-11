import hashlib
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, path.name)
    return raw


def once(source, old, new):
    require(source.count(old)==1, "simulation anchor")
    return source.replace(old,new)


def simulate_exposure(np, first, second, n, seed):
    all_ids = np.concatenate([first[0].ravel(),second[0].ravel()])
    unique, first_at, inverse = np.unique(all_ids,return_index=True,return_inverse=True)
    require(len(unique)>0,"simulation pixels")
    flat_variances = np.concatenate([first[2].ravel(),second[2].ravel()])
    sd = np.sqrt(flat_variances[first_at])
    require(np.max(np.abs(flat_variances-sd[inverse]**2)) < 1e-8,"shared pixel variance")
    idx = np.split(inverse,[first[0].size])
    idx = [x.reshape(pack[0].shape) for x,pack in zip(idx,(first,second),strict=True)]
    generator=np.random.default_rng(seed)
    result=[]
    for start in range(0,n,16):
        batch=min(16,n-start)
        draws=generator.standard_normal((len(unique),batch))*sd[:,None]
        variances=[]
        for pack,indices in zip((first,second),idx,strict=True):
            z=np.einsum("ij,ijk->ik",pack[1],draws[indices])
            variances.append(np.var(z,axis=0))
        result.append(variances[1]-variances[0])
    return np.concatenate(result)


def main(root,data,model,cross,cross_local,reference,noise,local,previous,prop,output):
    protocol_raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(protocol_raw)
    known=pinned(prop/"riscontro.json",cfg["propagationReportSha256"])
    reference_proof=json.loads(known)
    pinned(prop/"protocollo.json",cfg["propagationProtocolSha256"])
    numerator=prop/"misura.py"
    source=pinned(numerator,cfg["propagatorSha256"]).decode()
    source=once(source,
        "    return expected(np, np.array(ids).T, weights, np.array(values).T)",
        "    pack = np.array(ids).T, weights, np.array(values).T\n"
        "    return (*expected(np, *pack), pack)")
    source=once(source,"        step_values = {}","        step_values = {}\n        pack_by_step = {}")
    source=once(source,
        "            step_values[str(step)] = dict(predictedShotDifferenceDn2=after[0]-before[0],",
        "            pack_by_step[step] = before[2], after[2]\n"
        "            step_values[str(step)] = dict(predictedShotDifferenceDn2=after[0]-before[0],")
    source=once(source,'        observed = values["convolved_secondMoment"]["contrastDn2"]',
        '        observed = values["convolved_secondMoment"]["contrastDn2"]\n'
        '        simulation(pair,threshold,np,pack_by_step,predicted,observed)')
    outputs, group_draws = [], {"lunar":[],"control":[]}
    def simulation(pair,threshold,np,pack_by_step,expected,observed):
        if threshold != cfg["massThreshold"]:
            return
        sides=[]
        for i,k in enumerate(("baseline","comparison")):
            key=f"{cfg['seedNamespace']}|{pair[k]}".encode()
            seed=int.from_bytes(hashlib.sha256(key).digest()[:16],"big")
            sides.append(simulate_exposure(np,pack_by_step[1][i],pack_by_step[2][i],
                                           cfg["simulationCount"],seed))
        draws=sides[1]-sides[0]
        centered=draws-expected
        mean=float(np.mean(draws))
        se=float(np.std(draws,ddof=1)/np.sqrt(len(draws)))
        require(abs(mean-expected)<6*se,"simulation/analytic mean sanity")
        group_draws[pair["group"]].append(centered)
        residual=observed-expected
        outputs.append(dict(group=pair["group"],year=pair["year"],baseline=pair["baseline"],
                            comparison=pair["comparison"],expectedDn2=expected,
                            observedDn2=observed,observedResidualDn2=residual,
                            simulatedMeanDn2=mean,simulatedMeanSE=se,
                            centeredEnvelopeDn2=np.quantile(centered,[.025,.50,.975]).tolist(),
                            absoluteExceedanceCount=int(np.sum(np.abs(centered)>=abs(residual)))))
    universe=dict(__name__="observed_propagation",simulation=simulation)
    exec(compile(source,str(numerator),"exec"),universe)
    call_root=root/(output.stem+"-parent")
    call_root.mkdir()
    with (call_root/"protocollo.json").open("xb") as f:
        f.write((prop/"protocollo.json").read_bytes())
    run=root/(output.stem+"-propagation.json")
    universe["main"](call_root,data,model,cross,cross_local,reference,noise,local,previous,run)
    require(run.read_bytes()==known,"propagation replay")
    np = __import__("numpy")
    summary={}
    for group, simulations in group_draws.items():
        subset=[r for r in outputs if r["group"]==group]
        require(len(subset)==reference_proof["summaries"]["0.95"][group]["eligible"],"cohort")
        ensemble=np.median(np.stack(simulations),axis=0)
        observed=float(np.median([r["observedResidualDn2"] for r in subset]))
        summary[group]=dict(eligible=len(subset),observedMedianResidualDn2=observed,
            conditionalMedianEnvelopeDn2=np.quantile(ensemble,[.025,.50,.975]).tolist(),
            absoluteExceedanceCount=int(np.sum(np.abs(ensemble)>=abs(observed))),
            simulations=len(ensemble))
    report=dict(schema="BKL046_M20_CONDITIONAL_NOISE_ENVELOPE_RESULT_V1",
                protocolSha256=hashlib.sha256(protocol_raw).hexdigest(),exactReplay=True,
                summary=summary,pairs=outputs,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
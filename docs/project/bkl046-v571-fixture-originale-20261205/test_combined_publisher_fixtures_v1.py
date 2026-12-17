"""Real publisher integration on isolated F-only fixtures; no production globals reused."""
from pathlib import Path
from contextlib import redirect_stdout
import hashlib,importlib.util,io,json
W=Path(__file__).resolve().parent;D=W/'combined-publisher-fixtures-v1';D.mkdir(exist_ok=False)
source=W/'commit_study_increment_multistore_fstaging_v4.py'
spec=importlib.util.spec_from_file_location('fixture_publisher',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):
    with p.open('x') as f:json.dump(obj,f,indent=2)
results=[]
for case in ['success_three_locations','collision_before_stage','wrong_knowledge_parent_before_stage']:
    root=D/case;root.mkdir();work=root/'work';out=root/'study';mirror=root/'mirror';knowledge=root/'knowledge'
    for folder in [work,out,mirror,knowledge]:folder.mkdir()
    for key,value in {'ROOT':root,'WORK':work,'OUT':out,'MIRROR':mirror,'KNOWLEDGE':knowledge,'REG':root/'registry.json','CANON':root}.items():setattr(module,key,value)
    write(knowledge/'old-knowledge.json',{'fixture':True});old=knowledge/'old-knowledge.json'
    matrix={'rows':[{'kind':'fixture','id':'one','scientificAdmission':False}],'supplementalEvidence':[]}
    for folder in [out,mirror]:write(folder/'Matrice-lacune-ripresa-v570.json',matrix)
    manifest={'schemaVersion':'DSG_PI_MULTISTORE_MANIFEST_V1','artifacts':[
        {'filename':'Matrice-lacune-ripresa-v570.json','sha256':sha(out/'Matrice-lacune-ripresa-v570.json'),'locations':{'study':str(out/'Matrice-lacune-ripresa-v570.json'),'mirror':str(mirror/'Matrice-lacune-ripresa-v570.json')}},
        {'filename':'old-knowledge.json','sha256':sha(old),'locations':{'knowledge':str(old)}}]}
    for folder in [out,mirror]:write(folder/'Manifest-ripresa-v570.json',manifest)
    parent=mirror/'Manifest-ripresa-v570.json';registry={'latestKnowledgeFile':str(old),'knowledgeReconciliation':{'sha256':sha(old)},'resumeStudyEvents':[{'manifest':parent.name,'manifestAbsolutePath':str(parent),'manifestSha256':sha(parent)}]}
    write(module.REG,registry);before=sha(module.REG)
    names=['new-knowledge.json','new-rules.json','new-verification.json']
    for name in names:write(work/name,{'fixture':True,'completeStudy':False})
    artifacts=[{'name':name,'path':str(work/name),'sha256':sha(work/name)} for name in names]
    kp={'knowledgeName':names[0],'rulesName':names[1],'verificationName':names[2],'parentKnowledgeName':old.name,'parentKnowledgeSha256':sha(old)}
    if case=='collision_before_stage':artifacts.append({'name':'Matrice-lacune-ripresa-v570.json','path':str(out/'Matrice-lacune-ripresa-v570.json'),'sha256':sha(out/'Matrice-lacune-ripresa-v570.json')})
    if case=='wrong_knowledge_parent_before_stage':kp['parentKnowledgeName']='wrong.json'
    job={'version':571,'expectedRegistrySha256':before,'date':'2026-10-14','registryBackup':'backup.json','artifacts':artifacts,'knowledgePublication':kp,'rowPatches':[]}
    path=work/'job.json';write(path,job)
    captured=io.StringIO();error=None
    try:
        with redirect_stdout(captured):module.publish(path)
    except AssertionError as exc:error=str(exc)
    if case=='success_three_locations':
        assert error is None
        for name in names[:2]:assert sha(knowledge/name)==sha(out/name)==sha(mirror/name)==sha(work/name)
        after=json.loads(module.REG.read_text());assert after['latestKnowledgeFile']==str(knowledge/names[0]);assert after['knowledgeReconciliation']['sha256']==sha(knowledge/names[0])
        m=json.loads((mirror/'Manifest-ripresa-v571.json').read_text());entry=next(e for e in m['artifacts'] if e['filename']==names[0]);assert len(entry['locations'])==3
        assert json.loads((mirror/'Matrice-lacune-ripresa-v571.json').read_text())['rows']==matrix['rows']
    else:
        assert error is not None and sha(module.REG)==before and not (work/'study-stage-v571').exists()
        assert not (knowledge/names[0]).exists()
    results.append({'case':case,'passed':True,'stageCreated':(work/'study-stage-v571').exists(),'registryChanged':sha(module.REG)!=before})
result={'status':'PASS_ISOLATED_PUBLISHER_INTEGRATION','cases':results,'productionRegistryTouched':False,'publisherSha256':sha(source),'scientificAdmission':False}
write(W/'Verifica-publisher-combinato-fixture-v1.json',result);print(json.dumps(result))

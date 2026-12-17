'use strict';
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [python,archive]=process.argv.slice(2);
const source=[
    'import hashlib,json,sys,zipfile',
    'from pathlib import Path',
    'path=Path(sys.argv[1])',
    'with path.open("rb") as stream: digest=hashlib.file_digest(stream,"sha256").hexdigest()',
    'if digest!="e901aa1692944bca6dd24a6f89de1b1e3e015dd908598b3dde828bf4cae8a661": raise ValueError("archive pin")',
    'prefix="BKL046-MARS-roundtrip-qualifica-runtime-v10/"',
    'with zipfile.ZipFile(path) as z: print(json.dumps({"launcher":z.read(prefix+"operativo.cjs").decode(),"python":json.loads(z.read(prefix+"rilettura-2/manifest-runtime.json"))["python"]}))'
].join('\n');
const material=JSON.parse(execFileSync(python,['-I','-S','-B','-c',source,archive],
    {encoding:'utf8',timeout:30000,maxBuffer:8388608,windowsHide:true}));
const start=material.launcher.indexOf('function verifyPythonAcl(folders,files){');
const end=material.launcher.indexOf('\nfunction verifiedState(spec){',start+1);
if(start<0||end<=start)throw Error('Missing reviewed helper');
const acl=material.launcher.slice(start,end);
const verify=vm.compileFunction(acl+'\nreturn verifyPythonAcl;',['path','execFileSync'])(path,execFileSync);
const pythonRoot=path.normalize(material.python.root);
const packageRoot=path.dirname(path.dirname(pythonRoot));
if (path.normalize(python).toLowerCase()!==path.join(pythonRoot,'python.exe').toLowerCase())
    throw Error('Python path differs');
const files=[],folders=new Set();
for (const row of material.python.files) {
    const file=path.normalize(row.path);
    if(!file.toLowerCase().startsWith(pythonRoot.toLowerCase()+path.sep))throw Error('Path scope');
    if(fs.lstatSync(file,{bigint:true}).nlink<=1n)continue;
    files.push(file);
    for(let parent=path.dirname(file);;parent=path.dirname(parent)) {
        folders.add(parent);
        if(parent.toLowerCase()===packageRoot.toLowerCase())break;
    }
}
if(!files.length)throw Error('No multiply linked files to check');
let result='MATCHES_LAUNCHER_ACL_POLICY';
try {verify([...folders],files);}
catch(error) {
    const diagnostic=String(error.stderr??'');
    const code=diagnostic.match(/MARS_DEPLOY_PYTHON_(?:REPARSE|OWNER|WRITE)/)?.[0]??error.code??'UNCLASSIFIED';
    result=String(code);
}
console.log(JSON.stringify({pythonFilesWithMultipleLinks:files.length,ancestorFolders:folders.size,
    verifierSha256:crypto.createHash('sha256').update(acl).digest('hex'),result,nativeAdmissionRequested:false},null,2));

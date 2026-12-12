"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {execFileSync}=require("node:child_process");

const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const piPin="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943";
const plans={
   planSha256:["BKL046-BN-dossier-deployment-v643/dossier.json","3a5cd30664b3b93d2d852839592192c76ef3403be36e238defb8ad92b69f3325"],
   matrixSha256:["BKL046-BN-passaggio-build-v592/matrice-prova.json","eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144"],
   observerSha256:["BKL046-BN-dossier-deployment-v643/osservatore-nativo.cjs","6bfb8bffb43f2daf60c1a5c97551ab0b2890adc7b9942cf1f35d4f8d6d13b507"]
};
const deployment=["BKL046-BN-ingresso-deployment-v645/deployment.cjs","44c96ba7680ede761737acf8104e5fd50c1dfff952c69b75b5f627ee9e7679dc"];
const authority=["BKL046-BN-peer-interattivo-v640/autorita.cjs","d14d5c1cf045aa06c6f7a87c3fec323bcc3190b03a39494623b897976d5745c9"];
const protectedRoot="C:/ProgramData/DigitalStarGate/BKL046-BN";

function ordinary(file,limit) {
   const item=fs.lstatSync(file);
   assert(item.isFile()&&!item.isSymbolicLink()&&item.size>0&&item.size<=limit,"BN_INVALID_INPUT_FILE");
   const raw=fs.readFileSync(file);
   assert.equal(raw.length,item.size,"BN_INPUT_FILE_CHANGED");
   return raw;
}
function pinned(archive,[name,expected]) {
   const file=path.join(archive,name);
   assert.equal(sha(ordinary(file,256<<10)),expected,"BN_DEPLOYMENT_COMPONENT_PIN_CHANGED: "+name);
   return file;
}
function measureWindows() {
   const powershell=path.join(process.env.SystemRoot,"System32","WindowsPowerShell","v1.0","powershell.exe");
   const cmd=[
      "$ErrorActionPreference='Stop'",
      "$os=Get-CimInstance Win32_OperatingSystem",
      "[ordered]@{host=$os.CSName.ToUpperInvariant();bootUTC=$os.LastBootUpTime.ToUniversalTime().ToString('o');session=(Get-Process -Id $PID).SessionId}|ConvertTo-Json -Compress",
   ].join("\n");
   const facts=JSON.parse(execFileSync(powershell,["-NoProfile","-NonInteractive","-Command",cmd],
      {windowsHide:true,encoding:"utf8",timeout:10000,maxBuffer:16384}));
   assert.equal(facts.host,"DSG-SHARED");
   assert(Number.isSafeInteger(facts.session)&&facts.session>0,"BN_INTERACTIVE_WINDOWS_SESSION_REQUIRED");
   assert.match(facts.bootUTC,/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{7}Z$/);
   const boot=sha(Buffer.from(facts.host+"|"+facts.bootUTC));
   return {host:facts.host,session:facts.session,boot};
}

function measure({archive,launcher,python,node,expectedNodeSha256,expectedPythonSha256}) {
   const pi="C:/Program Files/PixInsight/bin/PixInsight.exe";
   const runtime={...measureWindows(),launcherSha256:sha(ordinary(launcher,256<<10)),
      nodeSha256:sha(ordinary(node,256<<20)),pythonSha256:sha(ordinary(python,16<<20)),
      pixInsightSha256:sha(ordinary(pi,256<<20))};
   assert.equal(runtime.nodeSha256,expectedNodeSha256,"BN_NODE_RUNTIME_CHANGED");
   assert.equal(runtime.pythonSha256,expectedPythonSha256,"BN_PYTHON_RUNTIME_CHANGED");
   assert.equal(runtime.pixInsightSha256,piPin,"BN_PIXINSIGHT_RUNTIME_CHANGED");
   for(const [role,file] of Object.entries(plans)){
      pinned(archive,file);
      runtime[role]=file[1];
   }
   for(const item of [deployment,authority])pinned(archive,item);
   return Object.freeze(runtime);
}

function bindFromAuthenticatedSource({archive,measured,source,queryPeer,now}) {
   // The protected installer supplies both the expected digest and the source.
   // The archive is used for pinned code only.
   assert(measured.host==="DSG-SHARED"&&measured.session>0,"BN_RUNTIME_MEASUREMENT_REQUIRED");
   const {bindDeployment}=require(pinned(archive,deployment));
   const {bindAuthority}=require(pinned(archive,authority));
   return bindDeployment({descriptorRaw:source.descriptorRaw,expectedDescriptorSha256:source.expectedDescriptorSha256,
      trustRaw:source.trustRaw,arbRaw:source.arbRaw,rqRaw:source.rqRaw,actual:measured,
      operatorPrivate:source.operatorPrivate,queryPeer,bindAuthority,now});
}

function installedAnchor() {
   const powershell=path.join(process.env.SystemRoot,"System32","WindowsPowerShell","v1.0","powershell.exe");
   const cmd=[
      "$ErrorActionPreference='Stop'",
      "$k='HKLM:\\SOFTWARE\\DigitalStarGate\\BKL046-BN'",
      "if (!(Test-Path -LiteralPath $k)) {'null'; exit}",
      "$p=Get-ItemProperty -LiteralPath $k",
      "[ordered]@{descriptorSha256=$p.DescriptorSha256;providerSha256=$p.ProviderSha256}|ConvertTo-Json -Compress",
   ].join("\n");
   const anchor=JSON.parse(execFileSync(powershell,["-NoProfile","-NonInteractive","-Command",cmd],
      {windowsHide:true,encoding:"utf8",timeout:10000,maxBuffer:16384}));
   if(anchor===null)return null;
   for(const name of ["descriptorSha256","providerSha256"])
      assert.match(anchor[name],/^[a-f0-9]{64}$/,"BN_INSTALLED_ANCHOR_FORMAT");
   return Object.freeze(anchor);
}

function bindInstalled({archive,measured,anchor}) {
   assert(anchor&&sha(ordinary(path.join(protectedRoot,"deployment.json"),8192))===anchor.descriptorSha256,
      "BN_INSTALLED_DESCRIPTOR_PIN_CHANGED");
   const providerFile=path.join(protectedRoot,"provider.cjs");
   const providerBytes=ordinary(providerFile,256<<10);
   assert.equal(sha(providerBytes),anchor.providerSha256,"BN_INSTALLED_PROVIDER_PIN_CHANGED");
   const exported={exports:{}};
   new Function("module","require",providerBytes.toString("utf8"))(exported,name=>{
      assert(require("node:module").isBuiltin(name),"BN_PROVIDER_NONBUILTIN_REQUIRE");
      return require(name);
   });
   const {operatorPrivate,queryPeer}=exported.exports.bindProvider({runtime:measured,descriptorSha256:anchor.descriptorSha256});
   const source={
      descriptorRaw:ordinary(path.join(protectedRoot,"deployment.json"),8192),
      expectedDescriptorSha256:anchor.descriptorSha256,
      trustRaw:ordinary(path.join(protectedRoot,"trust.json"),8192),
      arbRaw:ordinary(path.join(protectedRoot,"arb.json"),8192),
      rqRaw:ordinary(path.join(protectedRoot,"rq.json"),8192),
      operatorPrivate
   };
   return bindFromAuthenticatedSource({archive,measured,source,queryPeer});
}

module.exports={measure,bindFromAuthenticatedSource,installedAnchor,bindInstalled,protectedRoot};

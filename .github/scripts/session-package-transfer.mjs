import {readFile, realpath, stat} from 'node:fs/promises';
import {createReadStream} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve, sep} from 'node:path';

import {isDeepStrictEqual} from 'node:util';
const augustHistory = [
  {
    "revision": "c73ea2f795472b34bb538840b96aa4f2d2e0585a",
    "declaration": {
      "path": "normalized\\session-metrics.json",
      "size_bytes": 1243,
      "sha256": "4b0b8fb10c6994ef2773a391a1b376d75cb42ee19960fc7f44697d38a4aa3646",
      "modified_local": "2026-09-01T15:54:33.1976609+02:00"
    }
  }
];

export async function projectSessionPackage(repoRoot, sessionId) {
  if (typeof sessionId!=='string' || !/^\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}$/.test(sessionId)) throw new Error('Invalid session ID');
  const [start,end]=sessionId.split('_');
  if (start>end || ![start,end].every(day=>{
    const date=new Date(day+'T00:00:00Z');
    return !day.startsWith('0000-') && Number.isFinite(date.getTime()) && date.toISOString().slice(0,10)===day;
  })) throw new Error('Invalid session ID');
  const relative=`data/sessions/${sessionId.slice(0,4)}/${sessionId.slice(5,7)}/${sessionId}/manifest.json`;
  const record={sessionId,scope:'SESSION_DOCUMENT_PACKAGE',state:'UNAVAILABLE',manifestRef:relative,fileCount:0,verifiedFileCount:0};
  let manifest;
  const repository=await realpath(repoRoot);
  try {
    const path=await realpath(resolve(repository,relative));
    if(!path.startsWith(repository+sep))return {...record,state:'INVALID'};
    manifest=JSON.parse((await readFile(path,'utf8')).replace(/^\uFEFF/,''));
  }
  catch { return record; }
  if (!manifest || typeof manifest!=='object' || Array.isArray(manifest) || manifest.schema_version!=='1.0' || manifest.session_id!==sessionId || manifest.report_status!=='COMPLETE' || !Array.isArray(manifest.files) || !manifest.files.length || manifest.files.length>1000) return {...record,state:'INVALID'};
  record.fileCount=manifest.files.length;
  if (sessionId==='2026-08-31_2026-09-01'
      ? !isDeepStrictEqual(manifest.historical_derivatives,augustHistory)
      : Object.hasOwn(manifest,'historical_derivatives')) return {...record,state:'INVALID'};
  const files=new Map();
  for (const file of manifest.files) {
    if (!file || typeof file!=='object' || Array.isArray(file) || typeof file.path!=='string' ||
        !Number.isSafeInteger(file.size_bytes) || file.size_bytes<0 ||
        typeof file.sha256!=='string' || !/^[a-f0-9]{64}$/i.test(file.sha256)) return {...record,state:'INVALID'};
    // Legacy manifests use Windows separators. Validate and open the same relative path.
    const name=file.path.replaceAll('\\','/');
    if (!/^raw\/[A-Za-z0-9_./ -]+$/.test(name) ||
        name.split('/').some(part=>!part || part==='.' || part==='..') ||
        files.has(name)) return {...record,state:'INVALID'};
    files.set(name,file);
  }
  const directory=await realpath(resolve(repoRoot,relative,'..'));
  if(!directory.startsWith(repository+sep))return {...record,state:'INVALID'};
  for (const [name,file] of files) {
    try {
      const path=await realpath(resolve(directory,name));
      if (!path.startsWith(directory+sep)) return {...record,state:'INVALID',verifiedFileCount:0};
      const metadata=await stat(path);
      if (!metadata.isFile() || metadata.size!==file.size_bytes) continue;
      const hash=createHash('sha256');
      for await (const chunk of createReadStream(path)) hash.update(chunk);
      if (hash.digest('hex')===file.sha256.toLowerCase()) record.verifiedFileCount++;
    } catch { /* Missing/unreadable evidence never becomes verified. */ }
  }
  record.state=record.verifiedFileCount===record.fileCount?'VERIFIED':'INCOMPLETE';
  return record;
}

export async function projectCatalogPackages(repoRoot,catalog) {
  if(!Array.isArray(catalog.sessions) || !catalog.sessions.length || catalog.sessions.length>1000)
    throw new Error('Invalid transfer inventory size');
  const records=[];
  const ids=new Set();
  for(const session of [...catalog.sessions].sort((a,b)=>a.sessionId.localeCompare(b.sessionId))){
    if(ids.has(session.sessionId))throw new Error('Duplicate session ID');
    ids.add(session.sessionId);
    records.push(await projectSessionPackage(repoRoot,session.sessionId));
  }
  return {schemaVersion:'1.0',kind:'SESSION_PACKAGE_TRANSFER_PROJECTION',authority:'projection',scope:'SESSION_DOCUMENT_PACKAGE',records};
}

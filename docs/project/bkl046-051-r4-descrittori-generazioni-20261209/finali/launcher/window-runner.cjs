'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const cp=require('node:child_process');
const scriptSha256='7328de71114704655a06e94ea9a627e2987868f8988293dd257a29cf05f612ff';
const consoleScriptSha256='356e63046c84af509c6de060d2fc5f4aff172d6432894688b4de3111ecf52bcd';
const shell='C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe';
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const normalized=name=>path.win32.normalize(name).toLowerCase();
const quote=text=>"'"+text.replaceAll("'","''")+"'";

function readScript(file,digest){
    if(!path.isAbsolute(file))throw Error('F06_NATIVE_WINDOW_CONFIGURATION');
    const info=fs.lstatSync(file);
    if(!info.isFile()||info.nlink!==1||info.size<1||info.size>11900)
        throw Error('F06_NATIVE_WINDOW_SCRIPT');
    const raw=fs.readFileSync(file);
    if(raw.length!==info.size||hash(raw)!==digest)
        throw Error('F06_NATIVE_WINDOW_SCRIPT_PIN');
    return new TextDecoder('utf-8',{fatal:true}).decode(raw);
}

function makeWindowRunner({script,consoleScript,directory}){
    if(!/^O:[\\/]/i.test(directory)||!fs.lstatSync(directory).isDirectory()||
       normalized(fs.realpathSync(directory))!==normalized(directory))
        throw Error('F06_NATIVE_WINDOW_CONFIGURATION');
    const payload=readScript(script,scriptSha256);
    const consolePayload=readScript(consoleScript,consoleScriptSha256);
    const frame=path.join(directory,'window-shot.png');
    const intent=path.join(directory,'unused-verified-ticket.json');
    let located=null, captured=null, consoleReadback=null, closeAttempted=false;
    const run=(source,spec,args='')=>{
        const cmd='[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n& {\n'+source+'\n}'+args;
        const encoded=Buffer.from(cmd,'utf16le').toString('base64');
        if(encoded.length>31500)throw Error('F06_NATIVE_WINDOW_ARGUMENT_SIZE');
        const result=cp.spawnSync(shell,['-NoProfile','-NonInteractive','-EncodedCommand',encoded],
            {input:JSON.stringify(spec),encoding:'utf8',timeout:12000,maxBuffer:524288,windowsHide:true});
        if(result.error||result.status!==0)throw Error((/(?:QT|F06|MARS)_[A-Z0-9_]*[A-Z0-9]/.exec(result.stderr??'')??[])[0]||
            'F06_NATIVE_WINDOW_HELPER_FAILED');
        return JSON.parse(result.stdout);
    };
    const invokeWindow=(mode,spec)=>run(payload,spec,' -Mode '+mode+' -Png '+quote(frame)+' -Ticket '+quote(intent));
    return Object.freeze({
        identify(spec) {
            if(located!==null)throw Error('F06_NATIVE_WINDOW_ALREADY_BOUND');
            const result=invokeWindow('Identify',spec);
            located=Object.freeze({
                pid:result.pid,hwnd:result.hwnd,creationFiletime:result.creationFiletime,
                session:result.session,windowClass:result.windowClass,reservation:result.reservation
            });
            return located;
        },
        capture(spec) {
            if(!located||captured)throw Error('F06_NATIVE_WINDOW_CAPTURE_ORDER');
            const bound={...spec,...located};
            const observed=invokeWindow('Capture',bound);
            const bytes=fs.readFileSync(frame);
            captured=Object.freeze({sha256:hash(bytes),bound});
            return {observed,frame:Buffer.from(bytes)};
        },
        readConsole(request) {
            if(!captured||request!==captured.bound.request)
                throw Error('F06_NATIVE_CONSOLE_ORDER');
            if(consoleReadback) throw Error('F06_NATIVE_CONSOLE_CONSUMED');
            consoleReadback=Object.freeze(run(consolePayload,captured.bound));
            return consoleReadback;
        },
        close(spec) {
            if(!captured||closeAttempted)throw Error('F06_NATIVE_WINDOW_CLOSE_ORDER');
            if(spec.reservation!==captured.bound.reservation||spec.frameSha256!==captured.sha256||
               !Number.isSafeInteger(spec.expiresMs)||spec.expiresMs<=Date.now())
                throw Error('F06_NATIVE_WINDOW_CLOSE_SCOPE');
            closeAttempted=true;
            const reobserved=run(consolePayload,captured.bound);
            if(!consoleReadback || Object.keys(consoleReadback).length!==Object.keys(reobserved).length ||
               !Object.keys(consoleReadback).every(key=>consoleReadback[key]===reobserved[key]))
                throw Error('F06_NATIVE_CONSOLE_CHANGED_BEFORE_CLOSE');
            const observed=invokeWindow('Close',{...captured.bound,request:spec.request,expiresMs:spec.expiresMs,
                frameSha256:spec.frameSha256});
            const actionPath=path.join(directory,'window-close-intent.json');
            const info=fs.lstatSync(actionPath);
            if(!info.isFile()||info.nlink!==1||info.size<1||info.size>4096)
                throw Error('F06_NATIVE_WINDOW_INTENT');
            const action=fs.readFileSync(actionPath);
            const record=JSON.parse(action);
            if(action.length!==info.size||!Object.keys(record).every(name=>record[name]===observed[name])||
               record.request!==spec.request||record.reservation!==spec.reservation)
                throw Error('F06_NATIVE_WINDOW_INTENT');
            return {...observed,action};
        }
    });
}
module.exports={makeWindowRunner,scriptSha256};

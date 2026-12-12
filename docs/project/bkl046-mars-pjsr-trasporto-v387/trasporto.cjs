'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const {spawn}=require('node:child_process');

const pin='9dd4f82b7a26a72418d96b59672551c622cab442d4de27fa7fc18c7761708633';
const script=path.join(__dirname,'client_pipe.py');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function requireCondition(condition,reason){if(!condition)throw Error(reason);}

function bindTransport({python,endpoint,fixture=false,observeServer}) {
    const source=fs.readFileSync(script);
    requireCondition(hash(source)===pin&&path.isAbsolute(python)&&typeof observeServer==='function',
        'PJSR_BROKER_WIRE_CONFIGURATION');
    const wrapper='import base64,sys; p=sys.argv[1]; b=base64.b64decode(sys.argv[2],validate=True);'
        +'sys.argv=[p]; __file__=p; exec(compile(b,p,"exec"))';
    return async function exchange(packet,verify){
        requireCondition(Buffer.isBuffer(packet)&&packet.length>0&&packet.length<=4096&&typeof verify==='function',
            'PJSR_BROKER_WIRE_REQUEST');
        const server=await observeServer();
        requireCondition(Number.isSafeInteger(server?.pid)&&server.pid>0&&typeof server.identity==='string'&&server.identity,
            'PJSR_BROKER_WIRE_SERVER_IDENTITY');
        const child=spawn(python,['-I','-S','-B','-u','-c',wrapper,script,source.toString('base64')],
            {cwd:path.dirname(python),env:{SystemRoot:'C:/Windows',WINDIR:'C:/Windows',PATH:'C:/Windows/System32'},
             stdio:['pipe','pipe','pipe'],shell:false,windowsHide:true});
        child.stdin.on('error',()=>{});
        child.stderr.resume();
        const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
        const done=new Promise(resolve=>{
            child.once('error',()=>resolve({code:null,signal:null}));
            child.once('close',(code,signal)=>resolve({code,signal}));
        });
        let timer;
        const budget=new Promise((_,reject)=>{
            timer=setTimeout(()=>reject(Error('PJSR_BROKER_WIRE_TIMEOUT')),11000);
        });
        const within=promise=>Promise.race([promise,budget]);
        const send=value=>child.stdin.write(JSON.stringify(value)+'\n');
        async function read(){
            const packet=await within(lines.next());
            requireCondition(!packet.done&&Buffer.byteLength(packet.value)<=8192,'PJSR_BROKER_WIRE_RESPONSE');
            return JSON.parse(packet.value);
        }
        try {
            send({endpoint,fixture,packet:packet.toString('base64'),serverPid:server.pid});
            const response=await read();
            requireCondition(response.status==='REPLY'&&typeof response.raw==='string','PJSR_BROKER_WIRE_RESPONSE');
            const receipt=Buffer.from(response.raw,'base64');
            requireCondition(receipt.length>0&&receipt.length<=4096&&receipt.toString('base64')===response.raw,
                'PJSR_BROKER_WIRE_RECEIPT');
            const latest=await within(Promise.resolve().then(observeServer));
            requireCondition(latest?.pid===server.pid&&latest.identity===server.identity,'PJSR_BROKER_WIRE_SERVER_DRIFT');
            requireCondition(verify(receipt)===true,'PJSR_BROKER_WIRE_RECEIPT_UNVERIFIED');
            send({verifiedSha256:hash(receipt)});
            requireCondition((await read()).status==='ACK_SENT','PJSR_BROKER_WIRE_ACK');
            child.stdin.end();
            const ended=await within(done);
            requireCondition(ended.code===0&&ended.signal===null,'PJSR_BROKER_WIRE_CHILD_EXIT');
        } finally {
            clearTimeout(timer);
            child.stdin.end();
            if(child.exitCode===null&&child.signalCode===null)child.kill();
        }
    };
}

module.exports={bindTransport};
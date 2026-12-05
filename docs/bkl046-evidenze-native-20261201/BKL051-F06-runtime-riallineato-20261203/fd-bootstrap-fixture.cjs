'use strict';
const { spawn } = require('node:child_process');
const [python, bootstrap, bootstrapPin, manifest, manifestPin, entry] = process.argv.slice(2);
const child = spawn(python, ['-I','-S','-B','-c',entry,bootstrap,bootstrapPin,manifest,manifestPin],
    {stdio:['pipe','pipe','pipe','pipe','pipe'],windowsHide:true});
let identity='',stdout='',stderr='';
child.stdio[3].setEncoding('ascii').on('data', chunk => { identity += chunk; });
child.stdout.setEncoding('utf8').on('data', chunk => { stdout += chunk; });
child.stderr.setEncoding('utf8').on('data', chunk => { stderr += chunk; });
child.on('error', error => { console.error(error); process.exitCode = 1; });
child.stdin.on('error', () => {});
child.stdio[4].on('error', () => {});
child.stdio[4].end();
child.stdin.end();
child.on('close', (exit, signal) => {
    const identityBound = new RegExp('^' + child.pid + ' [1-9][0-9]*\\n$').test(identity);
    console.log(JSON.stringify({exit,signal,identityBound,stdout,stderr}));
});

'use strict';
const fs = require('node:fs');
const readline = require('node:readline');
const [role, scenario, caller] = process.argv.slice(2);
const stamp = '123456789';
const send = value => process.stdout.write(JSON.stringify(value) + '\n');
const watchdog = setTimeout(() => process.exit(79), 7000);
if (role === 'parent') {
  const pid = process.pid + (scenario === 'wrongPid' ? 1 : 0);
  fs.writeSync(3, String(pid) + ' ');
  setTimeout(() => {
    fs.writeSync(3, stamp + '\n');
    fs.closeSync(3);
  }, 15);
  process.stdin.resume();
  process.stdin.on('end', () => {clearTimeout(watchdog); process.exitCode = 0;});
} else if (role === 'guardian') {
  if (scenario === 'beforeReady') {
    clearTimeout(watchdog);
    process.exitCode = 37;
  } else {
    let bound = false;
    send({status: 'LEASE_READY'});
    const input = readline.createInterface({input: process.stdin});
    input.on('line', line => {
      const row = JSON.parse(line);
      if (row.command === 'BIND_ORIGINAL' && !bound && row.creationFiletime === stamp) {
        bound = true;
        send({status: 'ORIGINAL_BOUND', pid: row.pid, callerPid: Number(caller),
          creationFiletime: scenario === 'wrongAck' ? '123456790' : stamp});
      } else if (row.command === 'RELEASE' && bound) {
        send({status: 'LEASE_RELEASED'});
      } else if (row.command === 'FIXTURE_DROP' && bound && scenario === 'guardianLost') {
        clearTimeout(watchdog);
        input.close();
        process.stdin.destroy();
        process.exitCode = 37;
      } else {
        input.close();
        process.stdin.destroy();
        clearTimeout(watchdog);
        process.exitCode = 78;
      }
    });
    input.on('close', () => clearTimeout(watchdog));
  }
} else {
  clearTimeout(watchdog);
  process.exitCode = 78;
}
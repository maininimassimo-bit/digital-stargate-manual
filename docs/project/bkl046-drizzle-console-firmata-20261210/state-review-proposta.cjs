'use strict';
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const terminalPrefix='DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2';
const terminalLine=new RegExp('^'+terminalPrefix+' [0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}(?: [0-9a-f]{64}){3}$');

function isBoundTerminalValue(tree, consoleText, controlLabel){
  if(typeof tree!=='string'||typeof controlLabel!=='string'||!terminalLine.test(consoleText)) return false;
  assert(controlLabel.length>0&&controlLabel.trim()===controlLabel&&
    !/[\u0000-\u001f]| Value: | ID: /.test(controlLabel),'INVALID_CONSOLE_CONTROL_LABEL');
  const rows=tree.split(/\r?\n/);
  const markerRows=rows.filter(row=>row.includes(terminalPrefix));
  if(markerRows.length!==1) return false;
  const controls=rows.map(row=>/^\t+\d+ text field (\([^)]+\) )?(.+) Value: (.*) ID: (\d+)$/.exec(row))
    .filter(row=>row&&row[2]===controlLabel);
  return controls.length===1&&controls[0][0]===markerRows[0]&&controls[0][3]===consoleText;
}

// The interactive operator judges the exact returned frame and accessibility
// state. The review must be about those bytes and is valid for one observation.
function makeStateReader(reviewActualFrame,{terminalControlLabel}={}){
  assert.equal(typeof reviewActualFrame,'function');
  return async function readProbeState(state){
    const snapshot=structuredClone(state);
    const {window,accessibility,screenshots}=snapshot;
    assert.equal(screenshots.length,1);
    const source=screenshots[0].url;
    assert(/^data:image\/(png|jpeg);base64,/.test(source));
    const bytes=Buffer.from(source.slice(source.indexOf(',')+1),'base64');
    assert(bytes.length>0);
    const binding={windowId:String(window.id),frameSha256:digest(bytes),
      accessibilitySha256:digest(Buffer.from(JSON.stringify(accessibility)))};
    const result=await reviewActualFrame({state:structuredClone(snapshot),binding:{...binding}});
    assert.deepEqual(state,snapshot,'UI_STATE_MUTATED_DURING_REVIEW');
    assert.deepEqual(result.binding,binding,'REVIEWED_DIFFERENT_UI_STATE');
    assert(result.engineIdle===true&&result.imagesOpen===0&&
      result.unsavedDocumentsOpen===0&&result.activeDialogs===0,'UI_STATE_UNRESOLVED');
    assert.equal(typeof result.visibleConsole,'string');
    const sources=[accessibility?.document_text,accessibility?.selected_text,accessibility?.tree]
      .filter(value=>typeof value==='string')
      .map(value=>value.replaceAll('\r\n','\n'));
    const observed=result.visibleConsole.replaceAll('\r\n','\n');
    assert(sources.some(source=>source.split('\n').includes(observed)||
      source.includes('\n'+observed+'\n')||source.startsWith(observed+'\n')||
      source.endsWith('\n'+observed))||
      isBoundTerminalValue(accessibility?.tree,observed,terminalControlLabel),'CONSOLE_TEXT_NOT_IN_OBSERVED_ACCESSIBILITY');
    const consoleBytes=Buffer.from(result.visibleConsole);
    assert(consoleBytes.length>0&&consoleBytes.length<=65536);
    return {engineIdle:true,imagesOpen:0,unsavedDocumentsOpen:0,activeDialogs:0,console:consoleBytes,
      reviewed:{binding,engineIdle:true,imagesOpen:0,unsavedDocumentsOpen:0,activeDialogs:0}};
  };
}
module.exports={makeStateReader};

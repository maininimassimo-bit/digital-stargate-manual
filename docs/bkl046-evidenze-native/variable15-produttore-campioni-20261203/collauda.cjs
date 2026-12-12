const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const [program, cases, predictions, receipt, output] = process.argv.slice(2);
const scope = vm.createContext({});
vm.runInContext(fs.readFileSync(program,"utf8"),scope);
const refs = JSON.parse(fs.readFileSync(predictions));
const plan = {root:"O:/BKL046-Variable15-bound-20261203",
              bindingSha256:"1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec",
              cases:JSON.parse(fs.readFileSync(cases))};

function fixture(scenario) {
   const windows = new Map([["foreign",{mainView:{id:"foreign"}}]]);
   const closed = [];
   let calls = 0;
   const api = {
      build:1719,square:1,variable15:2,abort:3,rect:(...points)=>points,
      windowById:id=>windows.get(id),windowIds:()=>[...windows.keys()],
      newDrizzle:() => ({
         toSource(){return JSON.stringify(this);},
         executeGlobal(){
            const spec=plan.cases[calls++];
            assert.equal(this.inputData.length,4);
            assert.equal(this.useLUT,spec.useLUT);
            assert.equal(this.kernelFunction,spec.kernel==="Square"?1:2);
            assert.equal(this.enableLocalNormalization,false);
            const key=[spec.pattern,spec.scene,spec.geometry].join("/");
            for (const [field,id] of [["integrationImageId","integrated"],["weightImageId","weights"]]) {
               this[field]=scenario==="foreign" && field==="integrationImageId" ? "foreign" : id;
               const win = {mainView:{id,image:{
                  width:scenario==="wrongGeometry"?63:64,height:64,numberOfChannels:3,isReal:true,
                  getSamples(samples,rect,c){
                     assert.deepEqual(rect,[0,0,64,64]);
                     samples.fill(0);
                     refs.coordinates.forEach(([x,y],i) => {
                        const [w,v]=refs.predictions[key]["stored:1/2"][i][c];
                        samples[y*64+x]=id==="weights"?w:(v===null?0:v);
                     });
                     if (scenario==="nan") samples[0]=NaN;
                  }
               }},forceClose(){
                  if(scenario==="closeFailure") return;
                  closed.push(id);
                  windows.delete(id);
               }};
               windows.set(id,win);
            }
            return scenario!=="nativeFalse";
         }
      })
   };
   return {api,closed,windows,calls:()=>calls};
}

const positive=fixture("positive");
const measured=scope.CfaSampler.run(plan,positive.api);
assert(measured.cases.every(row=>row.state==="OBSERVED"));
assert.equal(positive.calls(),72);
assert.equal(positive.closed.length,144);
assert.deepEqual([...positive.windows.keys()],["foreign"]);
fs.writeFileSync(receipt,JSON.stringify(measured),{flag:"wx"});
const negatives={};
for(const name of ["foreign","wrongGeometry","nan","closeFailure","nativeFalse"]){
   const f=fixture(name);
   const result=scope.CfaSampler.run(plan,f.api);
   assert.equal(result.cases[0].state,"FAILED");
   assert(result.cases.slice(1).every(row=>row.state==="NOT_RUN"));
   assert.equal(f.calls(),1);
   assert(f.windows.has("foreign"));
   assert(!f.closed.includes("foreign"));
   if(["wrongGeometry","nan","nativeFalse"].includes(name)) assert.equal(f.closed.length,2);
   negatives[name]=true;
}
const block=fixture("positive");
assert.throws(()=>scope.CfaSampler.run({...plan,bindingSha256:"wrong"},block.api),/BINDING/);
assert.throws(()=>scope.CfaSampler.run({...plan,cases:[plan.cases[0],...plan.cases.slice(0,71)]},block.api),/DUPLICATE_CASE/);
assert.throws(()=>scope.CfaSampler.run(plan,{...block.api,build:1706}),/BUILD/);
assert.equal(block.calls(),0);
for(const label of ["binding","duplicate","build"]) negatives[label]=true;
fs.writeFileSync(output,JSON.stringify({syntheticCases:72,closedSyntheticWindows:144,
                                      negatives,nativeExecutions:0},null,2)+"\n",{flag:"wx"});

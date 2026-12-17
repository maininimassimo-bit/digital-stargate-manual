from hashlib import sha256
from pathlib import Path

here=Path(__file__).parent
old=Path("O:/BKL046-MARS-ZTF-V9-Supervisore-SPFC-20261207")
def read_pinned(name,pin):
    raw=(old/name).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {name}")
    return raw

for name,pin in {
    "spfc_hooks.js":"784aac82a57a358a15fbd01bf388015fc1eaf592a83e5ff43f69cad3b5815218",
    "spfc_trasporto.js":"28ca9fc7ce0278ef2d413fe3b119d44cc289be16a6bfd404102a790802ffc969",
}.items():
    (here/name).write_bytes(read_pinned(name,pin))
src=read_pinned("testimone.cjs","bd0f9d8e13891472f1b0bbddf6646b365f5f53304820fbe093b98dc261d93c6a").decode().replace("\r\n","\n")

def edit(before,after):
    global src
    if src.count(before)!=1:
        raise ValueError(f"Seam differs: {before}")
    src=src.replace(before,after)
edit('const input=JSON.parse(fs.readFileSync(0,"utf8"));',
     'const inputs=JSON.parse(fs.readFileSync(0,"utf8"));\nfunction execute(input){')
edit('    hooks.assertEffectiveSpectra(input.plan,input.plan);\n    const start=', '''    function exportProfile(phase) {
        const number=input.plan.field==="Orion"?1:2;
        const output=path.join(input.root,"stage-"+number+"-"+phase+"-spfc.xspd");
        if(input.mode==="noExport" && phase==="before")return;
        const source=input.mode==="qeChanged" && phase==="after" ? input.sources.altered : input.sources.regenerated;
        fs.copyFileSync(source,output,fs.constants.COPYFILE_EXCL);
    }
    exportProfile("before");
    hooks.assertEffectiveSpectra(input.plan,input.plan);
    const start=''')
edit('    hooks.assertEffectiveSpectra(input.plan,input.plan);\n    hooks.assertFreshOutput',
     '    exportProfile("after");\n    hooks.assertEffectiveSpectra(input.plan,input.plan);\n    hooks.assertFreshOutput')
edit('fs.copyFileSync(input.staged,input.plan.outputXisf,fs.constants.COPYFILE_EXCL);',
     'fs.copyFileSync(input.sources.baseline,input.plan.outputXisf,fs.constants.COPYFILE_EXCL);')
edit('console.log(JSON.stringify({contacts,frames,result,error}));','''return {contacts,frames,result,error};
}
const results=[];
for(const input of inputs){
    const row=execute(input);
    results.push(row);
    if(row.error)break;
}
console.log(JSON.stringify(results));''')
(here/"testimone.cjs").write_bytes(src.encode())

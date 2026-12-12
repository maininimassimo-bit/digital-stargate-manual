from pathlib import Path
import hashlib,json,sys
import numpy as np
folder=Path(sys.argv[1])
runner=Path(sys.argv[2])
manifest=json.loads((folder/'Manifest-prove-GaiaXPy-campionamento-v1.json').read_text())
for item in manifest['files']:
    assert hashlib.sha256((folder/item['name']).read_bytes()).hexdigest()==item['sha256'],item['name']
assert hashlib.sha256(runner.read_bytes()).hexdigest()==manifest['sourceSha256']
protocol=json.loads((folder/'Protocollo-GaiaXPy-campionamento-contratti-v1.json').read_text())
expected=json.loads((folder/'Studio-GaiaXPy-campionamento-contratti-v1.json').read_text())
captured={}
def write(name,data):captured[name]=data
import ast
env={'Path':Path,'ast':ast,'np':np,'D':folder,'sources':protocol['sources'],'write':write}
code=runner.read_text()
start=code.index('tree=ast.parse(')
end=code.index("write('Manifest-prove-")
exec(compile(code[start:end],str(runner),'exec'),env)
actual=captured['Studio-GaiaXPy-campionamento-contratti-v1.json']
assert actual==expected
print(json.dumps({'status':'OFFLINE_REPLAY_PASS','sourceFilesVerified':3,'bands':2,'samplesPerBand':3,'resultsExactlyReproduced':True,'scientificAdmission':False}))

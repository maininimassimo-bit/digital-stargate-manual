from hashlib import sha256
from pathlib import Path
import shutil

O = Path("O:/")
root = O / "BKL046-MARS-ZTF-V9-Piano-Firmato-R4-20261207"
previous = O / "BKL046-MARS-ZTF-V9-Descrittore-R4-Replica-20261207"
resolver_previous = O / "BKL046-MARS-ZTF-V9-Risolutore-Piano-20261207"
replica = root / "replica"
descriptor = "3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data.decode().replace("\r\n", "\n")


def once(src, before, after):
    if src.count(before) != 1:
        raise ValueError(f"Edit anchor differs: {before}")
    return src.replace(before, after)


def write(path, data):
    path.write_bytes(data.encode())
    return sha256(path.read_bytes()).hexdigest()


shutil.copytree(previous / "replica", replica)
shutil.copyfile(previous / "esegui-replica.ps1", root / "esegui-replica.ps1")
code = read(resolver_previous / "risolvi.py","72f392bad50210bc242fee41ab3992e6334bc0cc8ad307fbd235128246c1e7c4")
code = once(code, "STATIC = ", f'DESCRIPTOR = "{descriptor}"\nSTATIC = ')
code = once(code, '    # Caller supplies the verifier tied to the reviewed launch trust, not a document assertion.\n', '')
code = once(code, '    need(verify_signed_launch(run_binding) is True,"ZTF_PLAN_AUTHORITY")',
            '    need(verify_signed_launch(run_binding) is True,"ZTF_PLAN_AUTHORITY")\n'
            '    need(run_binding["descriptorSha256"]==DESCRIPTOR,"ZTF_PLAN_DESCRIPTOR")')
code = once(code, '         re.fullmatch(r"[a-f0-9]{64}",run_binding["descriptorSha256"]) and\n', '')
resolver_pin = write(replica / "risolvi.py", code)
suite = read(resolver_previous / "collauda.py","68bfd292a346a65c3510f6fd7b5acd36b48b57a1eeaaae99e874c9a053644fde")
suite = once(suite,'HERE/"risolvi.py"','HERE/"replica"/"risolvi.py"')
suite = once(suite,'descriptorSha256="c"*64','descriptorSha256=code["DESCRIPTOR"]')
suite = once(suite,'    if mode=="aliasedEndpoint":','    if mode=="foreignDescriptor":\n        row["descriptorSha256"]="c"*64\n    if mode=="aliasedEndpoint":')
suite = once(suite,'"staleDestination":"ZTF_PLAN_PATH_CUSTODY"}','"staleDestination":"ZTF_PLAN_PATH_CUSTODY","foreignDescriptor":"ZTF_PLAN_DESCRIPTOR"}')
write(root / "collauda-piano.py", suite)

bridge = read(replica / "verifica-ingressi.py","dece65699b435b78d5404652ad092e0d65e37c77c0bbef52be6bf945d5bc5538")
bridge = once(bridge,'RESOLVER=O/"BKL046-MARS-ZTF-V9-Risolutore-Piano-20261207/risolvi.py"','')
bridge = once(bridge,'def run(agreement, node, live, custody_path, execute):',
              'def run(agreement, node, live, custody_path, execute):\n    from uuid import uuid4\n    resolver_path=custody_path.with_name("risolvi.py")')
bridge = once(bridge,'pinned(RESOLVER,"72f392bad50210bc242fee41ab3992e6334bc0cc8ad307fbd235128246c1e7c4")',f'pinned(resolver_path,"{resolver_pin}")')
bridge = once(bridge,'str(RESOLVER)','str(resolver_path)')
bridge = once(bridge,'descriptorSha256="1"*64,nonce="2"*32','descriptorSha256=resolver["DESCRIPTOR"],nonce=uuid4().hex')
bridge = once(bridge,'endpoint=prefix+"3"*32,xspdEndpoint=prefix+"4"*32','endpoint=prefix+uuid4().hex,xspdEndpoint=prefix+uuid4().hex')
bridge = once(bridge,'        child=resolver["resolve"]', '''        foreign={**scope,"descriptorSha256":"1"*64}
        foreign_signature=crypto(node,"sign",foreign)
        def verify_foreign(record):
            return crypto(node,"verify",record,**foreign_signature) is True
        need(verify_foreign(foreign),"R4_FOREIGN_SIGNATURE_FIXTURE")
        try:
            resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=foreign,
                                verify_signed_launch=verify_foreign,verify_paths=paths)
        except ValueError as exc:
            need(str(exc)=="ZTF_PLAN_DESCRIPTOR" and held is None,"R4_FOREIGN_DESCRIPTOR_REFUSAL")
        else:
            raise ValueError("R4_FOREIGN_DESCRIPTOR_ACCEPTED")
        child=resolver["resolve"]''')
bridge = once(bridge,'result=execute(held)','result=execute(held,child)')
bridge = once(bridge,'alteredBindingRejected=True,alteredOriginalRecordRejected=True,',
              'alteredBindingRejected=True,alteredOriginalRecordRejected=True,\n                    validSignatureForForeignDescriptorRejected=True,descriptorSha256=child["launchDescriptorSha256"],')
bridge_pin = write(replica / "verifica-ingressi.py", bridge)

chain = read(replica / "catena.py","690f49191ab8af102b2d15f0ab1e4255487ac64f3480afbdc64b66b14fc8b869")
lines = chain.splitlines()
matches = [line for line in lines if line.lstrip().startswith("address=")]
if len(matches) != 1:
    raise ValueError("Fixture pipe declaration differs")
chain = once(chain,matches[0], '    address=resolved_plan["endpoint"]')
chain = once(chain,'        binding={**scope,"field":"Orion","invocation":"orion-fixture","nonce":uuid4().hex,',
             '''        plan_scope=resolved_plan["scope"]
        if any(plan_scope[key]!=scope[key] for key in ("operation","reservation","session")):
            raise ValueError("Resolved plan R4 scope differs")
        scope["request"]=plan_scope["request"]
        binding={**scope,"field":"Orion","invocation":"orion-fixture","nonce":resolved_plan["nonce"],''')
chain = once(chain,'        geometry=json.loads', '''        if binding["descriptorSha256"]!=resolved_plan["launchDescriptorSha256"]:
            raise ValueError("Resolved plan descriptor differs on wire")
        geometry=json.loads''')
chain_pin = write(replica / "catena.py", chain)
test = read(replica / "collauda.py","8ade1bba97d4ff18e90ed8757ea093ce1bc022c2432533146fC7adbad2305db1".lower())
test = once(test,'690f49191ab8af102b2d15f0ab1e4255487ac64f3480afbdc64b66b14fc8b869',chain_pin)
test = once(test,'dece65699b435b78d5404652ad092e0d65e37c77c0bbef52be6bf945d5bc5538',bridge_pin)
test = once(test,'def execute(custody):\n            chain.input_custody=custody','def execute(custody,plan):\n            chain.resolved_plan=plan\n            chain.input_custody=custody')
write(replica / "collauda.py", test)

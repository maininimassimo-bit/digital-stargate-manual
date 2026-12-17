from hashlib import sha256
from pathlib import Path
import shutil

O=Path("O:/")
root=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207"
previous=O/"BKL046-MARS-ZTF-V9-Impronta-Piano-Terminale-20261207"
r=root/"replica"
shutil.copytree(previous/"replica",r)
shutil.copyfile(previous/"esegui-replica.ps1",root/"esegui-replica.ps1")
shutil.copyfile(root/"client-confirm.cjs",r/"client-confirm.cjs")


def pinned(path,wanted):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def write(path,data):
    if isinstance(data,str):
        data=data.encode()
    path.write_bytes(data)
    return sha256(data).hexdigest()


def patch(name,pin,edits,source=None):
    raw=pinned(source or r/name,pin)
    data=raw.decode().replace("\r\n","\n")
    for before,after in edits:
        if data.count(before)!=1:
            raise ValueError(f"Seam differs: {name}: {before}")
        data=data.replace(before,after)
    return write(r/name,data)


confirm=O/"BKL046-MARS-ZTF-V9-Conferma-Padre-20261207"
server_pin="9faa7288a7fd8aFc7f6760d175375ab1e55278190f7dbb976fd0aabd44b031a5".lower()
client_pin="0dba1e20a7e1d38b0f279ad2d1ced9c987e71b25696c66551f7c9826c8f4bcf8"
write(r/"conferma.py",pinned(confirm/"conferma.py",server_pin))
write(r/"conferma.js",pinned(confirm/"conferma.js",client_pin))
adapter_pin=sha256((r/"client-confirm.cjs").read_bytes()).hexdigest()
prepared_pin=patch("padre-custodia.py","2a8576c4dbc1a75ee47265a7006594cd69e4f7ad3655cd704fd22348e5bc3b9c",[
    ('    def release_after_exit(self, original):','''    def verify_original(self, original):
        with self._lifecycle:
            require(self._state=="BOUND" and original is self._original and original.poll() is None,
                    "ZTF_HANDOFF_PROCESS_HANDLE")
            self._guard()
            self._files.verify()
            return dict(entrySha256=ENTRY_SHA256,bindingSha256=self.signed_binding_sha256,
                        resolvedPlanSha256=self.resolved_plan_sha256,root=self.directory.as_posix())

    def release_after_exit(self, original):''')
],O/"BKL046-MARS-ZTF-V9-Handoff-PJSR-20261207/padre/prepara.py")
client_old="2ac73ee958ed9ff080ed908cf1c0639453119184845de8feeedf65eaf4b30143"
new_client=patch("client.cjs",client_old,[
    ('const {binding,invocation,artifacts,terminalPins}=JSON.parse(Buffer.from(input64,"base64"));',
     'const {binding,invocation,artifacts,terminalPins,handoff}=JSON.parse(Buffer.from(input64,"base64"));\n'
     'require("./client-confirm.cjs").confirmOriginal(handoff);'),
])

old_bridge="6d1387e72155371234639599b55c528304b1f27c889cc94a0d4a274328ef9645"
bridge=patch("verifica-ingressi.py",old_bridge,[
    ('            result=execute(held,child)',f'''            from tools.scientific_transients.native_read_locks import NativeReadLocks
            custody_source=custody_path.with_name("padre-custodia.py")
            custody_module={{}}
            exec(compile(pinned(custody_source,"{prepared_pin}"),str(custody_source),"exec"),custody_module)
            pjsr=pinned(O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js",
                        custody_module["ENTRY_SHA256"])
            def resolved(row):
                need(encoded(row)==encoded(scope) and verify(row) is True,"R4_HANDOFF_SIGNED_PLAN")
                return child
            prepared=custody_module["PreparedHandoff"](admitted=admitted,signed_binding=scope,pjsr=pjsr,
                resolve=resolved,safe_path=safe,lock_files=NativeReadLocks,assert_live=live,
                verify_storage=lambda directory,identity:directory==first_root)
            try:
                result=execute(held,child,prepared)
            finally:
                if prepared._state=="READY":
                    prepared.abandon_before_launch()'''),
])
old_chain="a8b992006b080108c49a7a34e27d3f8f3e783529fab12996baf9887c0a6060ee"
chain=patch("catena.py",old_chain,[
    ('        packed=b64encode',f'''        for name,expected in (("conferma.js","{client_pin}"),("client-confirm.cjs","{adapter_pin}")):
            (clients/name).write_bytes(read(FIXTURE_FILES/name,expected))
        conf=compile_source(read(FIXTURE_FILES/"conferma.py","{server_pin}"),"stdio-handoff",())
        prepared_pins=prepared_handoff.verify_before_launch()
        proof={{**prepared_pins,"descriptorSha256":binding["descriptorSha256"],"nonce":binding["nonce"]}}
        confirmation=conf["HandoffConfirmation"](scope=plan_scope,proof=proof,
            admitted=replica_records(current_session.value),signed_plan_endpoints=(address,resolved_plan["xspdEndpoint"]))
        launch_pin=confirmation.launch_pin()
        packed=b64encode'''),
    ('terminalPins=terminal_pins))).decode', 'terminalPins=terminal_pins,handoff=dict(pin=launch_pin,scope=plan_scope,proof=proof)))).decode'),
    ('''        proc=subprocess.Popen([str(NODE),str(clients/"client.cjs"),address,packed,mode],
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)''',
     '''        confirmation_pipe=LocalPipe(confirmation.endpoint)
        try:
            confirmation_pipe.begin_accept()
            proc=prepared_handoff.create_original(lambda pins:pins==prepared_pins and replica_admission(),lambda _:
                subprocess.Popen([str(NODE),str(clients/"client.cjs"),address,packed,mode],
                                 stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW))
        except BaseException:
            confirmation_pipe.close()
            raise'''),
    ('            connection=listener.accept(5)', '''            try:
                confirmation.confirm(confirmation_pipe.accept(5),original=input_witness,
                    read_live=lambda:replica_records(current_session.value),
                    verify_held=lambda _: {**prepared_handoff.verify_original(proc),
                        "descriptorSha256":binding["descriptorSha256"],"nonce":binding["nonce"]})
            finally:
                confirmation_pipe.close()
            connection=listener.accept(5)'''),
    ('        finally:\n            listener.close()', '        finally:\n            confirmation_pipe.close()\n            listener.close()'),
    ('            if proc.returncode:\n                raise RuntimeError(f"Test client exit', 
     '            prepared_handoff.release_after_exit(proc)\n            if proc.returncode:\n                raise RuntimeError(f"Test client exit'),
    ('        result["nativeInputExitBound"]=native_input_exit_bound','        result["nativeInputExitBound"]=native_input_exit_bound\n'
     '        result["handoffSameOriginalConfirmed"]=prepared_handoff._state=="CLOSED" and input_witness is not None'),
])
patch("collauda.py","4af273f9b0170c875b52d19eefc552dd46f4ca348da815a536acb16cd188b2a0",[
    (old_chain,chain),(old_bridge,bridge),(client_old,new_client),
    ('def execute(custody,plan):\n            chain.resolved_plan=plan','def execute(custody,plan,prepared):\n            chain.prepared_handoff=prepared\n            chain.resolved_plan=plan'),
    ('"m20ConsentSent":result["m20GrantSent"]','"handoffSameOriginalConfirmed":result["handoffSameOriginalConfirmed"],"m20ConsentSent":result["m20GrantSent"]'),
])

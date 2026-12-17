/* Drizzle centered diagnostic core. The embedding host supplies verified custody and I/O. */
function runCenteredDrizzleBatch(binding, context, deps) {
    const { io, runtime, authority, factory } = deps;
    const json = value => JSON.stringify(value);
    const required = (ok, label) => { if (!ok) throw Error(label); };
    const fixedRoot = "O:/BKL046-Drizzle-centering-binding-v1/inputs/";
    const expected = [
        "identity-a-float32","identity-b-float32","identity-a-float64","identity-b-float64",
        "centered-a-float32","centered-b-float32","centered-a-float64","centered-b-float64"
    ];
    required(binding.schema === "BKL046_CENTERED_DRIZZLE_ABSOLUTE_INPUT_BINDING_V1", "binding schema");
    const arms = new Map(binding.arms.map(arm => [arm.armId, arm]));
    required(runtime.build === 1719 && binding.arms.length === 8 &&
        arms.size === 8 && expected.every(id => arms.has(id)), "runtime or arm scope");
    required(context && typeof context.reservation === "string" && context.reservation.length &&
        Number.isInteger(context.childPid) && context.childPid > 0 &&
        /^[1-9]\d+$/.test(context.childCreationFiletime) &&
        [context.bindingSha256, context.descriptorSha256].every(pin => /^[a-f0-9]{64}$/.test(pin)),
        "operation identity");
    const contextBytes = json(context);
    const guard = () => required(authority.verify(context) === true && json(context) === contextBytes,
        "current process and reservation authority");
    const save = (name, content) => {
        const expectedBytes = json({ context, ...content });
        io.writeOnce(name, expectedBytes);
        required(io.read(name) === expectedBytes, "receipt byte readback");
    };
    const paths = id => [id+".intent.json",id+".outputs.json",id+".cleanup.json",
        id+".integration.f32le",id+".weight.f32le"];
    const checkArm = id => {
        const arm = arms.get(id);
        const label = id.split("-")[1];
        const bits = id.split("-")[2];
        const fixed = {
            boundPacketPath: fixedRoot+id+".json",
            boundSidecarPath: fixedRoot+id+".xdrz",
            typedInputPath: fixedRoot+"control-"+label+"-"+bits+".xisf"
        };
        required(Object.keys(fixed).every(key => arm[key] === fixed[key]), "bound arm paths");
        const bytes = io.read(arm.boundPacketPath);
        required(io.hash(bytes) === arm.boundPacketSha256 &&
            io.hash(io.read(arm.boundSidecarPath)) === arm.boundSidecarSha256 &&
            io.hash(io.read(arm.typedInputPath)) === arm.typedInputSha256, "bound arm hashes");
        const packet = JSON.parse(bytes);
        required(json(packet.inputData) === json([[true,arm.boundSidecarPath,""]]), "bound parameter link");
        return { arm, packet };
    };

    guard();
    required(runtime.views().length === 0, "foreign views at startup");
    required(!["attempt.json","terminal.json",...expected.flatMap(paths)].some(io.exists),
        "attempt already present");
    const boundBytes = io.read(fixedRoot+"binding.json");
    required(io.hash(boundBytes) === context.bindingSha256 &&
        json(JSON.parse(boundBytes)) === json(binding), "kit binding bytes");
    for (const id of expected)
        checkArm(id);
    save("attempt.json",{state:"CLAIMED",schedule:expected});
    let attempted = 0;
    let completed = 0;
    let state = "OUTPUTS_RETAINED_FOR_POSTEXIT_AUDIT";
    let error = null;
    try {
        for (const id of expected) {
            guard();
            if (runtime.stopRequested()) {
                state = "STOPPED_BETWEEN_ARMS";
                break;
            }
            required(runtime.views().length === 0, "foreign views before arm");
            const {arm,packet} = checkArm(id);
            const {process,observed} = factory(packet,runtime.Process,runtime.build);
            const before = process.toSource();
            save(id+".intent.json",{id,before,observed,packetSha256:arm.boundPacketSha256});
            guard();
            attempted++;
            required(process.executeGlobal() === true, "process false result");
            const owned = [["integration",process.integrationImageId],["weight",process.weightImageId]];
            required(owned.every(([,view]) => typeof view === "string" && view.length) &&
                owned[0][1] !== owned[1][1] && runtime.views().length === 2 &&
                owned.every(([,view]) => runtime.views().includes(view)), "output view ownership");
            const snapshots = {};
            for (const [role,view] of owned) {
                const leaf = id+"."+role+".f32le";
                const data = runtime.capture(view,leaf);
                const stored = io.read(leaf);
                required(data.encoding === "Float32LE" && json(data.geometry) === "[64,64,1]" &&
                    data.bytes === 16384 && io.size(stored) === data.bytes &&
                    typeof data.sha256 === "string" && io.hash(stored) === data.sha256,
                    "output metadata or bytes");
                snapshots[role] = {view,file:leaf,sha256:data.sha256,bytes:data.bytes};
            }
            checkArm(id);
            guard();
            save(id+".outputs.json",{id,after:process.toSource(),snapshots});
            guard();
            for (const [,view] of owned) {
                required(runtime.views().includes(view), "output view identity changed before cleanup");
                runtime.closeOwned(view);
            }
            required(runtime.views().length === 0, "remaining views after cleanup");
            save(id+".cleanup.json",{id,state:"CAPTURED_VIEWS_CLOSED"});
            completed++;
        }
    } catch (failure) {
        state = "STOPPED_RETAINED_NO_RETRY";
        error = String(failure);
    }
    const terminal = {state,attempted,completed,viewsRemaining:runtime.views().length,error};
    save("terminal.json",terminal);
    return terminal;
}

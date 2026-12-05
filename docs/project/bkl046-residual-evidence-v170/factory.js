/* Factory for reviewed callers. Construction and parameter readback only. */
function prepareCenteredDrizzleParameters(packet, Process, observedBuild) {
    if (observedBuild !== 1719)
        throw Error("unsupported build");
    const enums = { kernelFunctionSymbol: ["kernelFunction", "Kernel_Square", 0],
                    onErrorSymbol: ["onError", "Abort", 1] };
    const fields = [
        "cfaPattern","closePreviousImages","dropShrink","enableAdaptiveNormalization",
        "enableCFA","enableImageWeighting","enableLocalDistortion","enableLocalNormalization",
        "enableRejection","enableSurfaceSplines","inputData","inputDirectory","inputHints",
        "kernelGridSize","noGUIMessages","originX","originY","roiX0","roiX1","roiY0","roiY1",
        "scale","showImages","truncateOnOutOfRange","useLUT","useROI"
    ];
    if (Object.keys(packet).length !== fields.length + 2 ||
        fields.some(key => !Object.prototype.hasOwnProperty.call(packet, key)))
        throw Error("packet schema");
    if (!Array.isArray(packet.inputData) || packet.inputData.length !== 1 ||
        JSON.stringify(packet.inputData) !== JSON.stringify([[true,packet.inputData[0][1],""]]) ||
        !/^O:\/BKL046-Drizzle-centering-binding-v1\/inputs\/(?:identity|centered)-[ab]-float(?:32|64)\.xdrz$/.test(packet.inputData[0][1]))
        throw Error("bound input path");
    for (const name of Object.keys(enums)) {
        const [,member,number] = enums[name];
        if (packet[name] !== member || Process[member] !== number)
            throw Error("process enumeration drift");
    }
    const process = new Process();
    const observed = {};
    for (const key of fields) {
        if (!(key in process))
            throw Error("missing runtime property: " + key);
        const value = packet[key];
        process[key] = key === "inputData" ? value.map(row => row.slice()) : value;
        const expected = key === "dropShrink" ? Math.fround(value) : value;
        if (JSON.stringify(process[key]) !== JSON.stringify(expected))
            throw Error("runtime readback mismatch: " + key);
        observed[key] = process[key];
    }
    for (const name of Object.keys(enums)) {
        const [property,,number] = enums[name];
        if (!(property in process))
            throw Error("missing runtime property: " + property);
        process[property] = number;
        if (process[property] !== number)
            throw Error("runtime readback mismatch: " + property);
        observed[property] = process[property];
    }
    return { process, observed };
}

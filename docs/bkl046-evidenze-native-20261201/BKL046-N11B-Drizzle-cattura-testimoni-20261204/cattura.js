(() => {
    "use strict";
    const plan = __BOUND_PLAN__;
    if (typeof DSGN11BWitnessReplica === "undefined" || DSGN11BWitnessReplica !== true)
        throw Error("WITNESS_REPLICA_ONLY");
    if (CoreApplication.versionBuild !== plan.build || plan.operations.length !== 8)
        throw Error("WITNESS_PLAN");
    if (File.exists(plan.output))
        throw Error("WITNESS_RECEIPT_EXISTS");

    function samples(window, operation, weight) {
        const image = window.mainView.image;
        const size = 33 * operation.scale;
        if (image.width !== size || image.height !== size || image.numberOfChannels !== 1)
            throw Error("WITNESS_IMAGE_GEOMETRY");
        const values = new Float32Array(size * size);
        image.getSamples(values, new Rect(0, 0, size, size), 0);
        const result = [];
        for (const y of operation.y) {
            for (const x of operation.x) {
                if (!Number.isInteger(x) || !Number.isInteger(y) || x < 0 || y < 0 || x >= size || y >= size)
                    throw Error("WITNESS_ADDRESS");
                const val = values[y * size + x];
                if (!Number.isFinite(val) || (weight ? val <= 0 : val < 0 || val > 1))
                    throw Error("WITNESS_SAMPLE_RANGE");
                result.push(val);
            }
        }
        return result;
    }

    function integrate(operation) {
        if (ImageWindow.windows.length !== 0)
            throw Error("WITNESS_FOREIGN_WINDOW");
        const p = new DrizzleIntegration;
        p.inputData = operation.inputs.map(file => [true, file, ""]);
        p.scale = operation.scale;
        p.dropShrink = .7;
        p.kernelFunction = DrizzleIntegration.Kernel_Square;
        p.kernelGridSize = 16;
        p.originX = p.originY = 0;
        p.enableRejection = operation.rejection;
        p.enableCFA = false;
        p.enableImageWeighting = false;
        p.enableSurfaceSplines = false;
        p.enableLocalDistortion = false;
        p.enableLocalNormalization = false;
        p.enableAdaptiveNormalization = false;
        p.useROI = false;
        p.useLUT = false;
        p.truncateOnOutOfRange = false;
        p.closePreviousImages = false;
        p.noGUIMessages = true;
        p.showImages = false;
        p.onError = DrizzleIntegration.Abort;
        try {
            if (p.executeGlobal() !== true)
                throw Error("WITNESS_INTEGRATION_FAILED");
            if (!p.integrationImageId || !p.weightImageId || p.integrationImageId === p.weightImageId)
                throw Error("WITNESS_WINDOW_IDENTITIES");
            const image = ImageWindow.windowById(p.integrationImageId);
            const weight = ImageWindow.windowById(p.weightImageId);
            if (!image || !weight || image.isNull || weight.isNull || ImageWindow.windows.length !== 2)
                throw Error("WITNESS_WINDOW_COUNT");
            const size = 33 * operation.scale;
            return {
                scale: operation.scale,
                shape: [size, size],
                x: operation.x,
                y: operation.y,
                values: samples(image, operation, false),
                weights: samples(weight, operation, true)
            };
        } finally {
            // The window set was empty before executing the process.
            for (const window of Array.from(ImageWindow.windows))
                window.forceClose();
        }
    }

    const geometry = [];
    const dq = [];
    for (const operation of plan.operations) {
        const row = integrate(operation);
        if (operation.family === "geometry")
            geometry.push(row);
        else {
            row.case = operation.variant;
            dq.push(row);
        }
    }
    if (ImageWindow.windows.length !== 0 || File.exists(plan.output))
        throw Error("WITNESS_RECEIPT_COLLISION");
    File.writeTextFile(plan.output, JSON.stringify({
        schema: "BKL046_N11B_COMBINED_WITNESS_CAPTURE_V1",
        mode: "REPLICA",
        build: plan.build,
        binding: plan.binding,
        geometryFixture: plan.geometryFixture,
        dqFixture: plan.dqFixture,
        geometry,
        dq
    }));
})();
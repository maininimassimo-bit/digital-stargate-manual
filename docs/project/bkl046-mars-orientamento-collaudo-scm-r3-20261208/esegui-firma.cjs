"use strict";

const {issueServiceReceipt}=require("./servizio-firma.cjs");
if (require.main===module) {
    try {
        if (process.argv.length!==5) throw Error("ZTF_WORKER_ARGUMENTS");
        const [role,bundleDirectory,bundleSha256]=process.argv.slice(2);
        const result=issueServiceReceipt({role,bundleDirectory,bundleSha256});
        process.stdout.write(JSON.stringify(result));
    } catch (error) {
        const reason=typeof error.message==="string"&&/^ZTF_[A-Z0-9_]+$/.test(error.message)?
            error.message:"ZTF_WORKER_REJECTED";
        process.stderr.write(reason+"\n");
        process.exitCode=1;
    }
}

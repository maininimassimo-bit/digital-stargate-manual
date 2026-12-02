(function() {
   const root = @ROOT@;
   const scope = @SCOPE@;
   const captureDirectory = root + "/capture";
   const start = root + "/capture-start.json";
   const finish = root + "/capture-finish.json";
   const failure = root + "/capture-failure.json";
   need(![start,finish,failure].some(p => File.exists(p)), "CAPTURE_ATTEMPT_ALREADY_PRESENT");
   need(File.directoryExists(captureDirectory), "CAPTURE_DIRECTORY_REQUIRED");

   const digest = bytes => String(new CryptographicHash(CryptographicHash.SHA256)
      .hash(bytes).toHex()).toLowerCase();
   let phase = "BINDING";
   try {
      const bound = File.readFile(root + "/admission-binding.json");
      need(digest(bound) === scope.bindingSha256,"CAPTURE_BINDING_CHANGED");
      const matrixBytes = File.readFile(root + "/matrix.json");
      need(digest(matrixBytes) === scope.matrixSha256,"CAPTURE_MATRIX_CHANGED");
      need(CoreApplication.versionBuild === 1719 && ImageWindow.windows.length === 0,
           "CAPTURE_BUILD_OR_EXISTING_WINDOWS");
      const matrix = JSON.parse(matrixBytes.utf8ToString());
      const sourceSha256 = digest(File.readFile(root + "/capture-entry.js"));
      const received = {...scope, sourceSha256, build:CoreApplication.versionBuild};
      phase = "START";
      File.writeTextFile(start,JSON.stringify({schema:"BKL046-BN-PJSR-start-v1",...received})+"\n");

      phase = "CASES";
      const outcome = DsgBnCapture.collect(matrix,DsgBnCapture.pjsrRuntime(captureDirectory),scope.matrixSha256);
      need(outcome.rows.length === 24 && ImageWindow.windows.length === 0,"CAPTURE_COUNT_OR_WINDOWS");
      phase = "FINISH";
      const done = {schema:"BKL046-BN-PJSR-finish-v1",...received,
         caseIds:outcome.rows.map(row => row.id),processFailures:outcome.rows.filter(row => !row.processReturned).length};
      File.writeTextFile(finish,JSON.stringify(done)+"\n");
      phase = "TERMINAL_CONSOLE";
      console.writeln("DSG_BKL046_BN_TERMINAL_V1 " + scope.operation + " " + scope.reservation + " " +
         sourceSha256 + " " + digest(File.readFile(finish)));
      console.flush();
   } catch (error) {
      if (!File.exists(failure))
         File.writeTextFile(failure,JSON.stringify({schema:"BKL046-BN-PJSR-failure-v1",...scope,phase,
            message:String(error.message ?? error).slice(0,1000)})+"\n");
      throw error;
   }
})();

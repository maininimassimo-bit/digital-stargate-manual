"use strict";

const assert = require("node:assert/strict");
const marker = "DSG_BKL046_BN_TERMINAL_V1";
const plain = new RegExp("^" + marker + " [a-f0-9]{32} [a-f0-9-]{36} [a-f0-9]{64} [a-f0-9]{64}$");
const treeValue = new RegExp("^\\s*[0-9]+ (?:text field|document)\\b[^\\r\\n]*? Value: (" +
   marker + " [a-f0-9]{32} [a-f0-9-]{36} [a-f0-9]{64} [a-f0-9]{64})(?: ID: [0-9]+)?\\s*$");

function observedTerminal(accessibility, expected) {
   assert(plain.test(expected),"TERMINAL_EXPECTATION_INVALID");
   const seen = [];
   for (const [source,key] of [["document","document_text"],["selection","selected_text"],["tree","tree"]]) {
      const content = accessibility[key];
      if (typeof content !== "string")
         continue;
      const matches = [];
      for (const line of content.split(/\r?\n/)) {
         if (!line.includes(marker))
            continue;
         const value = source==="tree" ? treeValue.exec(line)?.[1] : line.trim();
         assert(value && plain.test(value),"UNRECOGNIZED_TERMINAL_REPRESENTATION");
         matches.push(value);
      }
      if (matches.length) {
         assert.deepEqual(matches,[expected],"TERMINAL_SOURCE_AMBIGUOUS_OR_CHANGED");
         seen.push(source);
      }
   }
   assert(seen.length>0,"TERMINAL_NOT_OBSERVED");
   return {line:expected,sources:seen};
}

module.exports={observedTerminal};

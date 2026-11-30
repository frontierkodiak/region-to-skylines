import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {loadPyodide} from "pyodide";
import {startFactory} from "../mapgen.js";

test("the shipped browser factory passes the synthetic at-rest water behaviors", {timeout:180000}, async () => {
  const root=new URL("../tools/map-factory/",import.meta.url);
  const factory=await startFactory({loadPyodide,read:async name=>new Uint8Array(await readFile(new URL(name,root)))});
  factory.py.FS.writeFile("/factory/test_at_rest_gate.py",new Uint8Array(await readFile(new URL("test_at_rest_gate.py",root))));
  const result=JSON.parse(factory.py.runPython(`
import io,json,unittest
suite=unittest.defaultTestLoader.loadTestsFromName('test_at_rest_gate')
stream=io.StringIO()
result=unittest.TextTestRunner(stream=stream).run(suite)
json.dumps({'passed':result.wasSuccessful(),'tests':result.testsRun,'output':stream.getvalue()})
`));
  assert.equal(result.passed,true,result.output);
  assert.equal(result.tests,14);
});

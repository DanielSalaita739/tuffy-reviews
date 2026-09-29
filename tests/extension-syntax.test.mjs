import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { spawnSync } from "node:child_process";

// The browser cannot run a popup with committed conflict markers or invalid JS.
const directory = new URL("../extension/", import.meta.url);
for (const filename of readdirSync(directory)) {
  if (!/\.(js|mjs|html|css)$/.test(filename)) continue;
  test(`extension file is free of conflicts and valid syntax: ${filename}`, () => {
    const source = readFileSync(new URL(filename, directory), "utf8");
    assert.doesNotMatch(source, /^(?:<<<<<<< |=======$|>>>>>>> )/m);
    if (/\.(js|mjs)$/.test(filename)) {
      const result = spawnSync(process.execPath, ["--input-type=module", "--check"], { input: source, encoding: "utf8" });
      assert.equal(result.status, 0, result.stderr);
    }
  });
}

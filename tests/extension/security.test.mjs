import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { execFileSync } from "node:child_process";

// SEC-402: Verify Content Security Policy
test("Extension uses a restrictive CSP", () => {
  const manifest = JSON.parse(
    fs.readFileSync("extension/manifest.json", "utf8")
  );

  const csp = manifest.content_security_policy?.extension_pages;

  assert.ok(csp, "Content Security Policy must exist");
  assert.match(csp, /script-src 'self'/);
  assert.doesNotMatch(csp, /'unsafe-eval'|'unsafe-inline'/);
});

// SEC-404: Verify extension permissions
test("Extension does not request unrestricted host permissions", () => {
  const manifest = JSON.parse(
    fs.readFileSync("extension/manifest.json", "utf8")
  );

  const hosts = manifest.host_permissions || [];

  assert.ok(
    !hosts.includes("<all_urls>"),
    "Extension must not request unrestricted host access"
  );
});

// SEC-401 and SEC-403: Run security scanner
test("Extension passes unsafe JavaScript security scan", () => {
  assert.doesNotThrow(() => {
    execFileSync(
      process.execPath,
      ["security/extension-script-check.mjs"],
      { stdio: "pipe" }
    );
  });
});

// CC6.8: targeted, dependency-free extension script policy checks.
// Static checks are defense-in-depth, not a replacement for browser CSP tests.
import { readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';

export function checkJavaScript(source, filename = 'script') {
  const findings = [];
  const rules = [
    [/\b(?:eval|Function)\s*\(/g, 'dynamic code evaluation'],
    [/\bnew\s+Function\s*\(/g, 'dynamic Function constructor'],
    [/\b(?:setTimeout|setInterval)\s*\(\s*['"`]/g, 'string-based timer execution'],
    [/\.\s*(?:innerHTML|outerHTML)\s*=/g, 'HTML injection sink'],
    [/\.\s*insertAdjacentHTML\s*\(/g, 'HTML insertion sink'],
    [/\bimport\s*\(\s*['"]https?:\/\//g, 'remote dynamic import'],
    [/\bimportScripts\s*\(/g, 'importScripts requires review'],
    [/\b(?:src|href)\s*=\s*['"`]javascript:/gi, 'javascript URL'],
  ];
  for (const [pattern, description] of rules) {
    for (const match of source.matchAll(pattern)) {
      const line = source.slice(0, match.index).split('\n').length;
      findings.push(`${filename}:${line}: ${description}`);
    }
  }
  return findings;
}

export function checkHtml(source, filename = 'html') {
  const findings = [];
  const scriptTag = /<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi;
  for (const match of source.matchAll(scriptTag)) {
    const attrs = match[1];
    const src = attrs.match(/\bsrc\s*=\s*(["'])(.*?)\1/i)?.[2];
    if (!src || /^(?:[a-z][a-z\d+.-]*:|\/\/|\/)/i.test(src) || src.includes('..')) {
      findings.push(`${filename}: script must reference a packaged relative file`);
    }
    if (match[2].trim()) findings.push(`${filename}: inline executable script is prohibited`);
  }
  if (/\son[a-z]+\s*=/i.test(source)) findings.push(`${filename}: inline event handler is prohibited`);
  if (/javascript\s*:/i.test(source)) findings.push(`${filename}: javascript URL is prohibited`);
  return findings;
}

export function checkManifest(manifest) {
  const findings = [];
  if (manifest.manifest_version !== 3) findings.push('Manifest V3 is required');
  const csp = manifest.content_security_policy?.extension_pages;
  if (csp !== "script-src 'self'; object-src 'self'") {
    findings.push('Extension-page CSP must restrict scripts and objects to self');
  }
  if (manifest.content_security_policy?.sandbox) findings.push('Sandbox CSP needs separate security review');
  return findings;
}

export function scanExtension(directory) {
  const findings = [];
  for (const name of readdirSync(directory)) {
    const path = join(directory, name);
    if (/\.(?:js|mjs)$/.test(name)) findings.push(...checkJavaScript(readFileSync(path, 'utf8'), name));
    if (/\.html$/.test(name)) findings.push(...checkHtml(readFileSync(path, 'utf8'), name));
  }
  findings.push(...checkManifest(JSON.parse(readFileSync(join(directory, 'manifest.json'), 'utf8'))));
  return findings;
}

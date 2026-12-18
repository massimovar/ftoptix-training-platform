#!/usr/bin/env node
// Verifies the published course website (course/website): local links and the GitHub Pages boundary.
// Usage: node tools/workbook/verify_workbook.js   (exit code 1 on any failure; no dependencies)
const fs = require('node:fs');
const path = require('node:path');

const repo = path.resolve(__dirname, '..', '..');
const workbook = path.join(repo, 'course', 'website');
const failures = [];
const fail = message => failures.push(message);

const rel = file => path.relative(workbook, file).split(path.sep).join('/');
const files = fs.readdirSync(workbook, { recursive: true }).map(name => path.join(workbook, name)).filter(file => fs.statSync(file).isFile());
const htmlFiles = files.filter(f => f.endsWith('.html'));

// 1. Every local href/src/url() target (and #fragment) must exist.
const idCache = new Map();
const idsOf = file => {
  if (!idCache.has(file)) idCache.set(file, new Set([...fs.readFileSync(file, 'utf8').matchAll(/\b(?:id|name)\s*=\s*["']([^"']+)["']/g)].map(m => m[1])));
  return idCache.get(file);
};
let references = 0;
for (const file of htmlFiles) {
  const text = fs.readFileSync(file, 'utf8');
  const found = [...text.matchAll(/\b(?:href|src)\s*=\s*["']([^"']*)["']/g), ...text.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/g)];
  for (const [, ref] of found) {
    const value = ref.trim();
    if (!value || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(value)) continue;
    references++;
    const [pathAndQuery, fragment] = value.split('#');
    const target = pathAndQuery ? path.resolve(path.dirname(file), decodeURIComponent(pathAndQuery.split('?')[0])) : file;
    if (!fs.existsSync(target) || !fs.statSync(target).isFile()) { fail(`broken link ${rel(file)} -> ${value}`); continue; }
    if (fragment && target.endsWith('.html') && !idsOf(target).has(fragment)) fail(`missing anchor ${rel(file)} -> ${value}`);
  }
}

// 2. Pages boundary: only course/website is published; no trainer-only material may live in it.
const forbiddenName = /answer|solution|instructor|trainer|\.xlsx$|\.zip$|\.env|\.pem$|\.key$/i;
for (const file of files) {
  const name = path.basename(file);
  if (forbiddenName.test(name) || name.startsWith('.')) fail(`trainer-only or hidden file inside the Pages artifact: ${rel(file)}`);
}
for (const file of htmlFiles) {
  if (/ANSWER_KEY|wayground|(?:\.\.\/)+(?:tools|course|authoring)\//i.test(fs.readFileSync(file, 'utf8'))) fail(`public page references trainer-only material: ${rel(file)}`);
}
const workflow = fs.readFileSync(path.join(repo, '.github', 'workflows', 'pages.yml'), 'utf8');
if (!/^\s*path:\s*course\/website\s*$/m.test(workflow)) fail('Pages workflow does not publish only the course/website folder');
if (!fs.existsSync(path.join(repo, 'tools', 'wayground', 'ANSWER_KEY.md'))) fail('tools/wayground/ANSWER_KEY.md is missing');

// 3. Every search result must open an existing slide.
for (const name of ['course-data.js', 'course-data-it.js']) {
  const folder = name.includes('-it') ? path.join(workbook, 'it') : workbook;
  const data = fs.readFileSync(path.join(workbook, 'assets', name), 'utf8');
  for (const [, page, slide] of data.matchAll(/"href": "([^"#]+)#([^"]+)"/g)) {
    const file = path.join(folder, page);
    if (!fs.existsSync(file) || !idsOf(file).has(slide)) fail(`invalid search destination in ${name}: ${page}#${slide}`);
  }
}

console.log(`course/website files (Pages artifact): ${files.length}; html pages: ${htmlFiles.length}; local references: ${references}`);
if (failures.length) { failures.forEach(f => console.error('FAIL ' + f)); process.exit(1); }
console.log('OK: links and Pages boundary verified');

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.cwd());
const workspace = fs.readFileSync(path.join(root, 'components/external/ExternalSaaSWorkspace.jsx'), 'utf8');
const styles = fs.readFileSync(path.join(root, 'styles/globals.css'), 'utf8');

test('external shell exposes an accessible collapsible desktop navigation', () => {
  assert.match(workspace, /sidebarCollapsed/);
  assert.match(workspace, /data-sidebar-collapsed/);
  assert.match(workspace, /nuetra-sidebar-toggle/);
  assert.match(workspace, /aria-expanded=\{!sidebarCollapsed\}/);
  assert.match(workspace, /localStorage\.setItem\('nuetra\.external\.sidebar'/);
  assert.match(workspace, /useState\(\(\)=>\{if\(typeof window==='undefined'\)/);
  assert.match(workspace, /lg:pl-\[72px\]/);
  assert.match(workspace, /aria-label=\{label\}/);
});

test('external shell keeps mobile navigation and ambient motion safeguards scoped', () => {
  assert.match(workspace, /Mobile navigation/);
  assert.match(styles, /nuetra-ambient-drift/);
  assert.match(styles, /prefers-reduced-motion/);
  assert.match(styles, /max-width: 1023px/);
  assert.match(styles, /nuetra-glass-surface/);
  assert.match(styles, /Practice summary.*backdrop-filter/s);
  assert.match(workspace, /nuetra-glass-surface sticky/);
});

test('glass treatment is explicit and does not blanket clinical surfaces', () => {
  assert.match(workspace, /nuetra-glass-surface.*rounded-\[28px\]/s);
  assert.doesNotMatch(styles, /\.nuetra-external-shell \.rounded-3xl/);
});

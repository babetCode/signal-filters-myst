// MyST plugin that runs jupyter-book-marimo with one Python process per page
// instead of one per directive. See scripts/marimo_plugin.py for why and for
// the page cache.
//
// The directives and their options come from the installed plugin
// (`--spec`), so they stay in step with it. Each directive only stores its
// raw data; the transform sends a page's tree to Python once, where the
// plugin's own code expands the directives and compiles the page.

import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HELPER = path.join(HERE, 'marimo_plugin.py');
const RAW_DIRECTIVE_NODE = 'marimo-directive-data'; // must match marimo_plugin.py

function findPython() {
  // `uv run` sets VIRTUAL_ENV; fall back to the project's .venv.
  const venv = process.env.VIRTUAL_ENV || path.join(HERE, '..', '.venv');
  const python =
    process.platform === 'win32'
      ? path.join(venv, 'Scripts', 'python.exe')
      : path.join(venv, 'bin', 'python');
  if (!fs.existsSync(python)) {
    throw new Error(`marimo plugin: no Python at ${python}. Run \`uv sync\`.`);
  }
  return python;
}

const PYTHON = findPython();

function loadSpec() {
  const result = spawnSync(PYTHON, [HELPER, '--spec'], { encoding: 'utf-8' });
  if (result.status !== 0) {
    throw new Error(`marimo plugin: could not load the plugin spec\n${result.stderr}`);
  }
  return JSON.parse(result.stdout);
}

// Pages compile in parallel; each runs a whole notebook, so cap how many at once.
const MAX_PARALLEL = Math.max(1, (os.availableParallelism?.() ?? os.cpus().length) - 1);
let running = 0;
const waiting = [];

async function withSlot(task) {
  if (running >= MAX_PARALLEL) await new Promise((resolve) => waiting.push(resolve));
  running += 1;
  try {
    return await task();
  } finally {
    running -= 1;
    waiting.shift()?.();
  }
}

function runHelper(args, input) {
  return new Promise((resolve, reject) => {
    const proc = spawn(PYTHON, [HELPER, ...args], { env: { ...process.env, PYTHONUTF8: '1' } });
    const stdout = [];
    const stderr = [];
    proc.stdout.on('data', (chunk) => stdout.push(chunk));
    proc.stderr.on('data', (chunk) => stderr.push(chunk));
    proc.on('error', reject);
    proc.on('close', (code) => {
      if (code !== 0) {
        reject(new Error(`marimo plugin failed for ${args.at(-1)}\n${Buffer.concat(stderr)}`));
        return;
      }
      try {
        resolve(JSON.parse(Buffer.concat(stdout).toString('utf-8')));
      } catch (error) {
        reject(new Error(`marimo plugin returned invalid JSON: ${error}\n${Buffer.concat(stderr)}`));
      }
    });
    proc.stdin.end(JSON.stringify(input));
  });
}

function hasRawDirective(node) {
  if (node.type === RAW_DIRECTIVE_NODE) return true;
  return Array.isArray(node.children) && node.children.some(hasRawDirective);
}

const spec = loadSpec();

const plugin = {
  name: `${spec.name} (one process per page, cached)`,
  directives: (spec.directives ?? []).map((directive) => ({
    ...directive,
    // Same JSON the plugin's executable would receive on stdin.
    run: (data) => [
      { type: RAW_DIRECTIVE_NODE, name: directive.name, data: JSON.parse(JSON.stringify(data)) },
    ],
  })),
  transforms: (spec.transforms ?? []).map((transform) => ({
    ...transform,
    plugin: () => async (tree, vfile) => {
      if (!hasRawDirective(tree)) return;
      const page = vfile.path ?? '';
      const result = await withSlot(() => runHelper(['--transform', page], tree));
      Object.assign(tree, result.tree);
      for (const warning of result.warnings) vfile.message(warning);
    },
  })),
};

export default plugin;

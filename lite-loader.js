// Gradio Lite upstream issue #12262 supplies a build pinned to a compatible Hub client.
// This loader updates its Pyodide typing dependency before Gradio imports AnyIO.
const base = 'https://gradio-lite-previews.s3.amazonaws.com/PINNED_HF_HUB/dist/';
const workerPath = 'assets/webworker-BsZ7XNFH.js';

async function source(path) {
  const response = await fetch(new URL(path, base));
  if (!response.ok) throw new Error(`Gradio Lite ${path}: HTTP ${response.status}`);
  return response.text();
}

function replaceRequired(text, original, replacement) {
  if (!text.includes(original)) throw new Error('The upstream Gradio Lite bundle changed.');
  return text.replace(original, replacement);
}

function moduleUrl(text) {
  return URL.createObjectURL(new Blob([text], { type: 'text/javascript' }));
}

async function start() {
  const worker = await source(workerPath);
  const bootstrap = `import hashlib
import io
import os
import sys
import zipfile
from pathlib import Path
from pyodide.http import pyfetch

os.link = lambda src, dst, **kwargs: None
wheel = await pyfetch('https://files.pythonhosted.org/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl')
wheel_bytes = await wheel.bytes()
if hashlib.sha256(wheel_bytes).hexdigest() != '481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8':
    raise RuntimeError('Unexpected typing-extensions wheel checksum')
compat = Path('/tmp/gradio-compat')
compat.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as package:
    (compat / 'typing_extensions.py').write_bytes(package.read('typing_extensions.py'))
sys.path.insert(0, str(compat))
sys.modules.pop('typing_extensions', None)
import gradio`;
  const withDependencies = replaceRequired(worker, 'runPythonAsync("import gradio")',
    `runPythonAsync(${JSON.stringify(bootstrap)})`);
  // ASGI requires bytes even for an empty query string.
  const patchedWorker = replaceRequired(withDependencies,
    'if "query_string" in scope and scope["query_string"]:',
    'if isinstance(scope.get("query_string"), str):');
  const workerUrl = moduleUrl(patchedWorker);
  // Keep the upstream frontend module URL intact so its lazily loaded Svelte
  // components share one runtime. Redirect only its exact Worker bootstrap.
  const upstreamWorker = `importScripts("${new URL(workerPath, base)}");`;
  const OriginalBlob = globalThis.Blob;
  globalThis.Blob = class GradioWorkerBlob extends OriginalBlob {
    constructor(parts, options) {
      const patched = parts?.length === 1 && parts[0] === upstreamWorker;
      super(patched ? [`importScripts("${workerUrl}");`] : parts, options);
      if (patched) globalThis.Blob = OriginalBlob;
    }
  };
  await import(new URL('lite.js', base).href);
}

start().catch((error) => {
  const status = document.querySelector('#gradio-status');
  status.hidden = false;
  status.textContent = '無法載入 Gradio Lite。請重新整理，或下載上方的比較 CSV。';
  console.error(error);
});

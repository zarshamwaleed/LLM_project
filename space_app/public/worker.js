import { pipeline, TextStreamer, env } from "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1";

// Cache model files in the Origin Private File System. The normal Cache API refuses
// entries this large (about 1 GB) in some browsers, which would mean a new download every visit.
const opfsCache = {
  async dir() { return (await navigator.storage.getDirectory()).getDirectoryHandle("model-cache", { create: true }); },
  key(req) { return encodeURIComponent(typeof req === "string" ? req : req.url); },
  async match(req) {
    try {
      const fh = await (await this.dir()).getFileHandle(this.key(req));
      const file = await fh.getFile();
      if (!file.size) return undefined;
      return new Response(file, { headers: { "content-length": String(file.size) } });
    } catch { return undefined; }
  },
  async put(req, res) {
    try {
      const d = await this.dir(), k = this.key(req);
      const w = await (await d.getFileHandle(k + ".part", { create: true })).createWritable();
      await res.body.pipeTo(w);
      const part = await d.getFileHandle(k + ".part");
      if (part.move) { await part.move(k); }
      else {
        const w2 = await (await d.getFileHandle(k, { create: true })).createWritable();
        await (await part.getFile()).stream().pipeTo(w2); await d.removeEntry(k + ".part");
      }
    } catch (e) { console.warn("Could not cache", e); }
  },
};
if (navigator.storage?.getDirectory) {
  env.useBrowserCache = false; env.useCustomCache = true; env.customCache = opfsCache;
  navigator.storage.persist?.();
}

const MODEL = "m-faizananwar/qwen2.5-0.5b-urdu-english-chat-onnx";
const BASE = self.MODEL_BASE || `https://huggingface.co/${MODEL}/resolve/main/`;
let chat = null;

// Download the large weights file in chunks into OPFS, retrying failed chunks and resuming
// after an interruption or page reload. transformers.js then finds it in the cache.
async function downloadResumable(url, onProgress) {
  if (!navigator.storage?.getDirectory) return;
  const d = await opfsCache.dir(), k = opfsCache.key(url);
  try { if ((await (await d.getFileHandle(k)).getFile()).size) return; } catch {}
  const head = await fetch(url, { headers: { Range: "bytes=0-0" } });
  const total = Number((head.headers.get("content-range") || "").split("/")[1]);
  if (!total) return; // no range support: let transformers.js download it normally
  const part = await d.getFileHandle(k + ".part", { create: true });
  // Write in place with a sync access handle (dedicated workers); it avoids the browser copying the whole file per write.
  const sync = part.createSyncAccessHandle ? await part.createSyncAccessHandle() : null;
  let done = sync ? sync.getSize() : (await part.getFile()).size;
  try {
  const CHUNK = 32 * 1024 * 1024;
  while (done < total) {
    const end = Math.min(done + CHUNK, total) - 1;
    let buf = null;
    for (let attempt = 0; attempt < 8 && !buf; attempt++) {
      try {
        const r = await fetch(url, { headers: { Range: `bytes=${done}-${end}` } });
        if (r.status !== 206) throw new Error("HTTP " + r.status);
        buf = await r.arrayBuffer();
        if (buf.byteLength !== end - done + 1) throw new Error("short read");
      } catch (e) {
        buf = null;
        onProgress(done, total, true);
        await new Promise((res) => setTimeout(res, Math.min(30000, 1000 * 2 ** attempt)));
      }
    }
    if (!buf) throw new Error("the download keeps failing; check your connection and reload the page to resume");
    if (sync) { sync.write(new Uint8Array(buf), { at: done }); sync.flush(); }
    else {
      const w = await part.createWritable({ keepExistingData: true });
      await w.write({ type: "write", position: done, data: buf });
      await w.close();
    }
    done += buf.byteLength;
    onProgress(done, total, false);
  }
  } finally { sync?.close(); }
  if (part.move) await part.move(k);
  else {
    const w = await (await d.getFileHandle(k, { create: true })).createWritable();
    await (await part.getFile()).stream().pipeTo(w);
    await d.removeEntry(k + ".part");
  }
  for await (const name of d.keys()) if (name.endsWith(".crswap")) d.removeEntry(name).catch(() => {});
}

async function load() {
  const webgpu = !!(navigator.gpu && (await navigator.gpu.requestAdapter().catch(() => null)));
  const opts = webgpu ? { device: "webgpu", dtype: "fp16" } : { device: "wasm", dtype: "q4" };
  await downloadResumable(BASE + `onnx/model_${opts.dtype}.onnx`, (loaded, total, retrying) =>
    self.postMessage({ type: "progress", loaded, total, retrying }));
  self.postMessage({ type: "preparing" });
  chat = await pipeline("text-generation", MODEL, opts);
  // The first run on WebGPU compiles the model's shaders, which freezes the page for seconds. Do it
  // here, while "Starting the model…" is showing, so the first real answer and the animations are smooth.
  if (opts.device === "webgpu") await chat([{ role: "user", content: "Hi" }], { max_new_tokens: 2 });
  self.postMessage({ type: "ready", device: opts.device });
}

// Turn the page's answer settings into generation options, clamping anything out of range.
function generationOptions(set = {}) {
  const num = (v, lo, hi, d) => (Number.isFinite(Number(v)) ? Math.min(hi, Math.max(lo, Number(v))) : d);
  const temperature = num(set.temperature, 0, 2, 0);
  const opts = {
    max_new_tokens: Math.round(num(set.max_new_tokens, 1, 1024, 256)),
    repetition_penalty: num(set.repetition_penalty, 1, 2, 1.1),
    do_sample: temperature > 0,
  };
  if (opts.do_sample) { opts.temperature = temperature; opts.top_p = num(set.top_p, 0.05, 1, 0.9); }
  return opts;
}

self.onmessage = async ({ data }) => {
  if (data.type === "load") {
    try { await load(); } catch (e) { self.postMessage({ type: "error", message: String(e?.message || e) }); }
    return;
  }
  if (data.type === "generate") {
    try {
      const streamer = new TextStreamer(chat.tokenizer, {
        skip_prompt: true, skip_special_tokens: true,
        callback_function: (text) => self.postMessage({ type: "token", text }),
      });
      await chat(data.messages, { ...generationOptions(data.settings), streamer });
      self.postMessage({ type: "done" });
    } catch (e) { self.postMessage({ type: "error", message: String(e?.message || e) }); }
  }
};

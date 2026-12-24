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
let chat = null;

async function load() {
  const webgpu = !!(navigator.gpu && (await navigator.gpu.requestAdapter().catch(() => null)));
  const opts = webgpu ? { device: "webgpu", dtype: "fp16" } : { device: "wasm", dtype: "q4" };
  const files = {};
  chat = await pipeline("text-generation", MODEL, {
    ...opts,
    progress_callback: (p) => {
      if (p.status === "progress" && p.total) {
        files[p.file] = [p.loaded, p.total];
        let l = 0, t = 0;
        for (const [a, b] of Object.values(files)) { l += a; t += b; }
        self.postMessage({ type: "progress", loaded: l, total: t });
      }
    },
  });
  self.postMessage({ type: "ready", device: opts.device });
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
      await chat(data.messages, { max_new_tokens: 256, do_sample: false, repetition_penalty: 1.1, streamer });
      self.postMessage({ type: "done" });
    } catch (e) { self.postMessage({ type: "error", message: String(e?.message || e) }); }
  }
};

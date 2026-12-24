import { pipeline, TextStreamer } from "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1";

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

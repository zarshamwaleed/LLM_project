import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { BorderBeam } from "border-beam";
import { ThinkingOrb } from "thinking-orbs";
import { BotAvatar } from "bot-avatars";
import { MetalFx, MetalText, useMetalBend, useMetalTextReflection } from "metal-fx";
import { DistortionWave } from "distortion-waves";
import PlusMenu from "./PlusMenu.jsx";
import Settings, { loadSettings } from "./Settings.jsx";
import { ArrowUpIcon, ChevronIcon, CopyIcon, ExamplesIcon, NewChatIcon } from "./icons.jsx";

const SYSTEM = "You are a helpful assistant who speaks Urdu and English. Reply in the same language as the user's message, unless the user asks for a translation.";
const EXAMPLES = ["پاکستان کا دارالحکومت کیا ہے؟", "What is the capital of Pakistan?", "Translate to Urdu: I love reading books.", "اردو میں ترجمہ کریں: The weather is very nice today."];
const isUrdu = (t) => /[\u0600-\u06FF]/.test(t);
const worker = new Worker("worker.js" + location.search, { type: "module" });

const Shimmer = ({ children }) => <span className="t-shimmer" data-text={children}>{children}</span>;

function useNarrow() {
  const q = useMemo(() => matchMedia("(max-width: 900px)"), []);
  const [narrow, setNarrow] = useState(q.matches);
  useEffect(() => { const f = () => setNarrow(q.matches); q.addEventListener("change", f); return () => q.removeEventListener("change", f); }, [q]);
  return narrow;
}

function Title() {
  const plain = useRef(null);
  useMetalTextReflection(plain); // "Urdu–English" catches the metal of "Chat"
  const targets = useMemo(() => [{ ref: plain, strength: 0.64 }], []);
  return (
    <h1>
      <span ref={plain} className="plain">Urdu–English</span>
      <MetalText font="500 24px/1.2 Inter, sans-serif" color="#E2E2E2" strength={0.9} theme="dark" reflectionTargets={targets} glow={false}>Chat</MetalText>
    </h1>
  );
}

function Message({ m }) {
  if (m.role === "assistant" && !m.text && m.streaming)
    return <div className="msg assistant thinking"><ThinkingOrb state="composing" size={20} theme="dark" aria-label="Writing" /><Shimmer>Writing…</Shimmer></div>;
  const text = m.parts ? m.parts.join("") : m.text;
  return (
    <div className={"msg " + m.role} dir={isUrdu(text) ? "rtl" : "ltr"}>
      {m.parts ? m.parts.map((p, i) => <span className="word" key={i}>{p}</span>) : m.text}
    </div>
  );
}

function LoadCard({ phase: now, device, progress, pending, onLoad }) {
  const button = useRef(null);
  const ready = now === "ready";
  const phase = ready ? "preparing" : now; // the outgoing card keeps its last look while the wave crosses it
  const loading = phase !== "idle";
  const pct = progress.total ? Math.round((100 * progress.loaded) / progress.total) : 0;
  const amount = progress.total ? `${pct}% · ${(progress.loaded / 1e9).toFixed(2)} of ${(progress.total / 1e9).toFixed(2)} GB` : "";
  return (
    <BorderBeam size="md" colorVariant="colorful" theme="dark" active={loading && !ready}>
      <DistortionWave
        revealed={ready}
        source={button}
        revealedContent={
          <div className="card">
            <ThinkingOrb state="breathing" size={32} theme="dark" aria-label="" aria-hidden="true" />
            <div className="grow">
              <div className="strong">Ready</div>
              <div className="dim">Running on your device{device === "webgpu" ? " with WebGPU" : device ? " on the CPU" : ""}. Ask anything in Urdu or English.</div>
            </div>
          </div>
        }
        style={{ borderRadius: 16, overflow: "hidden" }}
      >
        <div className="card">
          <ThinkingOrb state={phase === "preparing" ? "shaping" : loading ? "connecting" : "breathing"} size={32} theme="dark" aria-label="" aria-hidden="true" />
          <div className="grow" aria-live="polite">
            <div className="strong">
              {phase === "idle" ? "Load the model to start" : <Shimmer>{phase === "preparing" ? "Starting the model…" : "Downloading the model…"}</Shimmer>}
            </div>
            <div className="dim">
              {phase === "idle" ? "One-time download of about 1 GB, kept by your browser."
                : phase === "preparing" ? (pending ? "Your question is next." : "Almost ready.")
                : (amount || "Checking what is already saved") + (progress.retrying ? ". Connection problem, retrying…" : pending ? ". Your question is next." : "")}
            </div>
            <div className="fold" data-collapsed={loading ? undefined : ""}><div><div className="bar"><div style={{ transform: `scaleX(${phase === "preparing" ? 1 : pct / 100})` }} /></div></div></div>
          </div>
          <MetalFx preset="chromatic" strength={1} theme="dark" paused={phase !== "idle"}>
            <button ref={button} type="button" className="metal-pill" onClick={onLoad} disabled={phase !== "idle"}>{phase === "idle" ? "Load the model" : "Loading…"}</button>
          </MetalFx>
        </div>
      </DistortionWave>
    </BorderBeam>
  );
}

function Composer({ value, onChange, onSubmit, canSend, busy, settingsOpen, onSettings, menu, inputRef }) {
  const [focused, setFocused] = useState(false);
  const send = useRef(null), chip = useRef(null);
  useMetalBend(send); // the ring dents under the cursor
  const targets = useMemo(() => [chip], []);
  const narrow = useNarrow();
  useLayoutEffect(() => { // grow with the text, up to 5 lines or so
    const t = inputRef.current; t.style.height = "auto"; t.style.height = Math.min(t.scrollHeight, 132) + "px";
  }, [value]);
  return (
    <form className="mx-wrap" onSubmit={onSubmit}>
      <BorderBeam size="md" colorVariant="colorful" theme="dark" active={busy || focused} strength={busy ? 1 : 0.7} borderRadius={20}>
        <div className="mx-chat">
          <textarea ref={inputRef} className="mx-chat-input" rows={1} value={value} aria-label="Your message" placeholder="Ask in Urdu or English…"
            dir={isUrdu(value) ? "rtl" : "ltr"} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)} onChange={(e) => onChange(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) onSubmit(e); }} />
          <div className="mx-chat-bottom">
            <div className="mx-spacer" />
            <button type="button" ref={chip} className="chip has-chevron" aria-expanded={settingsOpen} aria-controls="settings" onClick={onSettings}>
              <span>Settings</span><ChevronIcon />
            </button>
            <MetalFx ref={send} preset="chromatic" variant="circle" theme="dark" reflectionTargets={targets} innerShadow strength={0.9} paused={!canSend}>
              <button type="submit" className="mx-circle" aria-label="Send" disabled={!canSend}><ArrowUpIcon /></button>
            </MetalFx>
          </div>
        </div>
      </BorderBeam>
      <PlusMenu items={menu} narrow={narrow} />
    </form>
  );
}

export default function App() {
  const [phase, setPhase] = useState("idle"); // idle | loading | preparing | ready
  const [device, setDevice] = useState(null);
  const [progress, setProgress] = useState({ loaded: 0, total: 0, retrying: false });
  const [error, setError] = useState(null);
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState(null);
  const [input, setInput] = useState("");
  const [settings, setSettings] = useState(loadSettings);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [examplesOpen, setExamplesOpen] = useState(true);
  const live = useRef({});
  live.current = { phase, busy, pending, settings };
  const endRef = useRef(null), inputRef = useRef(null), dockRef = useRef(null), mainRef = useRef(null);

  useEffect(() => { try { localStorage.setItem("answerSettings", JSON.stringify(settings)); } catch { /* storage blocked */ } }, [settings]);
  useEffect(() => { if (messages.length) endRef.current?.scrollIntoView({ block: "end" }); }, [messages]);
  useLayoutEffect(() => { // keep the last message clear of the message box, whatever its height
    const ro = new ResizeObserver(() => mainRef.current.style.setProperty("--dock", dockRef.current.offsetHeight + "px"));
    ro.observe(dockRef.current);
    return () => ro.disconnect();
  }, []);

  const load = () => {
    if (live.current.phase !== "idle") return;
    setError(null); setPhase("loading"); live.current.phase = "loading";
    worker.postMessage({ type: "load" });
  };
  const generate = (text) => {
    setBusy(true); live.current.busy = true;
    setMessages((m) => [...m, { id: Date.now() + "a", role: "assistant", text: "", parts: [], streaming: true }]);
    // Each question is answered on its own: a model this small does poorly with long histories.
    worker.postMessage({ type: "generate", messages: [{ role: "system", content: SYSTEM }, { role: "user", content: text }], settings: live.current.settings });
  };
  const ask = (raw) => {
    const text = raw.trim();
    if (!text || live.current.busy || live.current.pending) return false;
    setError(null); setExamplesOpen(false); setSettingsOpen(false);
    setMessages((m) => [...m, { id: Date.now() + "u", role: "user", text }]);
    if (live.current.phase !== "ready") { setPending(text); live.current.pending = text; load(); }
    else generate(text);
    return true;
  };

  useEffect(() => {
    const settle = (m) => m.map((x) => (x.streaming ? { ...x, streaming: false, parts: null } : x));
    worker.onmessage = ({ data }) => {
      if (data.type === "progress") setProgress({ loaded: data.loaded, total: data.total, retrying: !!data.retrying });
      else if (data.type === "preparing") { setPhase("preparing"); live.current.phase = "preparing"; }
      else if (data.type === "ready") {
        setPhase("ready"); live.current.phase = "ready"; setDevice(data.device);
        if (data.device !== "webgpu") setMessages((m) => [...m, { id: "wasm", role: "note", text: "Your browser has no WebGPU, so a lower-quality 4-bit version is running on the CPU. Answers will be slower and less accurate, especially in Urdu. Chrome or Edge on a computer gives the best results." }]);
        const p = live.current.pending;
        if (p) { setPending(null); live.current.pending = null; generate(p); }
        else inputRef.current?.focus();
      } else if (data.type === "token") {
        setMessages((m) => { const c = m.slice(); const last = c[c.length - 1]; c[c.length - 1] = { ...last, text: last.text + data.text, parts: [...(last.parts || []), data.text] }; return c; });
      } else if (data.type === "done") {
        setMessages(settle); // drop the per-word spans so long chats stay light
        setBusy(false); live.current.busy = false; inputRef.current?.focus();
      } else if (data.type === "error") {
        setMessages((m) => settle(m.filter((x) => !(x.streaming && !x.text))));
        setBusy(false); live.current.busy = false; setPending(null); live.current.pending = null;
        if (live.current.phase !== "ready") { setPhase("idle"); live.current.phase = "idle"; }
        setError(data.message);
      }
    };
  }, []);

  const submit = (e) => { e.preventDefault(); if (ask(input)) setInput(""); };
  const working = busy || phase === "loading" || phase === "preparing";
  const lastAnswer = messages.findLast((m) => m.role === "assistant" && m.text && !m.streaming);
  const menu = [
    { label: "New chat", icon: <NewChatIcon />, disabled: busy || !!pending || !messages.length, onClick: () => { setMessages([]); setError(null); setExamplesOpen(true); } },
    { label: examplesOpen ? "Hide examples" : "Show examples", icon: <ExamplesIcon />, onClick: () => setExamplesOpen((o) => !o) },
    { label: "Copy last answer", icon: <CopyIcon />, disabled: !lastAnswer, onClick: () => navigator.clipboard?.writeText(lastAnswer.text) },
  ];

  return (
    <>
      <main ref={mainRef}>
        <header>
          <BotAvatar type="clover" size={64} state={working ? "working" : phase === "ready" ? "default" : "sleeping"} />
          <div>
            <Title />
            <p className="sub">A small bilingual assistant, fine-tuned from Qwen2.5-0.5B. It can get facts wrong. <a href="https://github.com/zarshamwaleed/LLM_project" target="_blank" rel="noopener">Code and report on GitHub</a></p>
          </div>
        </header>

        {error && <div className="error enter" role="alert">Something went wrong: {error}. {phase === "ready" ? "Try asking again." : "Try loading again, or reload the page."}</div>}

        <LoadCard phase={phase} device={device} progress={progress} pending={pending} onLoad={load} />

        <div id="log" aria-live="polite">{messages.map((m) => <Message key={m.id} m={m} />)}<div className="end" ref={endRef} /></div>
      </main>

      <div className="dock" ref={dockRef}>
        <div className="dock-in">
          <Settings open={settingsOpen} settings={settings} setSettings={setSettings} />
          <div className="fold" data-collapsed={examplesOpen && !settingsOpen ? undefined : ""} inert={examplesOpen && !settingsOpen ? undefined : ""}>
            <div>
              <div className="examples">
                {EXAMPLES.map((t, i) => (
                  <button type="button" key={t} dir="auto" className={"chip enter" + (isUrdu(t) ? " urdu" : "")} style={{ "--i": i }} disabled={busy || !!pending} onClick={() => ask(t)}>{t}</button>
                ))}
              </div>
            </div>
          </div>
          <Composer value={input} onChange={setInput} onSubmit={submit} canSend={!busy && !pending && !!input.trim()} busy={busy} inputRef={inputRef}
            settingsOpen={settingsOpen} onSettings={() => setSettingsOpen((o) => !o)} menu={menu} />
          <p className="foot">Answers can be wrong. CC BY-NC-SA 4.0. Effects from <a href="https://libraries.dev" target="_blank" rel="noopener">libraries.dev</a>.</p>
        </div>
      </div>
    </>
  );
}

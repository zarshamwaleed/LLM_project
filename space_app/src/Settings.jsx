import { useLayoutEffect, useRef, useState } from "react";
import { Liquid } from "liquid-gooey";

export const DEFAULTS = { temperature: 0, top_p: 0.9, max_new_tokens: 256, repetition_penalty: 1.1 };

export function loadSettings() {
  const s = { ...DEFAULTS };
  try {
    const saved = JSON.parse(localStorage.getItem("answerSettings") || "{}");
    for (const k in DEFAULTS) if (Number.isFinite(saved[k])) s[k] = saved[k];
  } catch { /* storage can be blocked: the defaults still work */ }
  return s;
}

const SLIDERS = [
  { key: "temperature", label: "Temperature", min: 0, max: 1.5, step: 0.1,
    hint: "0 always picks the most likely word: best for facts and translation. Higher values are more varied, but make more mistakes." },
  { key: "top_p", label: "Top-p", min: 0.1, max: 1, step: 0.05, sampling: true,
    hint: "Used only when temperature is above 0: picks from the most likely words that together make up this share." },
  { key: "max_new_tokens", label: "Maximum answer length", min: 32, max: 512, step: 32, int: true,
    hint: "In tokens (word pieces). Longer answers take longer." },
  { key: "repetition_penalty", label: "Repetition penalty", min: 1, max: 1.5, step: 0.05,
    hint: "Discourages repeating the same words. 1 turns it off; too high can make answers odd." },
];

const THUMB = 24;
// Numbers of the "move" demo on libraries.dev/gooey: the drop trails the thumb.
const MOVE = { springiness: 0.5, wobble: 0.5, stretch: 0.6, trail: 0.35 };

function GooeySlider({ field, value, disabled, onChange }) {
  const [width, setWidth] = useState(0);
  const box = useRef(null);
  useLayoutEffect(() => {
    const measure = () => setWidth(box.current.clientWidth);
    measure();
    const ro = new ResizeObserver(measure); ro.observe(box.current);
    return () => ro.disconnect();
  }, []);
  const x = ((value - field.min) / (field.max - field.min)) * Math.max(0, width - THUMB);
  return (
    <div className="sl" ref={box}>
      {/* A real range input on top keeps the keyboard, touch and screen readers working. */}
      <input type="range" id={field.key} min={field.min} max={field.max} step={field.step} value={value} disabled={disabled}
        aria-describedby={field.key + "-hint"} onChange={(e) => onChange(Number(e.target.value))} />
      <Liquid blur={6} contrast={18} fill="#525252" className="sl-goo" aria-hidden="true">
        <div className="sl-track" />
        <Liquid.Item effect="move" move={MOVE}>
          <div className="sl-thumb" style={{ transform: `translateX(${x}px)` }} />
        </Liquid.Item>
      </Liquid>
    </div>
  );
}

export default function Settings({ open, settings, setSettings }) {
  return (
    <div id="settings" className="fold" data-collapsed={open ? undefined : ""} inert={open ? undefined : ""}>
      <div>
        <div className="panel">
          {SLIDERS.map((f, i) => {
            const off = f.sampling && settings.temperature === 0;
            return (
              <div className={"set enter" + (off ? " off" : "")} style={{ "--i": i }} key={f.key}>
                <label htmlFor={f.key}>{f.label}</label>
                <output htmlFor={f.key}>{f.int ? settings[f.key] : settings[f.key].toFixed(2)}</output>
                <GooeySlider field={f} value={settings[f.key]} disabled={off} onChange={(v) => setSettings((s) => ({ ...s, [f.key]: v }))} />
                <p className="hint" id={f.key + "-hint"}>{f.hint}</p>
              </div>
            );
          })}
          <div className="setfoot enter" style={{ "--i": SLIDERS.length }}>
            <p className="hint">Changes apply to your next question.</p>
            <button type="button" className="chip" onClick={() => setSettings({ ...DEFAULTS })}>Reset to defaults</button>
          </div>
        </div>
      </div>
    </div>
  );
}

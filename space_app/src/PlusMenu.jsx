import { useEffect, useRef, useState } from "react";
import { Liquid } from "liquid-gooey";
import { PlusIcon } from "./icons.jsx";

// The gooey "plus menu" from libraries.dev/gooey, with its own numbers.
const KNOBS = { openDur: 550, closeDur: 250, openStagger: 40, closeStagger: 0, anticipDist: 5, anticipDur: 700, iconDur: 180, iconDelay: 120 };
const EASE = { bouncy: "cubic-bezier(0.34, 1.56, 0.64, 1)", snappy: "cubic-bezier(0.22, 1, 0.36, 1)" };
const SHADOW = "0 0 0 1px rgba(255, 255, 255, 0.04) inset, 0 1px 0 0 rgba(255, 255, 255, 0.03) inset, 0 0 0 1px rgba(0, 0, 0, 0.06), 0 2px 6px 0 rgba(0, 0, 0, 0.05), 0 4px 42px 0 rgba(0, 0, 0, 0.24)";
const FAN = [[-54, -34], [0, -64], [54, -34]];
// Same radius, turned to the right: at the left edge of a phone the first one would leave the screen.
const FAN_EDGE = [[-6, -64], [45, -45], [64, 6]];

export default function PlusMenu({ items, narrow }) {
  const [open, setOpen] = useState(false);
  const [anticipating, setAnticipating] = useState(false);
  const timer = useRef(null), root = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);

  const toggle = () => {
    if (open) { // the button dips before it swallows the others
      clearTimeout(timer.current);
      setAnticipating(false);
      requestAnimationFrame(() => setAnticipating(true));
      timer.current = setTimeout(() => setAnticipating(false), KNOBS.anticipDur);
    }
    setOpen((o) => !o);
  };

  useEffect(() => {
    if (!open) return;
    const away = (e) => { if (!root.current?.contains(e.target)) toggle(); };
    const esc = (e) => { if (e.key === "Escape") toggle(); };
    document.addEventListener("pointerdown", away); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", away); document.removeEventListener("keydown", esc); };
  }, [open]);

  const motion = open
    ? { dur: KNOBS.openDur, ease: EASE.bouncy, stagger: KNOBS.openStagger }
    : { dur: KNOBS.closeDur, ease: EASE.snappy, stagger: KNOBS.closeStagger };
  const fan = narrow ? FAN_EDGE : FAN;

  return (
    <div className="pm-root" ref={root}>
      <Liquid blur={6} contrast={18} fill="#202020" shadow={SHADOW} className={`pm ${open ? "pm-open" : ""} ${anticipating ? "pm-anticipating" : ""}`}
        style={{ "--pm-anticip": `${KNOBS.anticipDist}px`, "--pm-anticip-dur": `${KNOBS.anticipDur}ms`, "--pm-icon-dur": `${KNOBS.iconDur}ms` }}>
        {items.map((item, i) => (
          <Liquid.Item key={item.label} className="pm-slot" x={open ? fan[i][0] : 0} y={open ? fan[i][1] : 0}
            transition={{ duration: motion.dur, ease: motion.ease }} delay={i * motion.stagger}>
            <button type="button" className="pm-btn pm-sat" aria-label={item.label} title={item.label} tabIndex={open ? 0 : -1} aria-hidden={!open}
              disabled={item.disabled} onClick={() => { toggle(); item.onClick(); }}>
              <span className="pm-sat-icon" style={{ transitionDelay: open ? `${KNOBS.iconDelay + i * motion.stagger}ms` : "0ms" }}>{item.icon}</span>
            </button>
          </Liquid.Item>
        ))}
        <Liquid.Item className="pm-slot">
          <button type="button" className="pm-btn pm-main" aria-expanded={open} aria-label={open ? "Close menu" : "Open menu"} onClick={toggle}>
            <span className="pm-plus"><PlusIcon /></span>
          </button>
        </Liquid.Item>
      </Liquid>
    </div>
  );
}

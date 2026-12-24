// Arrow, plus and chevron are the icons from the metal-fx demo (MIT).
const line = { fill: "none", stroke: "currentColor", strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true };

export const ArrowUpIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" strokeWidth="2" {...line}><line x1="12" y1="19" x2="12" y2="5" /><polyline points="5 12 12 5 19 12" /></svg>
);
export const PlusIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" strokeWidth="2" {...line}><line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" /></svg>
);
export const ChevronIcon = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" strokeWidth="1.5" {...line}><path d="M5 7l3 3 3-3" /></svg>
);
export const NewChatIcon = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" strokeWidth="1.4" {...line}><path d="M9 1.5H4A1.5 1.5 0 0 0 2.5 3v10A1.5 1.5 0 0 0 4 14.5h8a1.5 1.5 0 0 0 1.5-1.5V6z" /><path d="M9 1.5V6h4.5" /></svg>
);
export const ExamplesIcon = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" strokeWidth="1.4" {...line}><path d="M2 3.5h12v7.5H8l-3 2.5V11H2z" /><path d="M5 6h6M5 8.3h4" /></svg>
);
export const CopyIcon = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" strokeWidth="1.4" {...line}><rect x="5.5" y="5.5" width="8.5" height="8.5" rx="1.5" /><path d="M10.5 5.5V3.5A1.5 1.5 0 0 0 9 2H3.5A1.5 1.5 0 0 0 2 3.5V9a1.5 1.5 0 0 0 1.5 1.5h2" /></svg>
);

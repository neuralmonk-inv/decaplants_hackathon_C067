"use client";

import { useEffect, useState } from "react";

const CYCLE_MS = 11000;
const GLASS = "M102 134 H198 V226 C198 282 102 282 102 226 Z";

function mix(from, to, t) {
  const amount = Math.min(1, Math.max(0, t));
  return from.map((channel, index) => Math.round(channel + (to[index] - channel) * amount));
}

function rgb(channels) {
  return `rgb(${channels.join(", ")})`;
}

function chargeOf(progress) {
  if (progress < 0.8) return progress / 0.8;
  return 1;
}

export default function Reactor({ reactor }) {
  const feeds = reactor?.feeds || [];
  const [feedId, setFeedId] = useState(0);
  const [progress, setProgress] = useState(0);
  const [still, setStill] = useState(false);
  const feed = feeds[feedId] || feeds[0];

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const apply = () => setStill(media.matches);
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, []);

  useEffect(() => {
    if (still || !feed) {
      setProgress(1);
      return undefined;
    }
    let start = performance.now();
    let frame = 0;
    const tick = (now) => {
      setProgress(((now - start) % CYCLE_MS) / CYCLE_MS);
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [still, feedId, feed]);

  if (!feed) return null;

  const setpoint = Number(reactor.setpoint);
  const charge = still ? 1 : chargeOf(progress);
  const batch = setpoint + (feed.batch_end - setpoint) * charge;
  const hotness = Math.min(1, Math.max(0, (batch - setpoint) / Math.max(feed.batch_end - setpoint, 1)));
  const deep = rgb(mix([168, 190, 180], [198, 164, 146], hotness));
  const surface = rgb(mix([214, 228, 220], [232, 208, 192], hotness));
  const jacketEdge = feed.pinned ? "#a88878" : "#6f9082";
  const jacketMid = feed.pinned ? "#e3cdc2" : "#c9ddd4";
  const level = 58 + charge * 78;
  const liquidTop = 282 - level;
  const elapsed = feed.hours * charge;
  const spare = feed.margin_kW >= 0;

  return (
    <section className="my-10 border border-[var(--line)] bg-[var(--paper)]">
      <header className="border-b border-[var(--line)] px-5 py-5 md:px-7">
        <p className="kicker">{reactor.name}</p>
        <h2 className="mb-2">The dose, in the vessel</h2>
        <p className="m-0 max-w-[62ch] text-[15px] leading-relaxed text-[var(--ink-muted)]">
          B is fed from the head. A few seconds stand in for the real charge. The temperature is the equilibrium this jacket can hold.
        </p>
      </header>
      <div className="grid items-center gap-2 px-3 py-6 md:grid-cols-[minmax(240px,340px)_1fr] md:gap-8 md:px-7 md:py-8">
        <svg viewBox="0 0 300 340" role="img" aria-label={`${reactor.name}, ${feed.label}, batch ${batch.toFixed(1)} degrees`} className="w-full">
          <defs>
            <linearGradient id="decaos-jacket" x1="0" x2="1">
              <stop offset="0" stopColor={jacketEdge} />
              <stop offset="0.45" stopColor={jacketMid} />
              <stop offset="1" stopColor={jacketEdge} />
            </linearGradient>
            <linearGradient id="decaos-glass" x1="0" x2="1">
              <stop offset="0" stopColor="#ffffff" />
              <stop offset="0.16" stopColor="#f7f4ee" />
              <stop offset="1" stopColor="#e4dccf" />
            </linearGradient>
            <linearGradient id="decaos-liquid" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={surface} />
              <stop offset="0.22" stopColor={deep} />
              <stop offset="1" stopColor={deep} />
            </linearGradient>
            <linearGradient id="decaos-sheen" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#ffffff" stopOpacity="0" />
              <stop offset="0.22" stopColor="#ffffff" stopOpacity="0.7" />
              <stop offset="1" stopColor="#ffffff" stopOpacity="0" />
            </linearGradient>
            <clipPath id="decaos-glass-clip">
              <path d={GLASS} />
            </clipPath>
          </defs>
          <ellipse cx="150" cy="312" rx="64" ry="6" fill="#1c1915" opacity="0.05" />
          <path d="M86 126 H214 V232 C214 300 86 300 86 232 Z" fill="url(#decaos-jacket)" />
          <rect x="70" y="114" width="160" height="16" rx="8" fill="url(#decaos-jacket)" />
          <path d={GLASS} fill="url(#decaos-glass)" stroke="#ddd4c6" strokeWidth="1" />
          <g clipPath="url(#decaos-glass-clip)">
            <rect x="96" y={liquidTop} width="108" height="200" fill="url(#decaos-liquid)" />
            <ellipse cx="150" cy={liquidTop + 1} rx="46" ry="3.5" fill="#f7f4ee" opacity="0.5" />
            <rect x="112" y="140" width="4" height="120" rx="2" fill="url(#decaos-sheen)" />
            {[0, 1, 2].map((drop) => (
              <circle key={`${feed.label}-${drop}`} cx="184" cy={still ? 176 : 158} r="2.6" fill="#b08978">
                {still ? null : (
                  <>
                    <animate attributeName="cy" values="158;236" dur={feed.pinned ? "0.9s" : "1.9s"} begin={`${drop * (feed.pinned ? 0.28 : 0.58)}s`} repeatCount="indefinite" />
                    <animate attributeName="opacity" values="0;0.9;0.9;0" keyTimes="0;0.12;0.7;1" dur={feed.pinned ? "0.9s" : "1.9s"} begin={`${drop * (feed.pinned ? 0.28 : 0.58)}s`} repeatCount="indefinite" />
                  </>
                )}
              </circle>
            ))}
          </g>
          <path d="M214 62 H190 Q182 62 182 70 V150" fill="none" stroke="#b08978" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
          <g clipPath="url(#decaos-glass-clip)">
            <g>
              {still ? null : (
                <animateTransform attributeName="transform" type="rotate" from="0 150 244" to="360 150 244" dur="9s" repeatCount="indefinite" />
              )}
              <ellipse cx="150" cy="244" rx="22" ry="3.4" fill="#5c554c" transform="rotate(-28 150 244)" />
              <ellipse cx="150" cy="244" rx="22" ry="3.4" fill="#5c554c" transform="rotate(62 150 244)" />
            </g>
          </g>
          <line x1="150" y1="52" x2="150" y2="244" stroke="#5c554c" strokeWidth="1.6" />
          <circle cx="150" cy="244" r="2.6" fill="#5c554c" />
          <rect x="143" y="34" width="14" height="26" rx="7" fill="#5c554c" />
          <rect x="146" y="26" width="8" height="10" rx="2" fill="#5c554c" />
        </svg>
        <div className="grid gap-6 px-2 md:px-0">
          <div role="group" aria-label="Feed" className="inline-flex w-fit border border-[var(--line)]">
            {feeds.map((item, index) => (
              <button
                key={item.label}
                type="button"
                aria-pressed={index === feedId}
                className="cursor-pointer border-0 bg-transparent px-3.5 py-2 text-[13px] tracking-[0.04em] text-[var(--ink)] aria-pressed:bg-[#7d9a8c] aria-pressed:text-[#f7f4ee]"
                onClick={() => {
                  setFeedId(index);
                  setProgress(0);
                }}
              >
                {item.label}
              </button>
            ))}
          </div>
          <div className="grid grid-cols-3 divide-x divide-[var(--line)] border-y border-[var(--line)]">
            <Readout label="Elapsed" value={elapsed.toFixed(2)} unit="h" />
            <Readout label="Batch" value={batch.toFixed(1)} unit="°C" hot={!spare && charge > 0.35} />
            <Readout label="Jacket" value={feed.jacket.toFixed(0)} unit="°C" />
          </div>
          <Trace setpoint={setpoint} end={feed.batch_end} charge={charge} floor={Number(reactor.jacket_min)} />
          <p className="m-0 max-w-[46ch] text-sm leading-relaxed text-[var(--ink-muted)]">
            {feed.note} {spare ? `${feed.margin_kW} kW still spare.` : `${Math.abs(feed.margin_kW)} kW beyond the jacket.`} Floor {reactor.jacket_min} °C.
          </p>
        </div>
      </div>
    </section>
  );
}

function Readout({ label, value, unit, hot }) {
  return (
    <div className="px-3 py-3 first:pl-0">
      <p className="m-0 text-[11px] tracking-[0.14em] uppercase text-[var(--ink-muted)]">{label}</p>
      <p className="m-0 font-serif text-[1.7rem] leading-none tracking-tight whitespace-nowrap md:text-[2.4rem]" style={hot ? { color: "#b08978" } : undefined}>
        {value}
        <span className="ml-1 align-baseline font-sans text-[0.42em] tracking-[0.08em] text-[var(--ink-muted)]">{unit}</span>
      </p>
    </div>
  );
}

function Trace({ setpoint, end, charge, floor }) {
  const low = Math.min(floor, setpoint) - 6;
  const high = Math.max(end, setpoint) + 8;
  const yOf = (temperature) => 16 + (1 - (temperature - low) / (high - low)) * 78;
  const points = Array.from({ length: 40 }, (_, index) => {
    const step = index / 39;
    if (step > charge) return null;
    const temperature = setpoint + (end - setpoint) * step;
    return [36 + step * 300, yOf(temperature)];
  }).filter(Boolean);
  const tip = points[points.length - 1];
  const area = tip ? [`36,${yOf(setpoint)}`, ...points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`), `${tip[0].toFixed(1)},96`, "36,96"].join(" ") : "";
  const line = points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

  return (
    <svg viewBox="0 0 360 112" className="w-full" aria-hidden="true">
      {[0.25, 0.5, 0.75].map((mark) => (
        <line key={mark} x1="36" x2="344" y1={16 + mark * 78} y2={16 + mark * 78} stroke="#d2c8b8" strokeWidth="1" />
      ))}
      <line x1="36" x2="344" y1={yOf(setpoint)} y2={yOf(setpoint)} stroke="#7d9a8c" strokeDasharray="2 4" strokeWidth="1" />
      {area ? <polygon points={area} fill="#c4a090" opacity="0.18" /> : null}
      {line ? <polyline points={line} fill="none" stroke="#c4a090" strokeWidth="1.75" /> : null}
      {tip ? (
        <>
          <circle cx={tip[0]} cy={tip[1]} r="6" fill="#c4a090" opacity="0.22" />
          <circle cx={tip[0]} cy={tip[1]} r="2.4" fill="#c4a090" />
        </>
      ) : null}
      <text x="0" y={yOf(setpoint) + 3} fill="#7d9a8c" fontSize="11" fontFamily="Georgia, serif">{setpoint.toFixed(0)}</text>
      {end - setpoint > 1 ? (
        <text x="0" y={yOf(end) + 3} fill="#b08978" fontSize="11" fontFamily="Georgia, serif">{end.toFixed(0)}</text>
      ) : null}
    </svg>
  );
}

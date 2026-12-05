"use client";
import { AlertTriangle, ArrowUp, Cpu, Info, Loader2, Mic, Sparkles, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import clsx from "clsx";
import { useForge } from "@/lib/store";
import ApiKeySettings from "./ApiKeySettings";
import { activeAi } from "@/lib/llm";
import type { Change, Message, ParamValue } from "@/lib/types";
import { FixTable, ReviewStrip } from "./Review";

const SUGGEST: Record<string, string[]> = {
  wheel: ["Make the wheel 20% wider", "Add traction grooves", "Change the shaft hole to 6 mm", "Add six evenly spaced mounting holes", "Round the outer edges", "Print it without supports"],
  bracket: ["Will it hold 5 kg on the shelf?", "Make it as light as possible for 5 kg", "Make the bracket thicker", "Add a gusset", "Use M5 holes", "Add slotted holes"],
  enclosure: ["Add ventilation slots", "Add a USB port", "Make it 10 mm taller", "Use 2.5 mm walls"],
  spur_gear: ["Make it helical", "Use 32 teeth", "Add a hub", "Make it module 2", "Add lightening holes"],
  shaft_coupler: ["Add a clamp slot", "Use two set screws per side", "Make it 30 mm long"],
  mounting_plate: ["Will it take 200 N?", "Add countersinks", "Make it 6 mm thick", "Add a NEMA 17 pattern"],
  gear_pair: ["Make it a 4:1 ratio", "Use a 20° helix", "Use module 2", "Remove the base plate"],
  timing_pulley: ["Use 30 teeth", "Use an HTD 3M belt", "Remove the flanges", "Change the bore to 6.35 mm"],
  belt_drive: ["Make it a 3:1 ratio", "Use a 9 mm belt", "Put it on a base plate", "Use HTD 3M pulleys"],
  bearing_housing: ["Make it a pillow block", "Use a 6001 bearing", "Thicker walls", "Will it hold 300 N?"],
  threaded_fastener: ["Make it M6", "Make it a nut", "Make it 40 mm long", "Use nominal size, no clearance"],
  custom: ["Add a 2 mm chamfer", "Make it 30 mm tall", "Add an M5 tapped hole", "Will it hold 10 kg?"],
  motor_mount: ["Use a 6 mm plate", "Remove the gussets", "Make the shaft 100 mm long", "Use a 5 mm shaft"],
  sheet_metal_bracket: ["Make it a U-channel", "Make it 1.5 mm thick", "Make it 80 mm wide"],
  snap_fit: ["Make it 25 mm long", "Make the hook 2 mm deep", "Make it thicker"],
  hinge: ["Use 7 knuckles", "Make the leaves thicker", "Make it 60 mm long", "Use a 4 mm pin"],
  standoff: ["Make it 20 mm long", "Make it M4", "Make it round", "Make it a spacer"],
};

/** Honest progress: elapsed seconds since the indicator appeared. */
export function Elapsed() {
  const [t0] = useState(() => Date.now());
  const [now, setNow] = useState(t0);
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), 250); return () => clearInterval(id); }, []);
  const s = (now - t0) / 1000;
  return s >= 1 ? <span className="font-mono text-slate-600">{s.toFixed(0)} s</span> : null;
}

function fmtVal(v: ParamValue | null | undefined) {
  if (typeof v === "number") return Number.isInteger(v) ? String(v) : String(+v.toFixed(3));
  if (typeof v === "boolean") return v ? "on" : "off";
  return String(v ?? "—").replace(/_/g, " ");
}

function ChangeChips({ changes }: { changes: Change[] }) {
  if (!changes.length) return null;
  return (
    <div className="mt-2 flex flex-wrap gap-1">
      {changes.map((c) => (
        <span key={c.param} className="inline-flex items-center gap-1 rounded-md bg-white/[0.04] px-1.5 py-0.5 font-mono text-[11px] text-slate-300 ring-1 ring-white/[0.07]">
          <span className="text-slate-500">{c.label}</span>
          {c.from !== null && c.from !== undefined && <span className="text-slate-500 line-through decoration-slate-600">{fmtVal(c.from)}</span>}
          <span className="font-medium text-slate-50">{fmtVal(c.to)}</span>{c.unit ? <span className="text-slate-500">{c.unit}</span> : null}
        </span>
      ))}
    </div>
  );
}

function Bubble({ m }: { m: Message }) {
  const versions = useForge((s) => s.project?.versions || []);
  const v = m.version_id ? versions.find((x) => x.id === m.version_id) : null;
  if (m.role === "system") {
    return (
      <div className="flex items-start gap-2 px-1 text-[12px] text-slate-500">
        <Info size={12} className="mt-0.5 shrink-0" /><div>{m.content}{v && <span className="ml-1 font-mono text-slate-600">→ v{v.number}</span>}
        {m.meta?.changes && <ChangeChips changes={m.meta.changes} />}</div>
      </div>
    );
  }
  const user = m.role === "user";
  const meta = m.meta;
  return (
    <div className={clsx("flex", user && "justify-end")}>
      <div className={clsx("text-[13px] leading-relaxed", user ? "max-w-[88%] rounded-lg bg-white/[0.07] px-3 py-2 text-slate-100" : "w-full px-1 text-slate-200", m.pending && "opacity-70")}>
        <div className="whitespace-pre-wrap">{m.content}</div>
        {meta?.changes && <ChangeChips changes={meta.changes} />}
        {meta?.review && <FixTable outcome={meta.review} compact />}
        {!!meta?.assumptions?.length && (
          <ul className="mt-2 space-y-0.5 text-[12px] text-slate-400">
            {meta.assumptions.map((a, i) => <li key={i} className="flex gap-1.5"><span className="text-slate-600">•</span>{a}</li>)}
          </ul>
        )}
        {!!meta?.errors?.length && (
          <ul className="mt-2 space-y-1 rounded-lg bg-red-500/[0.08] p-2 text-[12px] text-red-300 ring-1 ring-red-500/20">
            {meta.errors.map((a, i) => <li key={i} className="flex gap-1.5"><AlertTriangle size={11} className="mt-0.5 shrink-0" />{a}</li>)}
          </ul>
        )}
        {!!meta?.warnings?.length && (
          <ul className="mt-2 space-y-0.5 text-[12px] text-amber-300/90">
            {meta.warnings.map((a, i) => <li key={i} className="flex gap-1.5"><AlertTriangle size={11} className="mt-0.5 shrink-0" />{a}</li>)}
          </ul>
        )}
        {!user && meta && (
          <div className="mt-2 flex items-center gap-2 text-[11px] text-slate-500">
            <span className="inline-flex items-center gap-1 rounded bg-white/5 px-1.5 py-0.5">
              {meta.engine === "llm" ? <Sparkles size={9} /> : <Cpu size={9} />}
              {meta.engine === "llm" ? `${meta.provider && meta.provider !== "anthropic" ? meta.provider_label || meta.provider : "Claude"} · ${meta.model}${meta.key_source === "user" ? " · your key" : ""}` : meta.engine === "rules" ? "Rule-based parser" : meta.engine === "fea" ? "FEA · gmsh + scikit-fem" : meta.engine === "import" ? "STEP import · OpenCascade" : meta.engine === "measure" ? "Measured · OpenCascade B-rep" : meta.engine === "review" ? "Design review · rules, verified by rebuild" : meta.engine}
            </span>
            {meta.action && <span className="capitalize">{meta.action}</span>}
            {(meta.attempts || 1) > 1 && <span>{meta.attempts} attempts (validated repair)</span>}
            {v && <span className="ml-auto font-mono">→ v{v.number}</span>}
          </div>
        )}
      </div>
    </div>
  );
}

// The browser's own speech recognition (Web Speech API). Not in TypeScript's DOM types.
interface SpeechResultEvent { resultIndex: number; results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> }
interface Recogniser {
  lang: string; continuous: boolean; interimResults: boolean;
  onresult: ((e: SpeechResultEvent) => void) | null; onend: (() => void) | null; onerror: ((e: { error: string }) => void) | null;
  start(): void; stop(): void;
}
function speechRecognition(): (new () => Recogniser) | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: new () => Recogniser; webkitSpeechRecognition?: new () => Recogniser };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/** Dictation into the prompt box. The browser turns speech into text; FORGE only ever gets the
 *  text, and nothing is sent until the user presses Enter, so a mis-heard request can be fixed
 *  first. Hidden in browsers without speech recognition. */
function useDictation(text: string, setText: (t: string) => void) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const rec = useRef<Recogniser | null>(null);
  const base = useRef("");
  useEffect(() => { setSupported(!!speechRecognition()); return () => rec.current?.stop(); }, []);
  const toggle = () => {
    if (listening) { rec.current?.stop(); return; }
    const R = speechRecognition();
    if (!R) return;
    const r = new R();
    r.lang = "en-US"; r.continuous = false; r.interimResults = true;
    base.current = text.trim();
    r.onresult = (e) => {
      let heard = "";
      for (let i = 0; i < e.results.length; i++) heard += e.results[i][0].transcript;
      setText((base.current ? base.current + " " : "") + heard.trim());
    };
    r.onerror = (e) => setError(e.error === "not-allowed" ? "Microphone access was refused." : e.error === "no-speech" ? "Nothing was heard." : `Voice input failed (${e.error}).`);
    r.onend = () => { setListening(false); rec.current = null; };
    rec.current = r;
    setError(null);
    setListening(true);
    try { r.start(); } catch { setListening(false); setError("Voice input couldn't start."); }
  };
  return { supported, listening, error, toggle };
}

export function PromptBox({ autoFocus, large }: { autoFocus?: boolean; large?: boolean }) {
  const [text, setText] = useState("");
  const { sendMessage, busy, build } = useForge();
  const ref = useRef<HTMLTextAreaElement>(null);
  const voice = useDictation(text, setText);
  useEffect(() => { if (autoFocus) ref.current?.focus(); }, [autoFocus]);
  const submit = async () => {
    const t = text.trim();
    if (!t || busy) return;
    setText("");
    await sendMessage(t);
  };
  return (
    <div className={clsx("relative rounded-lg bg-raised ring-1 ring-white/10 transition focus-within:ring-accent/70")}>
      <textarea ref={ref} value={text} onChange={(e) => setText(e.target.value)} rows={large ? 3 : 2}
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } }}
        placeholder={build ? "Describe a change… e.g. “make it 20% wider and add traction grooves”" : "Describe a part with dimensions, e.g. “a 65 mm wheel, 15 mm wide, 4 mm D-shaft…”"}
        className={clsx("block w-full resize-none bg-transparent px-3.5 pt-3 pb-10 text-slate-100 outline-none placeholder:text-slate-600", large ? "text-[14px]" : "text-[13px]")} />
      <div className="absolute inset-x-2 bottom-2 flex items-center">
        <span className="px-1.5 text-[11px] text-slate-600" data-testid="prompt-hint">
          {voice.listening ? "Listening… speak your request, then check it and press Enter" : voice.error ?? "Enter to send · Shift+Enter for newline"}
        </span>
        {voice.supported && (
          <button onClick={voice.toggle} disabled={!!busy} data-testid="voice-button" aria-pressed={voice.listening}
            aria-label={voice.listening ? "Stop listening" : "Speak your request"}
            title="Speak your request. Your browser turns the speech into text (in Chrome the audio goes to Google's speech service); FORGE receives only the text, and nothing is sent until you press Enter."
            className={clsx("ml-auto mr-1 grid h-7 w-7 place-items-center rounded-md transition disabled:opacity-40",
              voice.listening ? "bg-red-500/20 text-red-300 ring-1 ring-red-500/40" : "text-slate-400 hover:bg-white/5 hover:text-slate-100")}>
            {voice.listening ? <Square size={12} /> : <Mic size={14} />}
          </button>
        )}
        <button onClick={submit} disabled={!text.trim() || !!busy} aria-label="Send"
          className={clsx(!voice.supported && "ml-auto", "grid h-7 w-7 place-items-center rounded-md bg-accent text-on-accent transition hover:bg-accent-hover disabled:bg-white/10 disabled:text-slate-500")}>
          {busy?.kind === "chat" ? <Loader2 size={14} className="animate-spin" /> : <ArrowUp size={15} />}
        </button>
      </div>
    </div>
  );
}

export default function Assistant() {
  const { project, build, busy, sendMessage, health, userKey, keyProvider } = useForge();
  const ai = activeAi(health, userKey, keyProvider);
  const end = useRef<HTMLDivElement>(null);
  const msgs = project?.messages || [];
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs.length, busy]);
  const sugg = build ? SUGGEST[build.spec.template] || [] : [];
  return (
    <div className="flex h-full flex-col">
      <div className="min-h-0 flex-1 space-y-3.5 overflow-y-auto px-3 py-3">
        {msgs.length === 0 && (
          <div className="px-1 py-1 text-[13px] leading-relaxed text-slate-400">
            <div className="mb-1 font-medium text-slate-200">Engineering assistant</div>
            Describe a part or a change in plain language. I translate it into a validated parametric spec — the
            geometry itself is always built by the OpenCascade kernel, never invented.
            <div className="mt-2 text-[12px] text-slate-500">
              Interpreter: {ai ? `${ai.name} (${ai.model}${ai.yours ? ", your key" : ""})` : "offline rule-based parser"}
            </div>
            {!userKey && !health?.llm.configured && health?.llm.byok && (
              <div className="mt-3 border-t border-white/[0.06] pt-3">
                <div className="mb-1.5 text-[12px] text-slate-300">{(health.llm.providers?.length ?? 1) > 1
                  ? "Use an AI model with your own key (optional; some providers have a free tier)"
                  : "Use Claude with your own Anthropic key (optional)"}</div>
                <ApiKeySettings compact />
              </div>
            )}
          </div>
        )}
        {msgs.map((m) => <Bubble key={m.id} m={m} />)}
        {busy?.kind === "chat" && (
          <div className="flex items-center gap-2 px-1 text-[12px] text-slate-500"><Loader2 size={12} className="animate-spin text-accent" />{busy.label}… <Elapsed /></div>
        )}
        <div ref={end} />
      </div>
      <div className="border-t border-white/[0.06] p-3">
        <ReviewStrip />
        {sugg.length > 0 && (
          <div className="mb-2 flex flex-wrap gap-1">
            {sugg.slice(0, 6).map((s) => (
              <button key={s} disabled={!!busy} onClick={() => sendMessage(s)}
                className="rounded-md px-2 py-1 text-[12px] text-slate-300 ring-1 ring-white/10 transition-colors hover:bg-white/[0.06] hover:text-slate-50 disabled:opacity-40">{s}</button>
            ))}
          </div>
        )}
        <PromptBox />
      </div>
    </div>
  );
}

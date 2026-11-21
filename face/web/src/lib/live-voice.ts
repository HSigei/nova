import { useCallback, useEffect, useRef, useState } from "react";
import type { VoiceActivity, VoiceTurn } from "@/components/ui/voice-session";

/**
 * Live voice in the browser: microphone -> 16 kHz int16 "live_audio" frames to the brain,
 * Gemini Live speech (24 kHz int16 "live_audio") back out of the speakers, and the transcript
 * as VoiceSession turns. The brain owns the Gemini connection (brain/live.py).
 */

type Send = (msg: Record<string, unknown>) => void;

function toB64(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

function fromB64(b64: string): Int16Array {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Int16Array(bytes.buffer, 0, bytes.length >> 1);
}

let nextId = 0;
const tid = () => `vt${Date.now().toString(36)}${nextId++}`;

export function useLiveVoice(send: Send) {
  const [open, setOpen] = useState(false);
  const [activity, setActivity] = useState<VoiceActivity>("connecting");
  const [turns, setTurns] = useState<VoiceTurn[]>([]);
  const [muted, setMutedState] = useState(false);
  const [held, setHeldState] = useState(false);
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const [note, setNote] = useState<string | null>(null);

  const micCtx = useRef<AudioContext | null>(null);
  const outCtx = useRef<AudioContext | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const proc = useRef<ScriptProcessorNode | null>(null);
  const playing = useRef<AudioBufferSourceNode[]>([]);
  const playAt = useRef(0);
  const micLevel = useRef(0);
  const outLevel = useRef(0);
  const flags = useRef({ muted: false, held: false, agentSpeaking: false });
  const activityRef = useRef<VoiceActivity>("connecting");

  const setAct = (a: VoiceActivity) => {
    activityRef.current = a;
    setActivity(a);
  };

  const flush = useCallback(() => {
    for (const s of playing.current) {
      try { s.stop(); } catch { /* already done */ }
    }
    playing.current = [];
    playAt.current = 0;
    outLevel.current = 0;
  }, []);

  const teardown = useCallback(() => {
    flush();
    proc.current?.disconnect();
    proc.current = null;
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    micCtx.current?.close().catch(() => {});
    micCtx.current = null;
    outCtx.current?.close().catch(() => {});
    outCtx.current = null;
  }, [flush]);

  const start = useCallback(async () => {
    setOpen(true);
    setTurns([]);
    setNote(null);
    setAct("connecting");
    setStartedAt(Date.now());
    send({ type: "live", op: "start" });
    // made inside the click, before any await: one created after the mic prompt can start
    // "suspended" (autoplay rule), and a suspended context never captures or plays anything
    const ctx = new AudioContext({ sampleRate: 16000 });
    micCtx.current = ctx;
    outCtx.current = new AudioContext({ sampleRate: 24000 });
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
      });
      stream.current = media;
      await Promise.all([ctx.resume(), outCtx.current?.resume()]);
      const src = ctx.createMediaStreamSource(media);
      const node = ctx.createScriptProcessor(1024, 1, 1);
      node.onaudioprocess = (e) => {
        const f = e.inputBuffer.getChannelData(0);
        let sum = 0;
        const pcm = new Int16Array(f.length);
        for (let i = 0; i < f.length; i++) {
          const v = Math.max(-1, Math.min(1, f[i]));
          sum += v * v;
          pcm[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
        }
        const rms = Math.sqrt(sum / f.length);
        micLevel.current = flags.current.muted ? 0 : Math.min(1, rms * 6);
        if (flags.current.muted || flags.current.held) return;
        if (activityRef.current === "listening" && micLevel.current > 0.12) setAct("user");
        send({ type: "live_audio", pcm_b64: toB64(pcm.buffer) });
      };
      src.connect(node);
      node.connect(ctx.destination); // ScriptProcessor only runs when connected; it outputs silence
      proc.current = node;
      const track = media.getAudioTracks()[0];
      window.setTimeout(() => {
        if (micCtx.current !== ctx) return; // ended meanwhile
        if (ctx.state !== "running") setNote(`The microphone is paused by the browser (${ctx.state}). Click the mic button again.`);
        else if (!track || track.readyState !== "live" || track.muted) setNote("The microphone isn't sending sound. Check Windows sound settings and that no other app holds it.");
      }, 2500);
    } catch (err) {
      setNote(`I can't use the microphone: ${(err as Error).message}`);
    }
  }, [send]);

  const end = useCallback(() => {
    send({ type: "live", op: "stop" });
    teardown();
    setOpen(false);
    setStartedAt(null);
  }, [send, teardown]);

  const setMuted = useCallback((m: boolean) => {
    flags.current.muted = m;
    setMutedState(m);
    send({ type: "live", op: "mute", value: m });
  }, [send]);

  const setHeld = useCallback((h: boolean) => {
    flags.current.held = h;
    setHeldState(h);
    if (h) {
      flush();
      send({ type: "live", op: "interrupt" });
    }
  }, [send, flush]);

  const play = useCallback((b64: string, rate: number) => {
    const ctx = outCtx.current;
    if (!ctx || flags.current.held) return;
    const pcm = fromB64(b64);
    if (!pcm.length) return;
    const buf = ctx.createBuffer(1, pcm.length, rate || 24000);
    const ch = buf.getChannelData(0);
    let peak = 0;
    for (let i = 0; i < pcm.length; i++) {
      ch[i] = pcm[i] / 0x8000;
      peak = Math.max(peak, Math.abs(ch[i]));
    }
    const node = ctx.createBufferSource();
    node.buffer = buf;
    node.connect(ctx.destination);
    const at = Math.max(ctx.currentTime + 0.02, playAt.current);
    node.start(at);
    playAt.current = at + buf.duration;
    playing.current.push(node);
    outLevel.current = Math.min(1, peak * 1.4);
    node.onended = () => {
      playing.current = playing.current.filter((n) => n !== node);
      if (!playing.current.length) {
        outLevel.current = 0;
        if (activityRef.current === "agent") setAct("listening");
      }
    };
    setAct("agent");
  }, []);

  /** Feed every server message here; returns true when it was a live-voice message. */
  const handle = useCallback((msg: any): boolean => {
    switch (msg?.type) {
      case "live_state": {
        const s = String(msg.state || "");
        if (s === "connecting") setAct("connecting");
        else if (s === "listening") setAct(playing.current.length ? "agent" : "listening");
        else if (s === "thinking" || s === "working") setAct("thinking");
        else if (s === "speaking") setAct("agent");
        else if (s === "off" || s === "unavailable") {
          if (msg.text) setNote(String(msg.text));
          if (s === "unavailable") setAct("connecting");
        }
        return true;
      }
      case "live_audio": play(msg.pcm_b64 || "", Number(msg.rate) || 24000); return true;
      case "live_flush": {
        const wasTalking = playing.current.length > 0;
        flush();
        if (wasTalking) {
          setTurns((t) => {
            const last = t[t.length - 1];
            return last?.speaker === "agent" ? [...t.slice(0, -1), { ...last, spoken: undefined, interrupted: true }] : t;
          });
        }
        return true;
      }
      case "live_user": {
        const text = String(msg.text || "").trim();
        if (text) {
          setTurns((t) => {
            const last = t[t.length - 1];
            if (last?.speaker === "user" && last.spoken !== undefined) {
              return [...t.slice(0, -1), { ...last, text: `${last.text} ${text}`.trim(), spoken: undefined }];
            }
            return [...t, { id: tid(), speaker: "user", text }];
          });
          if (activityRef.current === "user") setAct("thinking");
        }
        return true;
      }
      case "live_token": {
        const text = String(msg.text || "");
        if (!text) return true;
        setTurns((t) => {
          const last = t[t.length - 1];
          if (last?.speaker === "agent" && last.spoken !== undefined) {
            const joined = last.text + text;
            return [...t.slice(0, -1), { ...last, text: joined, spoken: joined.split(/\s+/).filter(Boolean).length }];
          }
          return [...t, { id: tid(), speaker: "agent", text, spoken: text.split(/\s+/).filter(Boolean).length }];
        });
        return true;
      }
      case "live_reply_end":
        setTurns((t) => {
          const last = t[t.length - 1];
          return last?.speaker === "agent" ? [...t.slice(0, -1), { ...last, spoken: undefined }] : t;
        });
        return true;
      case "live_note":
        if (msg.text) setNote(String(msg.text));
        return true;
    }
    return false;
  }, [play, flush]);

  useEffect(() => () => teardown(), [teardown]);

  const getLevel = useCallback(
    () => (activityRef.current === "agent" ? outLevel.current : micLevel.current),
    [],
  );

  return { open, activity, turns, muted, held, startedAt, note, start, end, setMuted, setHeld, handle, getLevel };
}

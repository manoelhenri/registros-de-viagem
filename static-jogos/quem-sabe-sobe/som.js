// Efeitos sonoros sintetizados na hora (sem arquivos de áudio, sem direitos autorais).
// Nada gravado nem de terceiros. O botão de som fica guardado em qss_mudo.

let ctx = null;
let mudo = false;

export function liberarSom() {
  try {
    if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === "suspended") void ctx.resume();
  } catch { /* sem áudio */ }
}

try { mudo = localStorage.getItem("qss_mudo") === "1"; } catch { /* sem armazenamento */ }

export const estaMudo = () => mudo;

export function alternarMudo() {
  mudo = !mudo;
  try { localStorage.setItem("qss_mudo", mudo ? "1" : "0"); } catch { /* ok */ }
  return mudo;
}

function nota(freq, inicio, dur, tipo = "square", vol = 0.08) {
  if (!ctx || mudo) return;
  const t = ctx.currentTime + inicio;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.type = tipo;
  o.frequency.setValueAtTime(freq, t);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(vol, t + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(ctx.destination);
  o.start(t);
  o.stop(t + dur + 0.02);
}

function deslize(de, para, dur, tipo = "sawtooth", vol = 0.06) {
  if (!ctx || mudo) return;
  const t = ctx.currentTime;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.type = tipo;
  o.frequency.setValueAtTime(de, t);
  o.frequency.exponentialRampToValueAtTime(para, t + dur);
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(ctx.destination);
  o.start(t);
  o.stop(t + dur);
}

function ruido(dur, vol = 0.15) {
  if (!ctx || mudo) return;
  const buf = ctx.createBuffer(1, ctx.sampleRate * dur, ctx.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length) ** 2;
  const s = ctx.createBufferSource();
  const g = ctx.createGain();
  const f = ctx.createBiquadFilter();
  f.type = "lowpass";
  f.frequency.value = 900;
  s.buffer = buf;
  g.gain.value = vol;
  s.connect(f).connect(g).connect(ctx.destination);
  s.start();
}

export const som = {
  vinheta() { [523, 659, 784, 1047, 784, 1047].forEach((f, i) => nota(f, i * 0.12, 0.22, "square", 0.07)); },
  entrou() { nota(784, 0, 0.1); nota(1175, 0.08, 0.16); },
  porta() { deslize(180, 520, 0.5, "triangle", 0.1); nota(1047, 0.45, 0.25, "sine", 0.08); },
  tic() { nota(1400, 0, 0.05, "square", 0.04); },
  tac() { nota(900, 0, 0.05, "square", 0.04); },
  certo() { [659, 831, 988, 1319].forEach((f, i) => nota(f, i * 0.08, 0.25, "square", 0.07)); },
  errado() { nota(220, 0, 0.35, "sawtooth", 0.07); nota(196, 0.18, 0.4, "sawtooth", 0.07); },
  splat() { ruido(0.35, 0.25); deslize(400, 80, 0.3, "sine", 0.1); },
  moedas() { for (let i = 0; i < 6; i++) nota(1568 + (i % 2) * 400, i * 0.06, 0.08, "square", 0.04); },
  sobe() { [523, 659, 784].forEach((f, i) => nota(f, i * 0.06, 0.12, "triangle", 0.08)); },
  fanfarra() {
    [523, 523, 523, 659, 784, 659, 784, 1047].forEach((f, i) => nota(f, [0, .12, .24, .36, .6, .84, .96, 1.2][i], i === 7 ? 0.8 : 0.18, "square", 0.08));
  },
  toque() { nota(660, 0, 0.05, "triangle", 0.06); },
};

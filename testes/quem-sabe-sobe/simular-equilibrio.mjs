// Simulação de equilíbrio (não é teste de unidade): node testes/quem-sabe-sobe/simular-equilibrio.mjs
// 1) Pirâmide: quem ganha conforme o perfil, com 2 a 6 jogadores.
// 2) Cronômetros: perguntas curtas e longas contra velocidades de leitura de adulto e de criança.
// Os perfis e velocidades são hipóteses declaradas aqui, não medidas com gente real.
import { criarAleatorio } from "../../static-jogos/quem-sabe-sobe/jogo/sala.js";
import { CATEGORIAS } from "../../static-jogos/quem-sabe-sobe/perguntas.js";
import { DEGRAUS, MAX_RELAMPAGO, TEMPO, TOTAL_PERGUNTAS, degrauInicial, pontosResposta, pontosDesafio, subidaPiramide, tempoLeitura, rodadaDa } from "../../static-jogos/quem-sabe-sobe/regras.js";

const PERFIS = {
  craque: { p: 0.85, pRel: 0.85, ms: [2500, 6000] },
  medio: { p: 0.62, pRel: 0.7, ms: [4000, 10000] },
  lento: { p: 0.62, pRel: 0.7, ms: [8000, 14000] },
  crianca: { p: 0.4, pRel: 0.55, ms: [7000, 14500] },
  chutador: { p: 0.28, pRel: 0.5, ms: [1500, 3500] },
};
const rng = criarAleatorio(2026);
const entre = (a, b) => a + rng() * (b - a);

function partida(perfis) {
  const js = perfis.map((nome) => ({ nome, ...PERFIS[nome], pontos: 0, degrau: 0 }));
  for (let n = 1; n <= TOTAL_PERGUNTAS; n++) {
    const dobro = rodadaDa(n) === 3;
    for (const j of js) j.pontos += pontosResposta(rng() < j.p, entre(...j.ms), dobro, TEMPO.resposta);
    if (n === 3 || n === 6) for (const j of js) { let a = 0; for (let k = 0; k < 4; k++) if (rng() < j.p) a++; j.pontos += pontosDesafio(a); }
  }
  const lider = js.slice().sort((a, b) => b.pontos - a.pontos)[0];
  const maior = lider.pontos;
  for (const j of js) j.degrau = degrauInicial(j.pontos, maior);
  let q = 0;
  while (q < MAX_RELAMPAGO && !js.some((j) => j.degrau >= DEGRAUS)) {
    q++;
    const certos = js.filter((j) => rng() < j.pRel).map((j) => ({ j, ms: entre(j.ms[0] * 0.4, j.ms[1] * 0.4) })).sort((a, b) => a.ms - b.ms);
    certos.forEach((c, i) => { c.j.degrau = Math.min(DEGRAUS, c.j.degrau + subidaPiramide(i, certos.length)); });
  }
  const venc = js.slice().sort((a, b) => b.degrau - a.degrau || b.pontos - a.pontos)[0];
  return { venc: venc.nome, virada: venc !== lider, q, semTopo: !js.some((j) => j.degrau >= DEGRAUS) };
}

const ELENCOS = [
  ["craque", "crianca"], ["medio", "lento"], ["craque", "medio", "crianca"],
  ["medio", "medio", "lento", "crianca"], ["craque", "medio", "lento", "crianca", "chutador"],
  ["craque", "medio", "medio", "lento", "crianca", "chutador"],
];
console.log("## Pirâmide (5.000 partidas por elenco)\n");
console.log("| Jogadores | Vitórias por perfil | Virada | Relâmpagos (média) | Sem ninguém no topo |");
console.log("|---|---|---|---|---|");
for (const el of ELENCOS) {
  const N = 5000, v = {}; let vir = 0, qs = 0, sem = 0;
  for (let i = 0; i < N; i++) { const r = partida(el); v[r.venc] = (v[r.venc] || 0) + 1; vir += r.virada; qs += r.q; sem += r.semTopo; }
  const pct = (x) => (100 * x / N).toFixed(0) + "%";
  console.log(`| ${el.join(", ")} | ${Object.keys(v).sort((a, b) => v[b] - v[a]).map((k) => k + " " + pct(v[k])).join(" · ")} | ${pct(vir)} | ${(qs / N).toFixed(1)} | ${pct(sem)} |`);
}

// ---------- Cronômetros ----------
// Leitura silenciosa: adulto ~200 palavras/min; criança de 8 a 10 anos ~110; mais 2,5 s para decidir e tocar.
const perguntas = [];
for (const c of Object.keys(CATEGORIAS)) for (const p of CATEGORIAS[c].perguntas) perguntas.push(p);
const palavras = (t) => String(t).trim().split(/\s+/).length;
const linhas = [];
for (const [ppm, nome] of [[200, "adulto"], [110, "criança"]]) {
  for (const total of [TEMPO.resposta, TEMPO.respostaLonga]) {
    let aperto = 0, maxFalta = 0;
    for (const [texto, ops] of perguntas) {
      const ler = (palavras(texto) + ops.reduce((s, o) => s + palavras(o), 0)) / ppm * 60000 + 2500;
      const disponivel = tempoLeitura(texto) + 1900 + total; // leitura + porta + resposta
      // "Aperto": sobra menos de 5 s depois de ler tudo e decidir.
      if (disponivel - ler < 5000) aperto++;
      maxFalta = Math.max(maxFalta, ler - disponivel);
    }
    linhas.push(`| ${nome} (${ppm} ppm) | ${total / 1000} s | ${(100 * aperto / perguntas.length).toFixed(1)}% | ${maxFalta > 0 ? (maxFalta / 1000).toFixed(1) + " s a menos" : "nunca falta"} |`);
  }
}
const tam = perguntas.map(([t, o]) => palavras(t) + o.reduce((s, x) => s + palavras(x), 0)).sort((a, b) => a - b);
console.log(`\n## Cronômetros (${perguntas.length} perguntas; palavras com alternativas: mediana ${tam[tam.length >> 1]}, maior ${tam[tam.length - 1]})\n`);
console.log("| Leitor | Resposta | Perguntas com aperto (< 5 s de folga) | Pior caso |");
console.log("|---|---|---|---|");
linhas.forEach((l) => console.log(l));

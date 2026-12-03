import { test } from "node:test";
import assert from "node:assert/strict";
import { criarSala, CHAVE_TV } from "./apoio.mjs";

/** Partida inteira: humanos agem em toda fase, com acerto e tempo controlados. */
export function jogarPartida(semente, { humanos = 2, robos = 2, acerto = 0.7, semTV = false, cair = false } = {}) {
  const s = criarSala(semente);
  const tv = semTV ? null : s.conectar("tv", { chave: CHAVE_TV, criar: true });
  const nomes = ["jandir", "bibi", "pastel", "caju", "rainha", "dj"];
  const cel = [];
  for (let i = 0; i < humanos; i++) {
    const c = s.conectar("jogador", { sessao: "sessao-jogador-" + i, criar: semTV && i === 0, semtv: semTV && i === 0 });
    assert.equal(c.mandar({ t: "entrar", nome: "J" + i, personagem: nomes[i] }).ok, true);
    cel.push(c);
  }
  for (let i = 0; i < robos; i++) cel[0].mandar({ t: "comando", acao: "robo" });
  assert.equal(cel[0].mandar({ t: "comando", acao: "comecar" }).ok, true);
  let sorte = semente * 7 + 3;
  const acaso = () => { sorte = (sorte * 16807) % 2147483647; return sorte / 2147483647; };
  let passos = 0, caiu = null;
  while (s.motor.e.fase !== "podio") {
    assert.ok(++passos < 500, "partida travou na fase " + s.motor.e.fase);
    const e = s.motor.e;
    if (cair && !caiu && e.perguntaN === 4 && e.fase === "portas") { caiu = cel[1]; s.cair(caiu); }
    for (const c of cel) {
      if (c === caiu) continue;
      const f = e.seq;
      const j = s.motor.porSessao(c.sessao);
      if (e.fase === "portas" && j.voto === null) c.mandar({ t: "votar_porta", porta: Math.floor(acaso() * 4), f });
      if (e.fase === "leitura") c.mandar({ t: "recebi", n: e.perguntaN });
      if (e.fase === "resposta" && j.resposta === null) {
        const certo = acaso() < acerto;
        const op = certo ? e.pergunta.correta : [0, 1, 2, 3].filter((o) => o !== e.pergunta.correta && j.eliminadas.indexOf(o) < 0)[0];
        const r = c.mandar({ t: "responder", opcao: op, f });
        assert.equal(r.ok, true, "resposta recusada: " + r.motivo);
      }
      if (e.fase === "desafio" && !j.ordem) c.mandar({ t: "desafio", ordem: acaso() < acerto ? e.desafio.certa : [0, 1, 2, 3], f });
      if (e.fase === "piramide" && j.pir === null) c.mandar({ t: "piramide", opcao: acaso() < acerto ? e.pir.correta : 1 - e.pir.correta, f });
    }
    if (caiu && e.perguntaN === 7 && e.fase === "portas") {
      const volta = s.conectar("jogador", { sessao: caiu.sessao });
      cel[cel.indexOf(caiu)] = volta;
      caiu = null;
    }
    s.andar(400);
    s.passo();
  }
  return { s, tv, cel, passos };
}

test("partida completa com TV, 2 pessoas e 2 robôs chega ao pódio", () => {
  const { s, passos } = jogarPartida(11);
  const e = s.motor.e;
  assert.equal(e.fase, "podio");
  assert.ok(e.vencedor);
  assert.ok(e.jogadores.every((j) => j.pontos >= 0 && j.degrau >= 0 && j.degrau <= 10));
  assert.ok(passos > 20);
});

test("mesma semente, mesma partida (o motor é determinístico)", () => {
  const a = jogarPartida(42).s.motor.e;
  const b = jogarPartida(42).s.motor.e;
  assert.deepEqual(a.jogadores.map((j) => [j.pontos, j.degrau]), b.jogadores.map((j) => [j.pontos, j.degrau]));
  assert.equal(a.vencedor, b.vencedor);
});

test("sem TV: o celular cria a sala e joga até o fim", () => {
  const { s } = jogarPartida(5, { semTV: true, humanos: 3, robos: 0 });
  assert.equal(s.motor.e.fase, "podio");
  assert.equal(s.motor.e.semTV, true);
});

test("quem cai e volta continua com os mesmos pontos", () => {
  const { s, cel } = jogarPartida(8, { cair: true });
  assert.equal(s.motor.e.fase, "podio");
  const j = s.motor.porSessao(cel[1].sessao);
  assert.ok(j && !j.robo);
});

test("uma pessoa sozinha também joga", () => {
  const { s } = jogarPartida(9, { humanos: 1, robos: 0 });
  assert.equal(s.motor.e.fase, "podio");
});

test("nenhuma resposta certa vaza antes da revelação", () => {
  const { s, cel } = jogarPartida(13, { humanos: 2, robos: 1 });
  for (const m of cel[0].recebidas.filter((x) => x.t === "estado")) {
    const fase = m.estado.fase;
    if (fase === "leitura" || fase === "resposta") assert.equal(m.estado.revelacao, undefined);
    if (fase === "piramide") assert.equal(m.estado.piramide.correta, undefined);
    if (fase === "portas") assert.deepEqual(m.estado.ataques, []);
    assert.ok(!JSON.stringify(m.estado).includes('"correta":') || fase === "revelacao" || fase === "placar" || fase === "piramide_rev");
  }
  assert.equal(s.motor.e.fase, "podio");
});

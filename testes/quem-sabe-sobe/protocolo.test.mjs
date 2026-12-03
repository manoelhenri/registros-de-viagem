import { test } from "node:test";
import assert from "node:assert/strict";
import { criarSala, CHAVE_TV } from "./apoio.mjs";
import { migrar, LIMITE_CONEXOES, validar } from "../../static-jogos/quem-sabe-sobe/jogo/sala.js";

function salaComTV(semente) {
  const s = criarSala(semente);
  const tv = s.conectar("tv", { chave: CHAVE_TV, criar: true });
  assert.equal(tv.recusa, undefined);
  return { ...s, tv };
}

test("v2: o id público é diferente do segredo e o segredo nunca sai da sala", () => {
  const s = salaComTV(1);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  assert.equal(ana.mandar({ t: "entrar", nome: "Ana", personagem: "pastel" }).ok, true);
  const pub = ana.estado.jogadores[0];
  assert.notEqual(pub.id, "segredo-da-ana-123");
  assert.equal(ana.voce.id, pub.id);
  const tudo = JSON.stringify(s.tv.recebidas) + JSON.stringify(ana.recebidas);
  assert.ok(!tudo.includes("segredo-da-ana-123"), "o segredo vazou numa mensagem");
});

test("v2: reconectar com o segredo volta para o mesmo jogador; com o id público, não", () => {
  const s = salaComTV(2);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  ana.mandar({ t: "entrar", nome: "Ana", personagem: "pastel" });
  const pid = ana.voce.id;
  s.cair(ana);
  const volta = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  s.tv.mandarSemAck({ t: "ping" });
  s.motor.transmitir();
  assert.equal(volta.voce.id, pid);
  const intruso = s.conectar("jogador", { sessao: pid });
  s.motor.transmitir();
  assert.equal(intruso.voce, null);
  assert.equal(intruso.mandar({ t: "comando", acao: "comecar" }).ok, false);
});

test("v1 não contorna a v2: id antigo igual ao id público de alguém é recusado", () => {
  const s = salaComTV(3);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  ana.mandar({ t: "entrar", nome: "Ana", personagem: "pastel" });
  const pid = ana.voce.id;
  const antigo = s.conectar("jogador", { sessao: pid, v: 1 });
  antigo.mandarSemAck({ t: "entrar", nome: "Falso", personagem: "pastel" });
  s.motor.transmitir();
  assert.equal(antigo.voce, null, "o cliente v1 não pode assumir a Ana");
  assert.equal(antigo.estado.jogadores.length, 1);
  antigo.mandarSemAck({ t: "sair" });
  assert.equal(s.motor.e.jogadores.length, 1);
});

test("v1 continua jogando (página antiga aberta durante a publicação)", () => {
  const s = salaComTV(4);
  const velho = s.conectar("jogador", { sessao: "idantigo12345", v: 1 });
  velho.mandarSemAck({ t: "entrar", nome: "Velho", personagem: "pastel" });
  assert.equal(velho.voce.id, "idantigo12345");
  velho.mandarSemAck({ t: "comando", acao: "comecar" });
  assert.equal(s.motor.e.fase, "intro");
  assert.equal(velho.recebidas.filter((m) => m.t === "ack").length, 0, "v1 não recebe ack");
});

test("ACK: ação repetida é confirmada de novo sem ser refeita; fase velha é recusada", () => {
  const s = salaComTV(5);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  ana.mandar({ t: "entrar", nome: "Ana", personagem: "pastel" });
  s.conectar("jogador", { sessao: "segredo-do-bia-123" }).mandar({ t: "entrar", nome: "Bia", personagem: "bibi" });
  ana.mandar({ t: "comando", acao: "comecar" });
  s.passo(); // intro -> portas
  assert.equal(s.motor.e.fase, "portas");
  s.passo(); // portas -> leitura
  s.andar(20000); s.passo(); // leitura -> resposta (todos receberam por folga)
  assert.equal(s.motor.e.fase, "resposta");
  const f = s.motor.e.seq;
  const bruto = JSON.stringify({ t: "responder", opcao: 2, a: 900, f });
  s.motor.mensagem(ana, bruto);
  const primeiro = s.motor.jogador(ana.voce.id).ms;
  s.andar(3000);
  s.motor.mensagem(ana, bruto);
  assert.equal(ana.recebidas.filter((m) => m.t === "ack" && m.a === 900 && m.ok).length, 2);
  assert.equal(s.motor.jogador(ana.voce.id).ms, primeiro, "o reenvio não mudou o tempo");
  assert.equal(ana.mandar({ t: "responder", opcao: 1, f: f - 1 }).motivo, "fase");
  assert.equal(ana.mandar({ t: "responder", opcao: 1, f }).motivo, "ja");
});

test("pular duas vezes com a mesma fase só pula uma", () => {
  const s = salaComTV(6);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  ana.mandar({ t: "entrar", nome: "Ana", personagem: "pastel" });
  ana.mandar({ t: "comando", acao: "comecar" });
  const f = s.motor.e.seq;
  assert.equal(ana.mandar({ t: "comando", acao: "pular", f }).ok, true);
  assert.equal(ana.mandar({ t: "comando", acao: "pular", f }).motivo, "fase");
  assert.equal(s.motor.e.fase, "portas");
});

test("só a TV e o anfitrião comandam", () => {
  const s = salaComTV(7);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  ana.mandar({ t: "entrar", nome: "Ana", personagem: "pastel" });
  const bia = s.conectar("jogador", { sessao: "segredo-do-bia-123" });
  bia.mandar({ t: "entrar", nome: "Bia", personagem: "bibi" });
  assert.equal(bia.mandar({ t: "comando", acao: "robo" }).motivo, "anfitriao");
  assert.equal(bia.mandar({ t: "opcao", chave: "tempoLongo", valor: true }).motivo, "anfitriao");
  assert.equal(s.tv.mandar({ t: "comando", acao: "robo" }).ok, true);
  assert.equal(s.motor.e.jogadores.length, 3);
});

test("limite de 20 mensagens por segundo por conexão", () => {
  const s = salaComTV(8);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  for (let i = 0; i < 40; i++) ana.mandarSemAck({ t: "ping", c: i });
  assert.equal(ana.recebidas.filter((m) => m.t === "pong").length, 20);
  s.andar(1100);
  ana.mandarSemAck({ t: "ping" });
  assert.equal(ana.recebidas.filter((m) => m.t === "pong").length, 21);
});

test("mensagem grande demais ou malformada é ignorada", () => {
  const s = salaComTV(9);
  const ana = s.conectar("jogador", { sessao: "segredo-da-ana-123" });
  s.motor.mensagem(ana, JSON.stringify({ t: "entrar", nome: "x".repeat(3000), personagem: "pastel" }));
  s.motor.mensagem(ana, "{não é json");
  assert.equal(s.motor.e.jogadores.length, 0);
  assert.equal(validar({ t: "responder", opcao: 7 }), null);
  assert.equal(validar({ t: "entrar", nome: "<script>", personagem: "pastel" }).nome, "script");
});

test("limite de conexões por sala", () => {
  const s = salaComTV(10);
  const recusas = [];
  for (let i = 0; i < LIMITE_CONEXOES + 3; i++) recusas.push(s.conectar("jogador", { sessao: "sessao-numero-" + i }).recusa);
  assert.ok(recusas.includes("cheia"));
  assert.ok(s.io.clientes().length <= LIMITE_CONEXOES + 1);
});

test("sala de outra TV: chave errada é recusada; criar com código ocupado avisa", () => {
  const s = salaComTV(11);
  assert.equal(s.conectar("tv", { chave: "zzzzzzzzzzzzzzzzzzzz" }).recusa, "chave");
  assert.equal(s.conectar("tv", { chave: "zzzzzzzzzzzzzzzzzzzz", criar: true }).recusa, "ocupada");
  const outra = criarSala(1);
  assert.equal(outra.conectar("jogador", { sessao: "segredo-da-ana-123" }).recusa, "inexistente");
});

test("migração: sala salva pela versão antiga do servidor continua de pé", () => {
  const antigo = {
    codigo: "ABCD", fase: "resposta", prazo: 5, opcoes: undefined,
    jogadores: [
      { id: "idantigo12345", nome: "Ana", robo: false, cartas: [] },
      { id: "robo-abc", nome: "Robozinho", robo: true, cartas: [] },
    ],
  };
  const e = migrar(antigo);
  assert.equal(e.jogadores[0].sessao, "idantigo12345");
  assert.equal(e.jogadores[1].sessao, null);
  assert.equal(e.seq, 0);
  assert.ok(e.opcoes);
});

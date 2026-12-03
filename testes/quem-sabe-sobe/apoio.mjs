// Apoio dos testes: relógio falso, sorteio com semente e clientes de mentira para o MotorSala.
import { MotorSala, criarAleatorio, PROTOCOLO } from "../../static-jogos/quem-sabe-sobe/jogo/sala.js";

export function criarSala(semente = 1) {
  const conexoes = [];
  const io = {
    t: 1_000_000,
    alarmeEm: null,
    salvos: 0,
    agora: () => io.t,
    rng: criarAleatorio(semente),
    clientes: () => conexoes.filter((c) => !c.fechado),
    salvar: () => { io.salvos++; },
    agendar: (ms) => { io.alarmeEm = ms; },
  };
  const motor = new MotorSala(io, null);
  let nA = 0;
  function conectar(papel, opcoes = {}) {
    const c = {
      papel, sessao: opcoes.sessao || "", pid: null, v: opcoes.v || PROTOCOLO, recebidas: [], fechado: false,
      enviar(m) { c.recebidas.push(JSON.parse(JSON.stringify(m))); },
      fechar() { c.fechado = true; },
      mandar(m) { const a = ++nA; motor.mensagem(c, JSON.stringify({ ...m, a })); return c.ack(a); },
      mandarSemAck(m) { motor.mensagem(c, JSON.stringify(m)); },
      ack(a) { return c.recebidas.filter((x) => x.t === "ack" && x.a === a).pop(); },
      get estado() { const e = c.recebidas.filter((x) => x.t === "estado").pop(); return e && e.estado; },
      get voce() { const e = c.recebidas.filter((x) => x.t === "estado").pop(); return e && e.voce; },
    };
    conexoes.push(c);
    const recusa = motor.conectar(c, { codigo: "ABCD", chave: opcoes.chave || "", criar: !!opcoes.criar, semtv: !!opcoes.semtv });
    if (recusa) { c.fechado = true; c.recusa = recusa; }
    return c;
  }
  function cair(c) { c.fechado = true; motor.desconectou(); }
  /** Avança o relógio até o próximo alarme e dispara. */
  function passo() {
    if (io.alarmeEm === null) return false;
    io.t = Math.max(io.t, io.alarmeEm);
    motor.alarme();
    return true;
  }
  function andar(ms) { io.t += ms; }
  return { motor, io, conectar, cair, passo, andar };
}

export const CHAVE_TV = "abcdefghij0123456789";

// Modo demonstração: a sala roda dentro do próprio navegador, com o mesmo MotorSala do servidor.
// Serve para testar telas e regras sem servidor (?demo no celular, ?demo=tv na TV).
// Imita um WebSocket: comum.js usa esta classe no lugar do WebSocket de verdade.
import { MotorSala, PROTOCOLO } from "./sala.js";

let motor = null;
const conexoes = [];
let alarme = 0;

function obterMotor() {
  if (motor) return motor;
  motor = new MotorSala({
    agora: () => Date.now(),
    rng: () => Math.random(),
    clientes: () => conexoes.filter((c) => !c.fechado),
    salvar: () => {},
    agendar: (ms) => {
      clearTimeout(alarme);
      if (ms !== null) alarme = setTimeout(() => obterMotor().alarme(), Math.max(0, ms - Date.now()));
    },
  }, null);
  return motor;
}

export class WebSocketLocal {
  constructor(url) {
    const u = new URL(url, "http://local");
    const q = u.searchParams;
    this.readyState = 0;
    const papel = q.get("papel") === "tv" ? "tv" : "jogador";
    const v = q.get("v") === String(PROTOCOLO) ? PROTOCOLO : 1;
    const ws = this;
    this.cli = {
      papel: papel, sessao: papel === "tv" ? "" : v === PROTOCOLO ? q.get("sessao") || "" : q.get("id") || "", pid: null, v: v, fechado: false,
      enviar(m) { const txt = JSON.stringify(m); setTimeout(() => { if (ws.onmessage) ws.onmessage({ data: txt }); }, 0); },
      fechar() { ws.close(); },
    };
    conexoes.push(this.cli);
    setTimeout(() => {
      ws.readyState = 1;
      if (ws.onopen) ws.onopen();
      const recusa = obterMotor().conectar(ws.cli, {
        codigo: u.pathname.split("/").pop(), chave: q.get("chave") || "", criar: true, semtv: q.get("semtv") === "1" || papel === "jogador",
      });
      if (recusa) { ws.cli.enviar({ t: "erro", codigo: recusa }); ws.close(); }
    }, 30);
  }
  send(txt) {
    if (this.readyState !== 1) return;
    const m = motor;
    setTimeout(() => m.mensagem(this.cli, txt), 0);
  }
  close() {
    if (this.readyState === 3) return;
    this.readyState = 3;
    this.cli.fechado = true;
    if (motor) motor.desconectou();
    const ws = this;
    setTimeout(() => { if (ws.onclose) ws.onclose(); }, 0);
  }
}

/** Na demonstração da TV, a sala se enche de robôs e começa sozinha. */
export function encherDeRobos(n, comecar) {
  const m = obterMotor();
  if (!m.e) return setTimeout(() => encherDeRobos(n, comecar), 200);
  for (let i = 0; i < n; i++) m.comando("robo");
  if (comecar) m.comando("comecar");
  m.mudou();
}

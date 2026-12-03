// Sala do Quem Sabe, Sobe! (jogos.manoelhenrique.com/quem-sabe-sobe/).
// Um Durable Object por sala, separado do Valendo!. As regras ficam todas em
// static-jogos/quem-sabe-sobe/jogo/sala.js (MotorSala), o mesmo código do modo demonstração e
// dos testes; este arquivo só liga o motor ao Cloudflare: WebSockets com hibernação, storage e alarme.
//
// Conexão: /palco/ABCD?papel=tv&chave=...[&criar=1]
//          /palco/ABCD?papel=jogador&v=2&sessao=<segredo>[&criar=1&semtv=1]   (protocolo 2)
//          /palco/ABCD?papel=jogador&id=<id>[&criar=1&semtv=1]               (protocolo 1, páginas antigas)
import { DurableObject } from "cloudflare:workers";
import { MotorSala, PROTOCOLO, migrar } from "../../static-jogos/quem-sabe-sobe/jogo/sala.js";

const CODIGO = /^[A-Z]{4}$/;
const RECUSAS = ["inexistente", "ocupada", "chave", "dados", "cheia"];
// Protocolo 1 aceito só durante a transição (páginas abertas na hora da publicação).
// Desligar depois de uma semana no ar: trocar para false.
const ACEITA_V1 = true;

export class Palco extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.cache = new WeakMap(); // ws -> cliente (some na hibernação e é refeito pelo anexo)
    this.motor = new MotorSala({
      agora: () => Date.now(),
      rng: () => Math.random(),
      clientes: () => this.ctx.getWebSockets().map((ws) => this.cliente(ws)),
      salvar: (e) => { this.ctx.storage.put("e", e); },
      agendar: (ms) => { if (ms !== null) this.ctx.storage.setAlarm(ms); },
    }, null);
    ctx.blockConcurrencyWhile(async () => {
      const e = await ctx.storage.get("e");
      this.motor.e = e ? migrar(e) : null;
    });
  }

  cliente(ws) {
    let c = this.cache.get(ws);
    if (c) return c;
    const a = ws.deserializeAttachment() || {};
    c = {
      papel: a.papel || "fora", sessao: a.sessao || "", pid: a.pid || null, v: a.v || 1,
      enviar: (msg) => { try { ws.send(JSON.stringify(msg)); } catch (err) { /* conexão caiu */ } },
      fechar: (codigo, motivo) => { try { ws.close(codigo, motivo); } catch (err) { /* ok */ } },
    };
    this.cache.set(ws, c);
    return c;
  }

  // O motor muda papel/pid dos clientes; guarda no anexo para sobreviver à hibernação.
  guardarAnexos() {
    for (const ws of this.ctx.getWebSockets()) {
      const c = this.cliente(ws);
      const a = ws.deserializeAttachment() || {};
      if (a.papel !== c.papel || a.pid !== c.pid) ws.serializeAttachment({ papel: c.papel, sessao: c.sessao, pid: c.pid, v: c.v });
    }
  }

  async fetch(req) {
    const url = new URL(req.url);
    const codigo = url.pathname.slice(1);
    if (!CODIGO.test(codigo)) return new Response("Código inválido", { status: 400 });
    const q = url.searchParams;
    const papel = q.get("papel") === "tv" ? "tv" : "jogador";
    const v = q.get("v") === String(PROTOCOLO) ? PROTOCOLO : 1;
    const sessao = papel === "tv" ? "" : v === PROTOCOLO ? q.get("sessao") || "" : q.get("id") || "";
    const [cliente, servidor] = Object.values(new WebSocketPair());
    this.ctx.acceptWebSocket(servidor);
    servidor.serializeAttachment({ papel, sessao, pid: null, v });
    const c = this.cliente(servidor);
    const motivo = v === 1 && papel === "jogador" && !ACEITA_V1
      ? "dados"
      : this.motor.conectar(c, { codigo, chave: q.get("chave") || "", criar: q.get("criar") === "1", semtv: q.get("semtv") === "1" });
    if (motivo) {
      c.enviar({ t: "erro", codigo: motivo });
      c.papel = "fora";
      c.fechar(4000 + RECUSAS.indexOf(motivo), motivo);
    }
    this.guardarAnexos();
    return new Response(null, { status: 101, webSocket: cliente });
  }

  async webSocketMessage(ws, bruto) {
    this.motor.mensagem(this.cliente(ws), bruto);
    this.guardarAnexos();
  }

  async webSocketClose(ws) {
    const c = this.cliente(ws);
    c.papel = "fora";
    ws.serializeAttachment({ papel: "fora", sessao: "", pid: null, v: c.v });
    try { ws.close(); } catch (err) { /* já fechou */ }
    this.motor.desconectou();
  }

  async webSocketError(ws) {
    return this.webSocketClose(ws);
  }

  async alarm() {
    if (this.motor.alarme() === "apagar") {
      await this.ctx.storage.deleteAll();
      this.motor.e = null;
    }
    this.guardarAnexos();
  }
}

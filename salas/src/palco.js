// Sala do Quem Sabe, Sobe! (jogos.manoelhenrique.com/quem-sabe-sobe/).
// Um Durable Object por sala, separado do Valendo!. Dois jeitos de criar:
// - com TV: a TV sorteia um código de 4 letras e uma chave só dela e conecta com criar=1;
// - sem TV: um celular conecta com criar=1&semtv=1 e cada celular mostra tudo.
// O primeiro jogador que entra é o anfitrião (comanda pelo celular); se ele cair, passa para
// o próximo conectado. A sala é a única fonte de verdade: sorteia portas e perguntas, marca o
// tempo com alarmes, calcula os pontos e só manda a resposta certa na revelação.
import { DurableObject } from "cloudflare:workers";
import { CATEGORIAS, FAMILIAS, DESAFIOS, RELAMPAGO } from "../../static-jogos/quem-sabe-sobe/perguntas.js";
import {
  CARTAS, PERSONAGENS, DEGRAUS, FALAS, MAX_CARTAS, MAX_JOGADORES, MAX_RELAMPAGO, MAX_SABOTAGENS_POR_ALVO, TEMPO,
  TOTAL_PERGUNTAS, OPCOES_PADRAO, degrauInicial, embaralhar, pontosDesafio, pontosResposta, rodadaDa, sortear,
  subidaPiramide, tempoLeitura,
} from "../../static-jogos/quem-sabe-sobe/regras.js";

const NOMES_ROBO = ["Robozinho", "Tia Byte", "Zé Chip", "Dona Rede", "Biscoito", "Turbo"];
const CODIGO = /^[A-Z]{4}$/;
const CHAVE = /^[a-z0-9]{16,40}$/;
const ID = /^[a-z0-9-]{6,40}$/;
const ACOES = ["comecar", "robo", "remover", "reiniciar", "pular", "encerrar"];
const OPCOES = Object.keys(OPCOES_PADRAO);
const inteiro = (v, min, max) => Number.isInteger(v) && v >= min && v <= max;
const limpaNome = (n) => String(n || "").replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, 14);
const ALEATORIO = (min, max) => Math.round(min + Math.random() * (max - min));

/** Confere a mensagem que chegou do celular ou da TV. Devolve null se não servir. */
function validar(m) {
  if (!m || typeof m.t !== "string") return null;
  switch (m.t) {
    case "ping": return m;
    case "entrar": { const nome = limpaNome(m.nome); return nome && PERSONAGENS.includes(m.personagem) ? { t: m.t, nome, personagem: m.personagem } : null; }
    case "trocar": return PERSONAGENS.includes(m.personagem) ? m : null;
    case "votar_porta": return inteiro(m.porta, 0, 3) ? m : null;
    case "usar_carta": return CARTAS.includes(m.carta) && (m.alvo === undefined || typeof m.alvo === "string") ? m : null;
    case "recebi": return Number.isInteger(m.n) ? m : null;
    case "responder": return inteiro(m.opcao, 0, 3) ? m : null;
    case "desafio": return Array.isArray(m.ordem) && m.ordem.length === 4 && m.ordem.every((v) => inteiro(v, 0, 3)) ? m : null;
    case "piramide": return inteiro(m.opcao, 0, 1) ? m : null;
    case "comando": return ACOES.includes(m.acao) && (m.alvo === undefined || typeof m.alvo === "string") ? m : null;
    case "opcao": return OPCOES.includes(m.chave) && typeof m.valor === "boolean" ? m : null;
    case "sair": return m;
    default: return null;
  }
}

export class Palco extends DurableObject {
  e = null;

  constructor(ctx, env) {
    super(ctx, env);
    ctx.blockConcurrencyWhile(async () => {
      this.e = (await ctx.storage.get("e")) ?? null;
      // Salas criadas antes das opções existirem
      if (this.e && !this.e.opcoes) this.e.opcoes = { ...OPCOES_PADRAO };
    });
  }

  // ---------- Conexão: /palco/ABCD?papel=tv&chave=...&criar=1  ou  ?papel=jogador&id=...[&criar=1&semtv=1] ----------
  async fetch(req) {
    const url = new URL(req.url);
    const codigo = url.pathname.slice(1);
    if (!CODIGO.test(codigo)) return new Response("Código inválido", { status: 400 });
    const q = url.searchParams;
    const papel = q.get("papel") === "tv" ? "tv" : "jogador";
    const chave = q.get("chave") || "";
    const id = papel === "tv" ? "tv" : q.get("id") || "";
    const criar = q.get("criar") === "1";
    const [cliente, servidor] = Object.values(new WebSocketPair());
    this.ctx.acceptWebSocket(servidor, [papel, id]);
    const recusar = (motivo) => {
      this.mandar(servidor, { t: "erro", codigo: motivo });
      servidor.serializeAttachment({ papel: "fora", id: "" });
      servidor.close(4000 + ["inexistente", "ocupada", "chave", "dados"].indexOf(motivo), motivo);
      return new Response(null, { status: 101, webSocket: cliente });
    };

    if (papel === "tv") {
      if (!CHAVE.test(chave)) return recusar("dados");
      if (!this.e) {
        if (!criar) return recusar("inexistente");
        this.e = novoEstado(codigo, { chave });
        await this.salvar();
        await this.ctx.storage.setAlarm(Date.now() + TEMPO.limpeza);
      } else if (this.e.chave !== chave) {
        return recusar(criar ? "ocupada" : "chave");
      }
    } else {
      if (!ID.test(id)) return recusar("dados");
      if (!this.e) {
        if (!criar || q.get("semtv") !== "1") return recusar("inexistente");
        this.e = novoEstado(codigo, { criador: id, semTV: true });
        await this.salvar();
        await this.ctx.storage.setAlarm(Date.now() + TEMPO.limpeza);
      } else if (criar && q.get("semtv") === "1" && this.e.criador !== id) {
        return recusar("ocupada");
      }
    }
    servidor.serializeAttachment({ papel, id });
    this.e.atividade = Date.now();
    this.transmitir();
    return new Response(null, { status: 101, webSocket: cliente });
  }

  // ---------- Mensagens ----------
  async webSocketMessage(ws, bruto) {
    if (!this.e || typeof bruto !== "string" || bruto.length > 2000) return;
    let dados;
    try { dados = JSON.parse(bruto); } catch { return; }
    const msg = validar(dados);
    if (!msg) return this.mandar(ws, { t: "erro", msg: "Mensagem inválida" });
    const { papel, id } = ws.deserializeAttachment() || {};
    if (papel !== "tv" && papel !== "jogador") return;
    if (msg.t === "ping") return this.mandar(ws, { t: "pong", agora: Date.now() });
    this.e.atividade = Date.now();

    // A TV e o anfitrião comandam a partida.
    const manda = papel === "tv" || (papel === "jogador" && id === this.anfitriao());
    if (msg.t === "comando") { if (manda) await this.comando(msg.acao, msg.alvo); return; }
    if (msg.t === "opcao") { if (manda) await this.opcao(msg.chave, msg.valor); return; }
    if (papel === "tv") return;
    await this.doJogador(ws, id, msg);
  }

  async webSocketClose(ws) {
    ws.serializeAttachment({ papel: "fora", id: "" });
    try { ws.close(); } catch { /* já fechou */ }
    if (!this.e) return;
    await this.verificarFim(); // quem caiu não segura mais a rodada
    this.transmitir();
  }

  async webSocketError(ws) {
    return this.webSocketClose(ws);
  }

  // ---------- Alarme: prazos de fase e limpeza ----------
  async alarm() {
    if (!this.e) return;
    const agora = Date.now();
    if (this.e.prazo === null) {
      if (agora - this.e.atividade >= TEMPO.limpeza && !this.conectadosTodos()) {
        await this.ctx.storage.deleteAll();
        this.e = null;
        return;
      }
      await this.ctx.storage.setAlarm(agora + TEMPO.limpeza);
      return;
    }
    if (agora + 50 < this.e.prazo) {
      await this.ctx.storage.setAlarm(this.e.prazo);
      return;
    }
    await this.avancar();
  }

  // ---------- Ações do jogador ----------
  async doJogador(ws, id, msg) {
    const e = this.e;
    const j = this.jogador(id);

    if (msg.t === "entrar") {
      if (j) { j.nome = msg.nome; await this.mudou(); return; }
      if (e.fase !== "lobby") return this.mandar(ws, { t: "erro", msg: "A partida já começou. Espere a próxima!" });
      if (e.jogadores.length >= MAX_JOGADORES) return this.mandar(ws, { t: "erro", msg: "A sala está cheia (6 jogadores)." });
      const ocupado = e.jogadores.some((x) => x.personagem === msg.personagem);
      const personagem = ocupado ? PERSONAGENS.find((p) => !e.jogadores.some((x) => x.personagem === p)) : msg.personagem;
      e.jogadores.push(novoJogador(id, msg.nome, personagem, false));
      await this.mudou();
      return;
    }
    if (!j) return;

    switch (msg.t) {
      case "sair":
        if (e.fase === "lobby") {
          e.jogadores = e.jogadores.filter((x) => x.id !== id);
        } else {
          // No meio da partida, um robô assume até o fim (os pontos continuam no placar).
          j.robo = true;
          j.saiu = true;
        }
        ws.serializeAttachment({ papel: "fora", id: "" });
        try { ws.close(1000, "saiu"); } catch { /* ok */ }
        await this.verificarFim();
        await this.mudou();
        return;

      case "trocar":
        if (e.fase === "lobby" && !e.jogadores.some((x) => x.personagem === msg.personagem)) {
          j.personagem = msg.personagem;
          await this.mudou();
        }
        return;

      case "votar_porta":
        if (e.fase !== "portas" || !e.portas) return;
        j.voto = msg.porta;
        await this.verificarFim();
        await this.mudou();
        return;

      case "usar_carta": {
        if (e.fase !== "portas" || j.usouCarta || !e.opcoes.sabotagens) return;
        const idx = j.cartas.indexOf(msg.carta);
        if (idx < 0) return;
        if (msg.carta === "meio") {
          j.meio = true;
          j.jogada = { carta: "meio", alvo: null };
        } else {
          const alvo = msg.alvo ? this.jogador(msg.alvo) : null;
          if (!alvo || alvo.id === j.id) return;
          if (e.ataques.filter((a) => a.para === alvo.id).length >= MAX_SABOTAGENS_POR_ALVO) {
            return this.mandar(ws, { t: "erro", msg: `${alvo.nome} já está sabotado demais!` });
          }
          e.ataques.push({ de: j.id, para: alvo.id, carta: msg.carta });
          j.jogada = { carta: msg.carta, alvo: alvo.id };
        }
        j.cartas.splice(idx, 1);
        j.usouCarta = true;
        await this.mudou();
        return;
      }

      case "recebi":
        j.recebeu = Math.max(j.recebeu, msg.n);
        if (e.fase === "leitura" && e.prazo !== null && Date.now() >= e.prazo && this.todosReceberam()) await this.avancar();
        return;

      case "responder":
        if (e.fase !== "resposta" || !e.pergunta || j.resposta !== null || j.robo) return;
        if (j.eliminadas.includes(msg.opcao)) return;
        j.resposta = msg.opcao;
        j.ms = Math.max(0, Date.now() - e.aberturaEm);
        await this.verificarFim();
        await this.mudou();
        return;

      case "desafio":
        if (e.fase !== "desafio" || j.ordem || j.robo) return;
        if (new Set(msg.ordem).size !== 4) return;
        j.ordem = msg.ordem;
        j.ordemMs = Date.now() - e.aberturaEm;
        await this.verificarFim();
        await this.mudou();
        return;

      case "piramide":
        if (e.fase !== "piramide" || !e.pir || j.pir !== null || j.robo) return;
        j.pir = msg.opcao;
        j.pirMs = Date.now() - e.aberturaEm;
        await this.verificarFim();
        await this.mudou();
        return;
    }
  }

  // ---------- Comandos (TV ou anfitrião) ----------
  async comando(acao, alvo) {
    const e = this.e;
    if (acao === "robo" && e.fase === "lobby" && e.jogadores.length < MAX_JOGADORES) {
      const livre = PERSONAGENS.find((p) => !e.jogadores.some((x) => x.personagem === p));
      const nome = NOMES_ROBO.find((n) => !e.jogadores.some((x) => x.nome === n)) ?? "Robô";
      e.jogadores.push(novoJogador("robo-" + crypto.randomUUID().slice(0, 8), nome, livre, true));
      await this.mudou();
    } else if (acao === "remover" && e.fase === "lobby" && alvo) {
      e.jogadores = e.jogadores.filter((x) => x.id !== alvo);
      for (const ws of this.ctx.getWebSockets(alvo)) {
        this.mandar(ws, { t: "erro", codigo: "removido" });
        ws.serializeAttachment({ papel: "fora", id: "" });
        try { ws.close(4004, "removido"); } catch { /* ok */ }
      }
      await this.mudou();
    } else if (acao === "comecar" && e.fase === "lobby" && e.jogadores.length > 0) {
      await this.irPara("intro");
    } else if ((acao === "reiniciar" && e.fase === "podio") || (acao === "encerrar" && e.fase !== "lobby")) {
      // Volta ao lobby com os mesmos jogadores (quem saiu no meio vai embora) e placar zerado.
      e.jogadores = e.jogadores.filter((j) => !j.saiu).map((j) => novoJogador(j.id, j.nome, j.personagem, j.robo));
      Object.assign(e, { rodada: 1, perguntaN: 0, categoriaAnterior: null, vencedor: null, pergunta: null, revelacao: null, pir: null, desafio: null, desafioRev: null, ataques: [] });
      await this.irPara("lobby");
    } else if (acao === "pular" && e.prazo !== null) {
      e.prazo = Date.now();
      await this.avancar();
    }
  }

  async opcao(chave, valor) {
    const e = this.e;
    if (chave !== "voz" && e.fase !== "lobby") return;
    e.opcoes[chave] = valor;
    await this.mudou();
  }

  // ---------- Máquina de estados ----------
  async avancar() {
    const e = this.e;
    switch (e.fase) {
      case "intro":
        e.perguntaN = 1;
        return this.irPara("portas");
      case "portas":
        return this.irPara("leitura");
      case "leitura":
        if (!this.todosReceberam() && Date.now() < e.inicioFase + e.duracao + TEMPO.folgaRecebi) {
          e.prazo = Date.now() + 250;
          await this.salvar();
          await this.ctx.storage.setAlarm(e.prazo);
          return;
        }
        return this.irPara("resposta");
      case "resposta":
        return this.irPara("revelacao");
      case "revelacao":
        // Placar com as moedas só no fim de cada rodada; nas outras, os pontos sobem nas placas.
        if (e.perguntaN % 3 === 0) return this.irPara("placar");
        e.perguntaN++;
        return this.irPara("portas");
      case "placar":
        if (e.perguntaN === 3 || e.perguntaN === 6) return this.irPara("desafio");
        if (e.perguntaN >= TOTAL_PERGUNTAS) return this.irPara("piramide_intro");
        e.perguntaN++;
        return this.irPara("portas");
      case "desafio":
        return this.irPara("desafio_rev");
      case "desafio_rev":
        e.perguntaN++;
        return this.irPara("portas");
      case "piramide_intro":
        return this.irPara("piramide");
      case "piramide":
        return this.irPara("piramide_rev");
      case "piramide_rev": {
        const topo = e.jogadores.some((j) => j.degrau >= DEGRAUS);
        if (topo || (e.pir?.n ?? 0) >= MAX_RELAMPAGO) return this.irPara("podio");
        return this.irPara("piramide");
      }
    }
  }

  async irPara(fase) {
    const e = this.e;
    const agora = Date.now();
    e.fase = fase;
    e.inicioFase = agora;
    let dur = null;

    switch (fase) {
      case "lobby":
        e.fala = "";
        break;

      case "intro":
        dur = TEMPO.intro;
        e.fala = sortear(FALAS.intro);
        break;

      case "portas": {
        dur = TEMPO.portas;
        e.rodada = rodadaDa(e.perguntaN);
        const inicioRodada = (e.perguntaN - 1) % 3 === 0;
        e.fala = e.perguntaN === 7 ? FALAS.dobro[0] : sortear(FALAS.portas);
        e.ataques = [];
        e.revelacao = null;
        e.pergunta = null;
        for (const j of e.jogadores) {
          Object.assign(j, { voto: null, resposta: null, ms: null, meio: false, eliminadas: [], usouCarta: false, jogada: null, ordem: null, bonus: false });
          if (inicioRodada && e.opcoes.sabotagens && j.cartas.length < MAX_CARTAS) j.cartas.push(sortear(CARTAS));
        }
        // Ajuda para quem está atrás: o último colocado ganha uma carta extra por rodada.
        if (inicioRodada && e.rodada > 1 && e.opcoes.sabotagens && e.jogadores.length > 1) {
          const menor = Math.min(...e.jogadores.map((j) => j.pontos));
          const maior = Math.max(...e.jogadores.map((j) => j.pontos));
          if (menor < maior) {
            for (const j of e.jogadores.filter((x) => x.pontos === menor && x.cartas.length < MAX_CARTAS)) {
              j.cartas.push(sortear(CARTAS));
              j.bonus = true;
            }
          }
        }
        e.portas = this.montarPortas();
        e.portaEscolhida = null;
        this.robosPortas();
        break;
      }

      case "leitura": {
        const portas = e.portas;
        const contagem = portas.map((p, i) => ({ i, v: e.jogadores.filter((j) => j.voto === i).length }));
        const max = Math.max(...contagem.map((c) => c.v));
        const escolhida = sortear(contagem.filter((c) => c.v === max).map((c) => c.i));
        e.portaEscolhida = escolhida;
        let cat = portas[escolhida].categoria;
        if (portas[escolhida].surpresa) {
          const fora = portas.filter((p) => !p.surpresa).map((p) => p.categoria);
          const opcoes = Object.keys(CATEGORIAS).filter((c) => !fora.includes(c) && c !== e.categoriaAnterior);
          cat = sortear(opcoes);
        }
        e.categoriaAnterior = cat;
        const idx = sortear(this.disponiveis(cat));
        (e.usadas[cat] ??= []).push(idx);
        const [texto, opcoesBrutas] = CATEGORIAS[cat].perguntas[idx];
        const ordem = embaralhar([0, 1, 2, 3]);
        const correta = ordem.indexOf(0);
        e.pergunta = {
          n: e.perguntaN, texto, opcoes: ordem.map((o) => opcoesBrutas[o]), correta,
          categoria: CATEGORIAS[cat].nome, icone: CATEGORIAS[cat].icone, dobro: e.rodada === 3,
        };
        for (const j of e.jogadores) {
          if (j.meio) j.eliminadas = embaralhar([0, 1, 2, 3].filter((o) => o !== correta)).slice(0, 2);
          if (j.robo) j.recebeu = e.perguntaN;
        }
        // A porta abre por 1,9 s antes da pergunta aparecer na TV.
        dur = tempoLeitura(texto) + 1900;
        e.fala = e.pergunta.dobro ? "Valendo o DOBRO!" : sortear(FALAS.leitura);
        break;
      }

      case "resposta":
        dur = this.tempoResposta();
        e.aberturaEm = agora;
        this.robosResposta();
        break;

      case "revelacao": {
        dur = TEMPO.revelacao;
        const p = e.pergunta;
        const total = this.tempoResposta();
        const decorrido = agora - e.aberturaEm;
        const respostas = {};
        let acertos = 0;
        for (const j of e.jogadores) {
          // Robô que "ainda não tinha respondido" quando a pergunta fechou responde no último instante.
          if (j.robo && j.ms !== null && j.ms > decorrido) j.ms = decorrido;
          const acertou = j.resposta === p.correta;
          if (acertou) acertos++;
          const ganho = pontosResposta(acertou, j.ms ?? total, p.dobro, total);
          j.pontos += ganho;
          respostas[j.id] = { opcao: j.resposta, ms: j.ms, ganho };
        }
        e.revelacao = { correta: p.correta, respostas };
        e.fala = acertos === 0 ? sortear(FALAS.revelacaoRuim) : sortear(FALAS.revelacaoBoa);
        break;
      }

      case "placar":
        dur = TEMPO.placar;
        e.fala = this.falaPlacar();
        break;

      case "desafio": {
        dur = TEMPO.desafio;
        e.aberturaEm = agora;
        const livres = DESAFIOS.map((_, i) => i).filter((i) => !e.desafiosUsados.includes(i));
        const di = sortear(livres.length ? livres : DESAFIOS.map((_, i) => i));
        e.desafiosUsados.push(di);
        const d = DESAFIOS[di];
        const mostra = embaralhar([0, 1, 2, 3]);
        e.desafio = {
          enunciado: d.enunciado, rotulos: d.rotulos,
          itens: mostra.map((k) => d.itens[k][0]),
          // certa[k] = índice (na lista mostrada) do item que deve ficar na posição k
          certa: [0, 1, 2, 3].map((k) => mostra.indexOf(k)),
          valores: mostra.map((k) => d.itens[k][1]),
        };
        e.desafioRev = null;
        for (const j of e.jogadores) { j.ordem = null; j.ordemMs = null; }
        this.robosDesafio();
        e.fala = FALAS.desafio[0];
        break;
      }

      case "desafio_rev": {
        dur = TEMPO.desafioRev;
        const d = e.desafio;
        const resultados = {};
        for (const j of e.jogadores) {
          const acertos = j.ordem ? j.ordem.filter((v, k) => v === d.certa[k]).length : 0;
          const ganho = pontosDesafio(acertos);
          j.pontos += ganho;
          resultados[j.id] = { acertos, ganho };
        }
        e.desafioRev = { ordem: d.certa, valores: d.valores, resultados };
        e.fala = Object.values(resultados).some((r) => r.acertos === 4) ? "Ordem perfeita! Bônus na conta!" : "Quase! Faltou capricho.";
        break;
      }

      case "piramide_intro": {
        dur = TEMPO.piramideIntro;
        const maior = Math.max(...e.jogadores.map((j) => j.pontos));
        for (const j of e.jogadores) j.degrau = degrauInicial(j.pontos, maior);
        e.pir = null;
        e.fala = FALAS.piramideIntro[0];
        break;
      }

      case "piramide": {
        dur = TEMPO.piramide;
        e.aberturaEm = agora;
        const livres = RELAMPAGO.map((_, i) => i).filter((i) => !e.relampagoUsadas.includes(i));
        const ri = sortear(livres.length ? livres : RELAMPAGO.map((_, i) => i));
        e.relampagoUsadas.push(ri);
        const [texto, [certa, errada]] = RELAMPAGO[ri];
        const inverte = Math.random() < 0.5;
        e.pir = { n: (e.pir?.n ?? 0) + 1, texto, opcoes: inverte ? [errada, certa] : [certa, errada], correta: inverte ? 1 : 0, revelado: false };
        for (const j of e.jogadores) { j.pir = null; j.pirMs = null; }
        this.robosPiramide();
        e.fala = sortear(FALAS.piramide);
        break;
      }

      case "piramide_rev": {
        dur = TEMPO.piramideRev;
        const pr = e.pir;
        pr.revelado = true;
        const decorrido = agora - e.aberturaEm;
        for (const j of e.jogadores) if (j.robo && j.pirMs !== null && j.pirMs > decorrido) j.pirMs = decorrido;
        const certos = e.jogadores.filter((j) => j.pir === pr.correta).sort((a, b) => (a.pirMs ?? 1e9) - (b.pirMs ?? 1e9));
        certos.forEach((j, i) => { j.degrau = Math.min(DEGRAUS, j.degrau + subidaPiramide(i, certos.length)); });
        e.fala = !certos.length ? "Ninguém subiu essa!" : certos.length >= 2 ? `${certos[0].nome} foi o mais rápido: sobe dois!` : `Só ${certos[0].nome} acertou!`;
        break;
      }

      case "podio": {
        const ranking = e.jogadores.slice().sort((a, b) => b.degrau - a.degrau || b.pontos - a.pontos);
        e.vencedor = ranking[0]?.id ?? null;
        e.fala = ranking[0] ? `${ranking[0].nome} é o grande campeão!` : FALAS.podio[0];
        break;
      }
    }

    e.duracao = dur ?? 0;
    e.prazo = dur === null ? null : agora + dur;
    await this.salvar();
    await this.ctx.storage.setAlarm(e.prazo ?? agora + TEMPO.limpeza);
    this.transmitir();
  }

  tempoResposta() {
    return this.e.opcoes.tempoLongo ? TEMPO.respostaLonga : TEMPO.resposta;
  }

  /**
   * Encerra a fase antes do tempo quando todo mundo que está jogando já agiu. Quem caiu não
   * conta; robôs contam no tempo de resposta deles (a fase espera o último, se faltar pouco).
   */
  async verificarFim() {
    const e = this.e;
    if (!e || e.prazo === null) return;
    const ativos = e.jogadores.filter((j) => j.robo || this.conectado(j.id));
    const humanos = ativos.filter((j) => !j.robo);
    const robos = ativos.filter((j) => j.robo);
    const decorrido = Date.now() - e.aberturaEm;
    // Robôs que ainda "estão pensando" respondem em até 2,5 s quando a gente já terminou.
    const esperaRobos = (campo) => Math.min(2500, Math.max(0, ...robos.map((j) => (j[campo] ?? 0) - decorrido)));
    if (e.fase === "portas") {
      if (humanos.length && humanos.every((j) => j.voto !== null)) await this.encurtar(2500);
    } else if (e.fase === "resposta") {
      if (humanos.every((j) => j.resposta !== null)) await this.encurtar(Math.max(700, esperaRobos("ms") + 300));
    } else if (e.fase === "desafio") {
      if (humanos.every((j) => j.ordem)) await this.encurtar(Math.max(700, esperaRobos("ordemMs") + 300));
    } else if (e.fase === "piramide") {
      if (humanos.every((j) => j.pir !== null)) await this.encurtar(Math.max(500, esperaRobos("pirMs") + 300));
    }
  }

  // ---------- Robôs (para testar e para jogar com pouca gente) ----------
  robosPortas() {
    const e = this.e;
    for (const j of e.jogadores.filter((x) => x.robo)) {
      j.voto = Math.floor(Math.random() * 4);
      if (!e.opcoes.sabotagens || !j.cartas.length || Math.random() >= 0.45) continue;
      const carta = j.cartas[0];
      if (carta === "meio") { j.meio = true; j.cartas.shift(); j.usouCarta = true; continue; }
      const alvos = e.jogadores.filter((x) => x.id !== j.id && e.ataques.filter((a) => a.para === x.id).length < MAX_SABOTAGENS_POR_ALVO);
      if (alvos.length) {
        e.ataques.push({ de: j.id, para: sortear(alvos).id, carta });
        j.cartas.shift();
        j.usouCarta = true;
      }
    }
  }

  robosResposta() {
    const e = this.e;
    const p = e.pergunta;
    const total = this.tempoResposta();
    for (const j of e.jogadores.filter((x) => x.robo)) {
      const sabotado = e.ataques.some((a) => a.para === j.id);
      const chance = (sabotado ? 0.5 : 0.68) + (j.meio ? 0.15 : 0);
      const validas = [0, 1, 2, 3].filter((o) => !j.eliminadas.includes(o));
      j.resposta = Math.random() < chance ? p.correta : sortear(validas);
      j.ms = Math.min(total - 500, ALEATORIO(2500, 9500) + (sabotado ? 2500 : 0));
    }
  }

  robosDesafio() {
    const e = this.e;
    for (const j of e.jogadores.filter((x) => x.robo)) {
      const ordem = e.desafio.certa.slice();
      if (Math.random() < 0.55) { const a = Math.floor(Math.random() * 3); [ordem[a], ordem[a + 1]] = [ordem[a + 1], ordem[a]]; }
      j.ordem = ordem;
      j.ordemMs = ALEATORIO(7000, 20000);
    }
  }

  robosPiramide() {
    const e = this.e;
    for (const j of e.jogadores.filter((x) => x.robo)) {
      j.pir = Math.random() < 0.65 ? e.pir.correta : 1 - e.pir.correta;
      j.pirMs = ALEATORIO(1500, 5500);
    }
  }

  // ---------- Ajudantes ----------
  /** Duas portas da mesma família do tema anterior, uma de outra família e a Surpresa. */
  montarPortas() {
    const e = this.e;
    const temas = Object.keys(CATEGORIAS).filter((c) => c !== e.categoriaAnterior);
    let escolhidos;
    if (!e.categoriaAnterior) {
      escolhidos = embaralhar(FAMILIAS.map((_, i) => i)).slice(0, 3).map((f) => sortear(temas.filter((c) => CATEGORIAS[c].familia === f)));
    } else {
      const fam = CATEGORIAS[e.categoriaAnterior].familia;
      const mesma = embaralhar(temas.filter((c) => CATEGORIAS[c].familia === fam)).slice(0, 2);
      const outra = sortear(temas.filter((c) => CATEGORIAS[c].familia !== fam));
      escolhidos = [...mesma, outra];
      while (escolhidos.length < 3) escolhidos.push(sortear(temas.filter((c) => !escolhidos.includes(c))));
    }
    const portas = embaralhar(escolhidos).map((c) => ({ categoria: c, nome: CATEGORIAS[c].nome, icone: CATEGORIAS[c].icone, surpresa: false }));
    portas.push({ categoria: "surpresa", nome: "Surpresa", icone: "❓", surpresa: true });
    return portas;
  }

  disponiveis(cat) {
    const usadas = this.e.usadas[cat] ?? [];
    const todas = CATEGORIAS[cat].perguntas.map((_, i) => i);
    const livres = todas.filter((i) => !usadas.includes(i));
    if (!livres.length) { this.e.usadas[cat] = []; return todas; }
    return livres;
  }

  todosReceberam() {
    const e = this.e;
    return e.jogadores.every((j) => j.robo || !this.conectado(j.id) || j.recebeu >= e.perguntaN);
  }

  async encurtar(ms) {
    const e = this.e;
    const novo = Date.now() + ms;
    if (e.prazo !== null && e.prazo > novo) {
      e.prazo = novo;
      await this.ctx.storage.setAlarm(novo);
    }
  }

  /** Anfitrião: o primeiro jogador (gente, não robô) que entrou e está conectado. */
  anfitriao() {
    const e = this.e;
    const humanos = e.jogadores.filter((j) => !j.robo);
    return (humanos.find((j) => this.conectado(j.id)) || humanos[0] || {}).id || null;
  }

  falaPlacar() {
    const r = this.e.jogadores.slice().sort((a, b) => b.pontos - a.pontos);
    if (!r.length) return "";
    return `${r[0].nome} está na frente com ${r[0].pontos.toLocaleString("pt-BR")} pontos!`;
  }

  jogador(id) {
    return this.e?.jogadores.find((j) => j.id === id);
  }

  conectado(id) {
    return this.ctx.getWebSockets(id).some((ws) => (ws.deserializeAttachment() || {}).papel === "jogador");
  }

  conectadosTodos() {
    return this.ctx.getWebSockets().some((ws) => { const a = ws.deserializeAttachment() || {}; return a.papel === "tv" || a.papel === "jogador"; });
  }

  async salvar() {
    if (this.e) await this.ctx.storage.put("e", this.e);
  }

  async mudou() {
    await this.salvar();
    this.transmitir();
  }

  publico() {
    const e = this.e;
    const revelado = e.fase === "revelacao" || e.fase === "placar";
    const comRelogio = e.fase === "resposta" || e.fase === "desafio" || e.fase === "piramide";
    const campoMs = e.fase === "resposta" ? "ms" : e.fase === "desafio" ? "ordemMs" : "pirMs";
    return {
      codigo: e.codigo,
      fase: e.fase,
      agora: Date.now(),
      prazo: e.prazo,
      aberturaEm: e.aberturaEm,
      semTV: e.semTV,
      opcoes: e.opcoes,
      anfitriao: this.anfitriao(),
      rodada: e.rodada,
      perguntaN: e.perguntaN,
      totalPerguntas: TOTAL_PERGUNTAS,
      jogadores: e.jogadores.map((j) => ({
        id: j.id, nome: j.nome, personagem: j.personagem, pontos: j.pontos, robo: j.robo, saiu: !!j.saiu, degrau: j.degrau,
        conectado: j.robo || this.conectado(j.id),
        pronto:
          e.fase === "portas" ? j.voto !== null :
          e.fase === "resposta" ? !j.robo && j.resposta !== null :
          e.fase === "desafio" ? !j.robo && j.ordem !== null :
          e.fase === "piramide" ? !j.robo && j.pir !== null : false,
        // Robôs: a tela mostra o "✓" no tempo de resposta deles (a resposta em si continua secreta).
        prontoEm: comRelogio && j.robo ? j[campoMs] : null,
        sabotagens: e.fase === "portas" ? [] : e.ataques.filter((a) => a.para === j.id).map((a) => a.carta),
        nCartas: j.cartas.length,
      })),
      portas: e.portas?.map((p, i) => ({ ...p, votos: e.jogadores.filter((j) => j.voto === i).map((j) => j.id) })),
      portaEscolhida: e.portaEscolhida ?? undefined,
      pergunta: e.pergunta && ["leitura", "resposta", "revelacao", "placar"].includes(e.fase)
        ? { n: e.pergunta.n, texto: e.pergunta.texto, opcoes: e.pergunta.opcoes, categoria: e.pergunta.categoria, icone: e.pergunta.icone, dobro: e.pergunta.dobro }
        : undefined,
      revelacao: revelado && e.revelacao ? e.revelacao : undefined,
      // Na fase de portas, as sabotagens ficam em segredo até a pergunta aparecer.
      ataques: e.fase === "portas" ? [] : e.ataques,
      desafio: e.desafio && (e.fase === "desafio" || e.fase === "desafio_rev")
        ? { enunciado: e.desafio.enunciado, itens: e.desafio.itens, rotulos: e.desafio.rotulos } : undefined,
      desafioRev: e.fase === "desafio_rev" && e.desafioRev ? e.desafioRev : undefined,
      piramide: e.pir && (e.fase === "piramide" || e.fase === "piramide_rev")
        ? {
            n: e.pir.n, texto: e.pir.texto, opcoes: e.pir.opcoes,
            correta: e.pir.revelado ? e.pir.correta : undefined,
            respostas: e.pir.revelado ? Object.fromEntries(e.jogadores.map((j) => [j.id, j.pir])) : undefined,
          }
        : undefined,
      vencedor: e.vencedor ?? undefined,
      fala: e.fala,
    };
  }

  voce(id) {
    const j = this.jogador(id);
    if (!j) return null;
    return { id: j.id, cartas: j.cartas, eliminadas: j.eliminadas, resposta: j.resposta, voto: j.voto, jogada: j.jogada, bonus: !!j.bonus, ordem: j.ordem, pir: j.pir };
  }

  transmitir() {
    if (!this.e) return;
    const pub = this.publico();
    for (const ws of this.ctx.getWebSockets()) {
      const { papel, id } = ws.deserializeAttachment() || {};
      if (papel !== "tv" && papel !== "jogador") continue;
      this.mandar(ws, { t: "estado", estado: pub, voce: papel === "jogador" ? this.voce(id) : null });
    }
  }

  mandar(ws, msg) {
    try { ws.send(JSON.stringify(msg)); } catch { /* conexão caiu */ }
  }
}

function novoEstado(codigo, { chave = null, criador = null, semTV = false }) {
  return {
    codigo, chave, criador, semTV, opcoes: { ...OPCOES_PADRAO },
    fase: "lobby", prazo: null, duracao: 0, inicioFase: Date.now(), rodada: 1, perguntaN: 0,
    jogadores: [], usadas: {}, categoriaAnterior: null, portas: null, portaEscolhida: null,
    pergunta: null, aberturaEm: 0, ataques: [], revelacao: null, desafiosUsados: [], desafio: null,
    desafioRev: null, relampagoUsadas: [], pir: null, vencedor: null, fala: "", atividade: Date.now(),
  };
}

function novoJogador(id, nome, personagem, robo) {
  return {
    id, nome, personagem, pontos: 0, robo, saiu: false, degrau: 0, cartas: [], usouCarta: false, jogada: null, bonus: false,
    voto: null, resposta: null, ms: null, meio: false, eliminadas: [], ordem: null, ordemMs: null, recebeu: 0, pir: null, pirMs: null,
  };
}

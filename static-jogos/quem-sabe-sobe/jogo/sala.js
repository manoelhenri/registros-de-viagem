// Motor da sala do Quem Sabe, Sobe!: todas as regras da partida, sem rede e sem Cloudflare.
// Roda em três lugares com o mesmo código:
// - no servidor (salas/src/palco.js, um Durable Object por sala);
// - no navegador, no modo demonstração (nucleo/local.js), com robôs;
// - nos testes (testes/quem-sabe-sobe/), com relógio e sorteio controlados.
// Quem usa o motor entrega um "io" com: agora(), rng(), clientes(), salvar(estado), agendar(ms|null).
// Cada cliente é {papel, sessao, pid, v, enviar(msg), fechar(codigo, motivo)}.
//
// Protocolo v2 (dez/2026): o celular guarda um segredo de sessão (nunca mostrado a ninguém) e
// recebe um id público; toda ação leva um número (a) e é confirmada com {t:"ack", a, ok, motivo};
// ações de fase levam a fase (f) e são recusadas se a fase já mudou. A v1 (id único) continua
// aceita para quem estiver com a página antiga aberta durante uma publicação.
// Sem "?." e "??": este arquivo também roda no navegador das TVs (ver comum.js).
import { CATEGORIAS, FAMILIAS, DESAFIOS, RELAMPAGO } from "../perguntas.js";
import {
  CARTAS, PERSONAGENS, DEGRAUS, FALAS, MAX_CARTAS, MAX_JOGADORES, MAX_RELAMPAGO, MAX_SABOTAGENS_POR_ALVO, TEMPO,
  TOTAL_PERGUNTAS, OPCOES_PADRAO, degrauInicial, embaralhar, pontosDesafio, pontosResposta, rodadaDa, sortear,
  subidaPiramide, tempoLeitura,
} from "../regras.js";

export const PROTOCOLO = 2;
export const LIMITE_MENSAGENS_POR_SEGUNDO = 20;
export const LIMITE_CONEXOES = 16;
const NOMES_ROBO = ["Robozinho", "Tia Byte", "Zé Chip", "Dona Rede", "Biscoito", "Turbo"];
const CHAVE = /^[a-z0-9]{16,40}$/;
const SESSAO = /^[a-z0-9-]{6,40}$/;
const ACOES = ["comecar", "robo", "remover", "reiniciar", "pular", "encerrar"];
const OPCOES_CHAVES = Object.keys(OPCOES_PADRAO);
const ACOES_DE_FASE = ["votar_porta", "usar_carta", "responder", "desafio", "piramide"];
const inteiro = (v, min, max) => Number.isInteger(v) && v >= min && v <= max;
const limpaNome = (n) => String(n || "").replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, 14);

/** Sorteio com semente (mulberry32), para testes e simulações repetíveis. */
export function criarAleatorio(semente) {
  let s = semente >>> 0;
  return function () {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Confere a forma da mensagem. Devolve null se não servir. */
export function validar(m) {
  if (!m || typeof m.t !== "string") return null;
  if (m.a !== undefined && !inteiro(m.a, 0, 1e9)) return null;
  if (m.f !== undefined && !inteiro(m.f, 0, 1e9)) return null;
  switch (m.t) {
    case "ping": return m;
    case "entrar": { const nome = limpaNome(m.nome); return nome && PERSONAGENS.indexOf(m.personagem) >= 0 ? { t: m.t, a: m.a, nome: nome, personagem: m.personagem } : null; }
    case "trocar": return PERSONAGENS.indexOf(m.personagem) >= 0 ? m : null;
    case "votar_porta": return inteiro(m.porta, 0, 3) ? m : null;
    case "usar_carta": return CARTAS.indexOf(m.carta) >= 0 && (m.alvo === undefined || typeof m.alvo === "string") ? m : null;
    case "recebi": return Number.isInteger(m.n) ? m : null;
    case "responder": return inteiro(m.opcao, 0, 3) ? m : null;
    case "desafio": return Array.isArray(m.ordem) && m.ordem.length === 4 && m.ordem.every((v) => inteiro(v, 0, 3)) ? m : null;
    case "piramide": return inteiro(m.opcao, 0, 1) ? m : null;
    case "comando": return ACOES.indexOf(m.acao) >= 0 && (m.alvo === undefined || typeof m.alvo === "string") ? m : null;
    case "opcao": return OPCOES_CHAVES.indexOf(m.chave) >= 0 && typeof m.valor === "boolean" ? m : null;
    case "sair": return m;
    default: return null;
  }
}

/** Sala salva por uma versão anterior do servidor: completa os campos novos sem perder a partida. */
export function migrar(e) {
  if (!e.opcoes) e.opcoes = Object.assign({}, OPCOES_PADRAO);
  if (e.seq === undefined) e.seq = 0;
  if (e.gid === undefined) e.gid = "";
  for (const j of e.jogadores || []) {
    // Na v1 o id público era também a credencial; o jogador continua entrando só pelo protocolo 1.
    if (j.sessao === undefined) j.sessao = j.robo ? null : j.id;
    if (!j.acks) j.acks = [];
  }
  return e;
}

export function novoEstado(codigo, opcoes) {
  const o = opcoes || {};
  return {
    codigo: codigo, chave: o.chave || null, criador: o.criador || null, semTV: !!o.semTV, opcoes: Object.assign({}, OPCOES_PADRAO),
    fase: "lobby", seq: 0, gid: "", prazo: null, duracao: 0, inicioFase: 0, rodada: 1, perguntaN: 0,
    jogadores: [], usadas: {}, categoriaAnterior: null, portas: null, portaEscolhida: null,
    pergunta: null, aberturaEm: 0, ataques: [], revelacao: null, desafiosUsados: [], desafio: null,
    desafioRev: null, relampagoUsadas: [], pir: null, vencedor: null, fala: "", atividade: 0,
  };
}

function novoJogador(id, sessao, nome, personagem, robo) {
  return {
    id: id, sessao: sessao, nome: nome, personagem: personagem, pontos: 0, robo: robo, saiu: false, degrau: 0,
    cartas: [], usouCarta: false, jogada: null, bonus: false, voto: null, resposta: null, ms: null, meio: false,
    eliminadas: [], ordem: null, ordemMs: null, recebeu: 0, pir: null, pirMs: null, acks: [],
  };
}

export class MotorSala {
  constructor(io, estado) {
    this.io = io;
    this.e = estado || null;
    if (this.e && !this.e.opcoes) this.e.opcoes = Object.assign({}, OPCOES_PADRAO);
  }

  rng() { return this.io.rng(); }
  aleatorioEntre(min, max) { return Math.round(min + this.rng() * (max - min)); }
  idPublico() {
    let s = "";
    for (let i = 0; i < 10; i++) s += "abcdefghijkmnpqrstuvwxyz23456789"[Math.floor(this.rng() * 32)];
    return "p" + s;
  }

  // ---------- Conexões ----------
  /**
   * Um cliente quer entrar na sala. Devolve null se pode, ou o motivo da recusa:
   * "inexistente" | "ocupada" | "chave" | "dados" | "cheia".
   */
  conectar(cli, pedido) {
    const p = pedido || {};
    if (this.io.clientes().filter((c) => c.papel === "tv" || c.papel === "jogador").length > LIMITE_CONEXOES) return "cheia";
    if (cli.papel === "tv") {
      if (!CHAVE.test(p.chave || "")) return "dados";
      if (!this.e) {
        if (!p.criar) return "inexistente";
        this.e = novoEstado(p.codigo, { chave: p.chave });
        this.e.atividade = this.io.agora();
        this.io.salvar(this.e);
      } else if (this.e.chave !== p.chave) {
        return p.criar ? "ocupada" : "chave";
      }
      cli.pid = "tv";
    } else {
      if (!SESSAO.test(cli.sessao || "")) return "dados";
      if (!this.e) {
        if (!p.criar || !p.semtv) return "inexistente";
        this.e = novoEstado(p.codigo, { criador: cli.sessao, semTV: true });
        this.e.atividade = this.io.agora();
        this.io.salvar(this.e);
      } else if (p.criar && p.semtv && this.e.criador !== cli.sessao) {
        return "ocupada";
      }
      const j = this.porSessao(cli.sessao);
      cli.pid = j ? j.id : null;
    }
    this.e.atividade = this.io.agora();
    if (this.e.prazo === null) this.io.agendar(this.io.agora() + TEMPO.limpeza);
    this.transmitir();
    return null;
  }

  desconectou() {
    if (!this.e) return;
    this.verificarFim();
    this.transmitir();
  }

  // ---------- Mensagens ----------
  mensagem(cli, bruto) {
    if (!this.e || typeof bruto !== "string" || bruto.length > 2000) return;
    // Limite simples por conexão: 20 mensagens por segundo.
    const agora = this.io.agora();
    const b = cli.balde || (cli.balde = { inicio: agora, n: 0 });
    if (agora - b.inicio > 1000) { b.inicio = agora; b.n = 0; }
    if (++b.n > LIMITE_MENSAGENS_POR_SEGUNDO) return;
    let dados;
    try { dados = JSON.parse(bruto); } catch (err) { return; }
    const msg = validar(dados);
    if (!msg) {
      if (dados && inteiro(dados.a, 0, 1e9)) this.ack(cli, dados.a, false, "invalida");
      return;
    }
    if (msg.t === "ping") { cli.enviar({ t: "pong", agora: agora, c: typeof dados.c === "number" ? dados.c : null }); return; }
    if (cli.papel !== "tv" && cli.papel !== "jogador") return;
    this.e.atividade = agora;

    // Ação repetida (reenvio depois de cair): confirma de novo sem refazer.
    const j = cli.papel === "jogador" ? this.porSessao(cli.sessao) : null;
    if (j && msg.a !== undefined) {
      const ja = j.acks.filter((x) => x[0] === msg.a)[0];
      if (ja) { this.ack(cli, msg.a, ja[1], ja[2]); return; }
    }
    // Ação de uma fase que já passou
    if (msg.f !== undefined && ACOES_DE_FASE.indexOf(msg.t) >= 0 && msg.f !== this.e.seq) return this.responder(cli, j, msg, "fase");

    const manda = cli.papel === "tv" || (cli.papel === "jogador" && j && j.id === this.anfitriao());
    let motivo = null;
    if (msg.t === "comando") motivo = manda ? this.comando(msg.acao, msg.alvo, msg.f) : "anfitriao";
    else if (msg.t === "opcao") motivo = manda ? this.opcao(msg.chave, msg.valor) : "anfitriao";
    else if (cli.papel === "tv") motivo = "papel";
    else motivo = this.doJogador(cli, j, msg);
    this.responder(cli, j || this.porSessao(cli.sessao), msg, motivo);
  }

  responder(cli, j, msg, motivo) {
    const ok = !motivo;
    if (msg.a !== undefined) {
      if (j) { j.acks.push([msg.a, ok, motivo || null]); if (j.acks.length > 20) j.acks.shift(); }
      this.ack(cli, msg.a, ok, motivo);
    } else if (!ok && motivo && motivo.length > 12) {
      cli.enviar({ t: "erro", msg: motivo }); // v1: só os avisos com texto
    }
    if (ok) this.mudou();
  }

  ack(cli, a, ok, motivo) {
    cli.enviar(ok ? { t: "ack", a: a, ok: true } : { t: "ack", a: a, ok: false, motivo: motivo || "recusada" });
  }

  // Devolve null quando deu certo, ou o motivo da recusa.
  doJogador(cli, j, msg) {
    const e = this.e;
    if (msg.t === "entrar") {
      if (j) { j.nome = msg.nome; return null; }
      if (e.fase !== "lobby") return "A partida já começou. Espere a próxima!";
      if (e.jogadores.length >= MAX_JOGADORES) return "A sala está cheia (6 jogadores).";
      const ocupado = e.jogadores.some((x) => x.personagem === msg.personagem);
      const personagem = ocupado ? PERSONAGENS.filter((p) => !e.jogadores.some((x) => x.personagem === p))[0] : msg.personagem;
      // v2: id público novo; v1 (página antiga): o próprio id da conexão.
      let pid = cli.v === PROTOCOLO ? this.idPublico() : cli.sessao;
      // Protocolo 1: o id não pode coincidir com o id público de ninguém (senão viraria outra pessoa).
      if (e.jogadores.some((x) => x.id === pid)) {
        if (cli.v !== PROTOCOLO) return "dados";
        while (e.jogadores.some((x) => x.id === pid)) pid = this.idPublico();
      }
      e.jogadores.push(novoJogador(pid, cli.sessao, msg.nome, personagem, false));
      this.ligarSessao(cli.sessao, pid);
      return null;
    }
    if (!j) return "fora";

    switch (msg.t) {
      case "sair":
        if (e.fase === "lobby") e.jogadores = e.jogadores.filter((x) => x.id !== j.id);
        else { j.robo = true; j.saiu = true; j.sessao = null; }
        cli.papel = "fora";
        cli.fechar(1000, "saiu");
        this.verificarFim();
        return null;

      case "trocar":
        if (e.fase !== "lobby") return "fase";
        if (e.jogadores.some((x) => x.personagem === msg.personagem)) return "ocupado";
        j.personagem = msg.personagem;
        return null;

      case "votar_porta":
        if (e.fase !== "portas" || !e.portas) return "fase";
        j.voto = msg.porta;
        this.verificarFim();
        return null;

      case "usar_carta": {
        if (e.fase !== "portas" || !e.opcoes.sabotagens) return "fase";
        if (j.usouCarta) return "Você já jogou uma carta nesta pergunta.";
        const idx = j.cartas.indexOf(msg.carta);
        if (idx < 0) return "sem-carta";
        if (msg.carta === "meio") {
          j.meio = true;
          j.jogada = { carta: "meio", alvo: null };
        } else {
          const alvo = msg.alvo ? this.jogador(msg.alvo) : null;
          if (!alvo || alvo.id === j.id) return "alvo";
          if (e.ataques.filter((a) => a.para === alvo.id).length >= MAX_SABOTAGENS_POR_ALVO) return alvo.nome + " já está sabotado demais!";
          e.ataques.push({ de: j.id, para: alvo.id, carta: msg.carta });
          j.jogada = { carta: msg.carta, alvo: alvo.id };
        }
        j.cartas.splice(idx, 1);
        j.usouCarta = true;
        return null;
      }

      case "recebi":
        j.recebeu = Math.max(j.recebeu, msg.n);
        if (e.fase === "leitura" && e.prazo !== null && this.io.agora() >= e.prazo && this.todosReceberam()) this.avancar();
        return null;

      case "responder":
        if (e.fase !== "resposta" || !e.pergunta || j.robo) return "prazo";
        if (j.resposta !== null) return "ja";
        if (j.eliminadas.indexOf(msg.opcao) >= 0) return "cortada";
        j.resposta = msg.opcao;
        j.ms = Math.max(0, this.io.agora() - e.aberturaEm);
        this.verificarFim();
        return null;

      case "desafio":
        if (e.fase !== "desafio" || j.robo) return "prazo";
        if (j.ordem) return "ja";
        if (msg.ordem.filter((v, i, a) => a.indexOf(v) === i).length !== 4) return "invalida";
        j.ordem = msg.ordem;
        j.ordemMs = this.io.agora() - e.aberturaEm;
        this.verificarFim();
        return null;

      case "piramide":
        if (e.fase !== "piramide" || !e.pir || j.robo) return "prazo";
        if (j.pir !== null) return "ja";
        j.pir = msg.opcao;
        j.pirMs = this.io.agora() - e.aberturaEm;
        this.verificarFim();
        return null;
    }
    return "invalida";
  }

  // ---------- Comandos (TV ou anfitrião) ----------
  comando(acao, alvo, f) {
    const e = this.e;
    if (acao === "robo") {
      if (e.fase !== "lobby" || e.jogadores.length >= MAX_JOGADORES) return "cheia";
      const livre = PERSONAGENS.filter((p) => !e.jogadores.some((x) => x.personagem === p))[0];
      const nome = NOMES_ROBO.filter((n) => !e.jogadores.some((x) => x.nome === n))[0] || "Robô";
      e.jogadores.push(novoJogador("robo-" + this.idPublico().slice(1, 9), null, nome, livre, true));
      return null;
    }
    if (acao === "remover") {
      if (e.fase !== "lobby" || !alvo) return "fase";
      const j = this.jogador(alvo);
      if (!j) return "alvo";
      e.jogadores = e.jogadores.filter((x) => x.id !== alvo);
      this.io.clientes().filter((c) => c.papel === "jogador" && j.sessao && c.sessao === j.sessao).forEach((c) => {
        c.enviar({ t: "erro", codigo: "removido" });
        c.papel = "fora";
        c.fechar(4004, "removido");
      });
      return null;
    }
    if (acao === "comecar") {
      if (e.fase !== "lobby" || !e.jogadores.length) return "fase";
      this.irPara("intro");
      return null;
    }
    if ((acao === "reiniciar" && e.fase === "podio") || (acao === "encerrar" && e.fase !== "lobby")) {
      // Volta ao lobby com os mesmos jogadores (quem saiu no meio vai embora) e tudo zerado.
      e.jogadores = e.jogadores.filter((j) => !j.saiu).map((j) => novoJogador(j.id, j.sessao, j.nome, j.personagem, j.robo));
      Object.assign(e, { rodada: 1, perguntaN: 0, categoriaAnterior: null, vencedor: null, pergunta: null, revelacao: null, pir: null, desafio: null, desafioRev: null, ataques: [] });
      this.irPara("lobby");
      return null;
    }
    if (acao === "pular") {
      if (e.prazo === null) return "fase";
      if (f !== undefined && f !== e.seq) return "fase"; // dois toques em "pular" não pulam duas fases
      e.prazo = this.io.agora();
      this.avancar();
      return null;
    }
    return "invalida";
  }

  opcao(chave, valor) {
    if (chave !== "voz" && this.e.fase !== "lobby") return "fase";
    this.e.opcoes[chave] = valor;
    return null;
  }

  // ---------- Alarme e máquina de estados ----------
  alarme() {
    const e = this.e;
    if (!e) return "nada";
    const agora = this.io.agora();
    if (e.prazo === null) {
      if (agora - e.atividade >= TEMPO.limpeza && !this.io.clientes().some((c) => c.papel === "tv" || c.papel === "jogador")) return "apagar";
      this.io.agendar(agora + TEMPO.limpeza);
      return "nada";
    }
    if (agora + 50 < e.prazo) { this.io.agendar(e.prazo); return "nada"; }
    this.avancar();
    return "nada";
  }

  avancar() {
    const e = this.e;
    switch (e.fase) {
      case "intro": e.perguntaN = 1; return this.irPara("portas");
      case "portas": return this.irPara("leitura");
      case "leitura":
        if (!this.todosReceberam() && this.io.agora() < e.inicioFase + e.duracao + TEMPO.folgaRecebi) {
          e.prazo = this.io.agora() + 250;
          this.io.salvar(e);
          this.io.agendar(e.prazo);
          return;
        }
        return this.irPara("resposta");
      case "resposta": return this.irPara("revelacao");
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
      case "desafio": return this.irPara("desafio_rev");
      case "desafio_rev": e.perguntaN++; return this.irPara("portas");
      case "piramide_intro": return this.irPara("piramide");
      case "piramide": return this.irPara("piramide_rev");
      case "piramide_rev": {
        const topo = e.jogadores.some((j) => j.degrau >= DEGRAUS);
        if (topo || (e.pir ? e.pir.n : 0) >= MAX_RELAMPAGO) return this.irPara("podio");
        return this.irPara("piramide");
      }
    }
  }

  irPara(fase) {
    const e = this.e;
    const agora = this.io.agora();
    const rng = () => this.rng();
    e.fase = fase;
    e.seq = (e.seq || 0) + 1;
    e.inicioFase = agora;
    let dur = null;

    switch (fase) {
      case "lobby":
        e.fala = "";
        break;

      case "intro":
        dur = TEMPO.intro;
        e.gid = this.idPublico().slice(1, 7);
        e.fala = sortear(FALAS.intro, rng);
        break;

      case "portas": {
        dur = TEMPO.portas;
        e.rodada = rodadaDa(e.perguntaN);
        const inicioRodada = (e.perguntaN - 1) % 3 === 0;
        e.fala = e.perguntaN === 7 ? FALAS.dobro[0] : sortear(FALAS.portas, rng);
        e.ataques = [];
        e.revelacao = null;
        e.pergunta = null;
        for (const j of e.jogadores) {
          Object.assign(j, { voto: null, resposta: null, ms: null, meio: false, eliminadas: [], usouCarta: false, jogada: null, ordem: null, bonus: false });
          if (inicioRodada && e.opcoes.sabotagens && j.cartas.length < MAX_CARTAS) j.cartas.push(sortear(CARTAS, rng));
        }
        // Ajuda para quem está atrás: o último colocado ganha uma carta extra por rodada.
        if (inicioRodada && e.rodada > 1 && e.opcoes.sabotagens && e.jogadores.length > 1) {
          const menor = Math.min.apply(null, e.jogadores.map((j) => j.pontos));
          const maior = Math.max.apply(null, e.jogadores.map((j) => j.pontos));
          if (menor < maior) {
            for (const j of e.jogadores.filter((x) => x.pontos === menor && x.cartas.length < MAX_CARTAS)) {
              j.cartas.push(sortear(CARTAS, rng));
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
        const contagem = portas.map((p, i) => ({ i: i, v: e.jogadores.filter((j) => j.voto === i).length }));
        const max = Math.max.apply(null, contagem.map((c) => c.v));
        const escolhida = sortear(contagem.filter((c) => c.v === max).map((c) => c.i), rng);
        e.portaEscolhida = escolhida;
        let cat = portas[escolhida].categoria;
        if (portas[escolhida].surpresa) {
          const fora = portas.filter((p) => !p.surpresa).map((p) => p.categoria);
          cat = sortear(Object.keys(CATEGORIAS).filter((c) => fora.indexOf(c) < 0 && c !== e.categoriaAnterior), rng);
        }
        e.categoriaAnterior = cat;
        const idx = sortear(this.disponiveis(cat), rng);
        (e.usadas[cat] = e.usadas[cat] || []).push(idx);
        const bruta = CATEGORIAS[cat].perguntas[idx];
        const ordem = embaralhar([0, 1, 2, 3], rng);
        const correta = ordem.indexOf(0);
        e.pergunta = {
          n: e.perguntaN, texto: bruta[0], opcoes: ordem.map((o) => bruta[1][o]), correta: correta,
          categoria: CATEGORIAS[cat].nome, icone: CATEGORIAS[cat].icone, dobro: e.rodada === 3,
        };
        for (const j of e.jogadores) {
          if (j.meio) j.eliminadas = embaralhar([0, 1, 2, 3].filter((o) => o !== correta), rng).slice(0, 2);
          if (j.robo) j.recebeu = e.perguntaN;
        }
        dur = tempoLeitura(bruta[0]) + 1900; // a porta abre por 1,9 s antes da pergunta aparecer
        e.fala = e.pergunta.dobro ? "Valendo o DOBRO!" : sortear(FALAS.leitura, rng);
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
          const ganho = pontosResposta(acertou, j.ms === null ? total : j.ms, p.dobro, total);
          j.pontos += ganho;
          respostas[j.id] = { opcao: j.resposta, ms: j.ms, ganho: ganho };
        }
        e.revelacao = { correta: p.correta, respostas: respostas };
        e.fala = acertos === 0 ? sortear(FALAS.revelacaoRuim, rng) : sortear(FALAS.revelacaoBoa, rng);
        break;
      }

      case "placar":
        dur = TEMPO.placar;
        e.fala = this.falaPlacar();
        break;

      case "desafio": {
        dur = TEMPO.desafio;
        e.aberturaEm = agora;
        const todos = DESAFIOS.map((_, i) => i);
        const livres = todos.filter((i) => e.desafiosUsados.indexOf(i) < 0);
        const di = sortear(livres.length ? livres : todos, rng);
        e.desafiosUsados.push(di);
        const d = DESAFIOS[di];
        const mostra = embaralhar([0, 1, 2, 3], rng);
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
          resultados[j.id] = { acertos: acertos, ganho: ganho };
        }
        e.desafioRev = { ordem: d.certa, valores: d.valores, resultados: resultados };
        e.fala = Object.keys(resultados).some((k) => resultados[k].acertos === 4) ? "Ordem perfeita! Bônus na conta!" : "Quase! Faltou capricho.";
        break;
      }

      case "piramide_intro": {
        dur = TEMPO.piramideIntro;
        const maior = Math.max.apply(null, e.jogadores.map((j) => j.pontos));
        for (const j of e.jogadores) j.degrau = degrauInicial(j.pontos, maior);
        e.pir = null;
        e.fala = FALAS.piramideIntro[0];
        break;
      }

      case "piramide": {
        dur = TEMPO.piramide;
        e.aberturaEm = agora;
        const todos = RELAMPAGO.map((_, i) => i);
        const livres = todos.filter((i) => e.relampagoUsadas.indexOf(i) < 0);
        const ri = sortear(livres.length ? livres : todos, rng);
        e.relampagoUsadas.push(ri);
        const texto = RELAMPAGO[ri][0], certa = RELAMPAGO[ri][1][0], errada = RELAMPAGO[ri][1][1];
        const inverte = rng() < 0.5;
        e.pir = { n: (e.pir ? e.pir.n : 0) + 1, texto: texto, opcoes: inverte ? [errada, certa] : [certa, errada], correta: inverte ? 1 : 0, revelado: false };
        for (const j of e.jogadores) { j.pir = null; j.pirMs = null; }
        this.robosPiramide();
        e.fala = sortear(FALAS.piramide, rng);
        break;
      }

      case "piramide_rev": {
        dur = TEMPO.piramideRev;
        const pr = e.pir;
        pr.revelado = true;
        const decorrido = agora - e.aberturaEm;
        for (const j of e.jogadores) if (j.robo && j.pirMs !== null && j.pirMs > decorrido) j.pirMs = decorrido;
        const certos = e.jogadores.filter((j) => j.pir === pr.correta).sort((a, b) => (a.pirMs === null ? 1e9 : a.pirMs) - (b.pirMs === null ? 1e9 : b.pirMs));
        certos.forEach((j, i) => { j.degrau = Math.min(DEGRAUS, j.degrau + subidaPiramide(i, certos.length)); });
        e.fala = !certos.length ? "Ninguém subiu essa!" : certos.length >= 2 ? certos[0].nome + " foi o mais rápido: sobe dois!" : "Só " + certos[0].nome + " acertou!";
        break;
      }

      case "podio": {
        const ranking = e.jogadores.slice().sort((a, b) => b.degrau - a.degrau || b.pontos - a.pontos);
        e.vencedor = ranking[0] ? ranking[0].id : null;
        e.fala = ranking[0] ? ranking[0].nome + " é o grande campeão!" : FALAS.podio[0];
        break;
      }
    }

    // Confirmações de leitura valem por partida: zeram ao voltar ao lobby.
    if (fase === "lobby" || fase === "intro") for (const j of e.jogadores) { j.recebeu = 0; j.acks = []; }
    e.duracao = dur === null ? 0 : dur;
    e.prazo = dur === null ? null : agora + dur;
    this.io.salvar(e);
    this.io.agendar(e.prazo === null ? agora + TEMPO.limpeza : e.prazo);
    this.transmitir();
  }

  tempoResposta() {
    return this.e.opcoes.tempoLongo ? TEMPO.respostaLonga : TEMPO.resposta;
  }

  /**
   * Encerra a fase antes do tempo quando todo mundo que está jogando já agiu. Quem caiu não
   * conta; robôs que ainda "estão pensando" respondem em até 2,5 s.
   */
  verificarFim() {
    const e = this.e;
    if (!e || e.prazo === null) return;
    const ativos = e.jogadores.filter((j) => j.robo || this.conectado(j.id));
    const humanos = ativos.filter((j) => !j.robo);
    const robos = ativos.filter((j) => j.robo);
    const decorrido = this.io.agora() - e.aberturaEm;
    const esperaRobos = (campo) => Math.min(2500, Math.max.apply(null, [0].concat(robos.map((j) => (j[campo] || 0) - decorrido))));
    if (e.fase === "portas") {
      if (humanos.length && humanos.every((j) => j.voto !== null)) this.encurtar(2500);
    } else if (e.fase === "resposta") {
      if (humanos.every((j) => j.resposta !== null)) this.encurtar(Math.max(700, esperaRobos("ms") + 300));
    } else if (e.fase === "desafio") {
      if (humanos.every((j) => j.ordem)) this.encurtar(Math.max(700, esperaRobos("ordemMs") + 300));
    } else if (e.fase === "piramide") {
      if (humanos.every((j) => j.pir !== null)) this.encurtar(Math.max(500, esperaRobos("pirMs") + 300));
    }
  }

  encurtar(ms) {
    const e = this.e;
    const novo = this.io.agora() + ms;
    if (e.prazo !== null && e.prazo > novo) {
      e.prazo = novo;
      this.io.agendar(novo);
    }
  }

  // ---------- Robôs ----------
  robosPortas() {
    const e = this.e;
    for (const j of e.jogadores.filter((x) => x.robo)) {
      j.voto = Math.floor(this.rng() * 4);
      if (!e.opcoes.sabotagens || !j.cartas.length || this.rng() >= 0.45) continue;
      const carta = j.cartas[0];
      if (carta === "meio") { j.meio = true; j.cartas.shift(); j.usouCarta = true; continue; }
      const alvos = e.jogadores.filter((x) => x.id !== j.id && e.ataques.filter((a) => a.para === x.id).length < MAX_SABOTAGENS_POR_ALVO);
      if (alvos.length) {
        e.ataques.push({ de: j.id, para: sortear(alvos, () => this.rng()).id, carta: carta });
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
      const validas = [0, 1, 2, 3].filter((o) => j.eliminadas.indexOf(o) < 0);
      j.resposta = this.rng() < chance ? p.correta : sortear(validas, () => this.rng());
      j.ms = Math.min(total - 500, this.aleatorioEntre(2500, 9500) + (sabotado ? 2500 : 0));
    }
  }

  robosDesafio() {
    const e = this.e;
    for (const j of e.jogadores.filter((x) => x.robo)) {
      const ordem = e.desafio.certa.slice();
      if (this.rng() < 0.55) { const a = Math.floor(this.rng() * 3); const t = ordem[a]; ordem[a] = ordem[a + 1]; ordem[a + 1] = t; }
      j.ordem = ordem;
      j.ordemMs = this.aleatorioEntre(7000, 20000);
    }
  }

  robosPiramide() {
    const e = this.e;
    for (const j of e.jogadores.filter((x) => x.robo)) {
      j.pir = this.rng() < 0.65 ? e.pir.correta : 1 - e.pir.correta;
      j.pirMs = this.aleatorioEntre(1500, 5500);
    }
  }

  // ---------- Ajudantes ----------
  /** Duas portas da mesma família do tema anterior, uma de outra família e a Surpresa. */
  montarPortas() {
    const e = this.e;
    const rng = () => this.rng();
    const temas = Object.keys(CATEGORIAS).filter((c) => c !== e.categoriaAnterior);
    let escolhidos;
    if (!e.categoriaAnterior) {
      escolhidos = embaralhar(FAMILIAS.map((_, i) => i), rng).slice(0, 3).map((f) => sortear(temas.filter((c) => CATEGORIAS[c].familia === f), rng));
    } else {
      const fam = CATEGORIAS[e.categoriaAnterior].familia;
      const mesma = embaralhar(temas.filter((c) => CATEGORIAS[c].familia === fam), rng).slice(0, 2);
      escolhidos = mesma.concat([sortear(temas.filter((c) => CATEGORIAS[c].familia !== fam), rng)]);
      while (escolhidos.length < 3) escolhidos.push(sortear(temas.filter((c) => escolhidos.indexOf(c) < 0), rng));
    }
    const portas = embaralhar(escolhidos, rng).map((c) => ({ categoria: c, nome: CATEGORIAS[c].nome, icone: CATEGORIAS[c].icone, surpresa: false }));
    portas.push({ categoria: "surpresa", nome: "Surpresa", icone: "❓", surpresa: true });
    return portas;
  }

  disponiveis(cat) {
    const usadas = this.e.usadas[cat] || [];
    const todas = CATEGORIAS[cat].perguntas.map((_, i) => i);
    const livres = todas.filter((i) => usadas.indexOf(i) < 0);
    if (!livres.length) { this.e.usadas[cat] = []; return todas; }
    return livres;
  }

  todosReceberam() {
    const e = this.e;
    return e.jogadores.every((j) => j.robo || !this.conectado(j.id) || j.recebeu >= e.perguntaN);
  }

  /** Anfitrião: o primeiro jogador (gente, não robô) que entrou e está conectado. */
  anfitriao() {
    const humanos = this.e.jogadores.filter((j) => !j.robo);
    const on = humanos.filter((j) => this.conectado(j.id))[0];
    return (on || humanos[0] || {}).id || null;
  }

  falaPlacar() {
    const r = this.e.jogadores.slice().sort((a, b) => b.pontos - a.pontos);
    if (!r.length) return "";
    return r[0].nome + " está na frente com " + r[0].pontos.toLocaleString("pt-BR") + " pontos!";
  }

  jogador(id) { return this.e ? this.e.jogadores.filter((j) => j.id === id)[0] : undefined; }
  porSessao(sessao) { return sessao && this.e ? this.e.jogadores.filter((j) => j.sessao === sessao)[0] : undefined; }

  ligarSessao(sessao, pid) {
    this.io.clientes().forEach((c) => { if (c.papel === "jogador" && c.sessao === sessao) c.pid = pid; });
  }

  conectado(pid) {
    return this.io.clientes().some((c) => c.papel === "jogador" && c.pid === pid);
  }

  mudou() {
    this.io.salvar(this.e);
    this.transmitir();
  }

  publico() {
    const e = this.e;
    const revelado = e.fase === "revelacao" || e.fase === "placar";
    const comRelogio = e.fase === "resposta" || e.fase === "desafio" || e.fase === "piramide";
    const campoMs = e.fase === "resposta" ? "ms" : e.fase === "desafio" ? "ordemMs" : "pirMs";
    const anfitriao = this.anfitriao();
    return {
      v: PROTOCOLO,
      codigo: e.codigo, fase: e.fase, seq: e.seq, gid: e.gid,
      agora: this.io.agora(), prazo: e.prazo, aberturaEm: e.aberturaEm,
      semTV: e.semTV, opcoes: e.opcoes, anfitriao: anfitriao,
      rodada: e.rodada, perguntaN: e.perguntaN, totalPerguntas: TOTAL_PERGUNTAS,
      jogadores: e.jogadores.map((j) => ({
        id: j.id, nome: j.nome, personagem: j.personagem, pontos: j.pontos, robo: j.robo, saiu: !!j.saiu, degrau: j.degrau,
        conectado: j.robo || this.conectado(j.id),
        pronto:
          e.fase === "portas" ? j.voto !== null :
          e.fase === "resposta" ? !j.robo && j.resposta !== null :
          e.fase === "desafio" ? !j.robo && j.ordem !== null :
          e.fase === "piramide" ? !j.robo && j.pir !== null : false,
        // Robôs: a tela mostra o "✓" no tempo deles (a resposta continua secreta).
        prontoEm: comRelogio && j.robo ? j[campoMs] : null,
        sabotagens: e.fase === "portas" ? [] : e.ataques.filter((a) => a.para === j.id).map((a) => a.carta),
        nCartas: j.cartas.length,
      })),
      portas: e.portas ? e.portas.map((p, i) => Object.assign({}, p, { votos: e.jogadores.filter((j) => j.voto === i).map((j) => j.id) })) : undefined,
      portaEscolhida: e.portaEscolhida === null ? undefined : e.portaEscolhida,
      pergunta: e.pergunta && ["leitura", "resposta", "revelacao", "placar"].indexOf(e.fase) >= 0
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
            respostas: e.pir.revelado ? e.jogadores.reduce((o, j) => { o[j.id] = j.pir; return o; }, {}) : undefined,
          }
        : undefined,
      vencedor: e.vencedor || undefined,
      fala: e.fala,
    };
  }

  voce(cli) {
    const j = this.porSessao(cli.sessao);
    if (!j) return null;
    return { id: j.id, cartas: j.cartas, eliminadas: j.eliminadas, resposta: j.resposta, voto: j.voto, jogada: j.jogada, bonus: !!j.bonus, ordem: j.ordem, pir: j.pir };
  }

  transmitir() {
    if (!this.e) return;
    const pub = this.publico();
    for (const c of this.io.clientes()) {
      if (c.papel !== "tv" && c.papel !== "jogador") continue;
      c.enviar({ t: "estado", estado: pub, voce: c.papel === "jogador" ? this.voce(c) : null });
    }
  }
}

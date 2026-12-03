// Celular: o controle de cada jogador e a página inicial do jogo.
// Dois jeitos de jogar:
// - com TV: o celular é só o controle (vota, joga cartas, responde) e o resto aparece na TV;
// - sem TV: o celular mostra também a pergunta, a revelação, o placar e a Pirâmide.
// O primeiro jogador (👑 anfitrião) comanda a partida pelo celular. A tela é redesenhada por
// partes e só quando muda, para não apagar o que a pessoa está fazendo.
// Sem "?." e "??" (ver comum.js).
import { boneco } from "./personagens.js";
import { liberarSom, alternarMudo, estaMudo, som } from "./som.js";
import { esc, por, milhar, sessaoDoAparelho, DEMO, conectar, OPCOES, atualizarRelogios, manterTelaAcesa, confirmar, desenharQR, confete } from "./comum.js";
import qrcode from "./qrcode.js";
import { CARTA_INFO, COR_PERSONAGEM, NOMES_PERSONAGEM, PERSONAGENS, TEMPO, FALAS, DEGRAUS, ranking } from "./regras.js";

const LOGO = `<h1 class="cel-logo">Quem Sabe,<br>Sobe!</h1>`;
const LETRAS = "BCDFGHJKLMNPQRSTVWXZ";
const novoCodigo = () => Array.from(crypto.getRandomValues(new Uint8Array(4)), (b) => LETRAS[b % LETRAS.length]).join("");

const COMO_JOGAR = `<h2>Como jogar</h2>
  <ol class="regras">
    <li><b>Portas:</b> antes de cada pergunta, todos votam numa porta. Ela decide o assunto. A Surpresa sorteia qualquer um.</li>
    <li><b>Cartas:</b> você ganha uma carta por rodada (quem está em último ganha mais uma). Jogue na hora das portas: 🟢 gosma, 🧊 gelo, 💥 bombinhas e 🦋 traças atrapalham o alvo; ✂️ meio a meio corta duas erradas pra você.</li>
    <li><b>Pontos:</b> acertar vale 500, e quanto mais rápido, mais (até 1.000). Na rodada 3, tudo vale o dobro.</li>
    <li><b>Desafio:</b> depois das rodadas 1 e 2, coloque 4 coisas em ordem.</li>
    <li><b>Pirâmide:</b> quem está na frente começa mais alto. Acertou, sobe; o mais rápido sobe dois. Quem chegar ao topo vence.</li>
  </ol>`;

// ---------------- Página inicial ----------------
export function iniciarInicio(raiz) {
  document.title = "Quem Sabe, Sobe!";
  const elenco = PERSONAGENS.map((p, i) => boneco(p, { tamanho: 96, pose: i % 2 ? "parado" : "comemorando" })).join("");
  raiz.innerHTML = `<div class="cel cel-centro inicio">
    ${LOGO}
    <p class="cel-texto">O show de perguntas da família. Até 6 jogadores, cada um no seu celular.</p>
    <div class="inicio-elenco">${elenco}</div>
    <a class="cel-botao" href="?tv">📺 Abrir o palco na TV</a>
    <p class="cel-texto pequeno">Abra numa TV, computador ou tablet. Depois cada um entra pelo celular.</p>
    <a class="cel-botao secundario" href="?semtv">📱 Jogar sem TV</a>
    <p class="cel-texto pequeno">Cada celular mostra tudo: pergunta, placar e Pirâmide.</p>
    <p class="cel-rotulo">Já tem um código?</p>
    <form class="cel-codigo-linha" id="f-codigo">
      <input id="codigo" class="cel-codigo" maxlength="4" autocomplete="off" autocapitalize="characters" aria-label="Código da sala" placeholder="ABCD">
      <button class="cel-botao terciario" type="submit">Entrar</button>
    </form>
    <button class="cel-link" id="b-como">Como jogar</button>
    <a class="inicio-mais" href="../">Mais jogos</a>
  </div>`;
  const input = raiz.querySelector("#codigo");
  input.addEventListener("input", () => { input.value = input.value.toUpperCase().replace(/[^A-Z]/g, ""); });
  raiz.querySelector("#f-codigo").addEventListener("submit", (ev) => {
    ev.preventDefault();
    if (input.value.length === 4) location.search = "?sala=" + input.value;
    else input.focus();
  });
  raiz.querySelector("#b-como").onclick = () => folhaInfo(raiz.firstElementChild, COMO_JOGAR);
}

/** Folha que sobe de baixo com um texto e o botão Fechar. */
function folhaInfo(pai, html) {
  const f = document.createElement("div");
  f.className = "cel-folha-fundo";
  f.innerHTML = `<div class="cel-folha" role="dialog">${html}<button class="cel-botao" data-fechar>Entendi</button></div>`;
  f.addEventListener("click", (ev) => { if (ev.target === f || ev.target.closest("[data-fechar]")) f.remove(); });
  pai.appendChild(f);
  return f;
}

// ---------------- Jogo no celular ----------------
export function iniciarCelular(raiz, codigoInicial, opcoes) {
  let criar = !!(opcoes && opcoes.criar);
  let codigo = codigoInicial || novoCodigo();
  document.title = "Quem Sabe, Sobe! · " + codigo;
  const sessao = sessaoDoAparelho();
  let id = null; // id público, sorteado pela sala (vem em voce.id)
  let e = null;
  let voce = null;
  let conectado = false;
  let chaveFase = "";
  let L = {}; // estado local da tela, zerado a cada fase
  let nome = "";
  try { nome = localStorage.getItem("qss_nome") || ""; } catch (err) { /* ok */ }
  let escolha = null;
  let conexao = null;
  let pararConfete = null;
  manterTelaAcesa();

  raiz.innerHTML = `<div class="cel cel-centro"><p class="cel-texto">${criar ? "Criando a sala…" : "Conectando à sala " + esc(codigo) + "…"}</p></div>`;

  function abrir() {
    if (conexao) conexao.fechar();
    conexao = conectar({
      codigo: codigo, papel: "jogador", sessao: sessao, criar: criar, semTV: criar,
      aoEstado: (est, v) => {
        e = est; voce = v; id = v ? v.id : null;
        if (criar) { criar = false; history.replaceState({ qss: "marcador" }, "", DEMO ? "?demo" : "?sala=" + codigo); document.title = "Quem Sabe, Sobe! · " + codigo; }
        desenhar();
      },
      aoErro: (msg) => aviso(msg),
      aoRecusar: (motivo) => {
        if (motivo === "ocupada" && criar) { codigo = novoCodigo(); return abrir(); }
        const texto = motivo === "inexistente" ? "Não achei a sala " + esc(codigo) + ". Confira o código na TV."
          : motivo === "removido" ? "O anfitrião tirou você da sala." : "Não deu para entrar nessa sala.";
        raiz.innerHTML = `<div class="cel cel-centro">${LOGO}<p class="cel-texto">${texto}</p><a class="cel-botao" href="./">Voltar ao início</a></div>`;
      },
      aoMudarConexao: (ok) => { conectado = ok; const s = raiz.querySelector(".cel-sala i"); if (s) s.hidden = ok; },
    });
  }
  abrir();
  const enviar = (m, cb) => conexao.enviar(m, cb);
  // Estados de envio de uma jogada: enviando, confirmada, lento, recusada, encerrado, offline.
  const MOTIVO = {
    prazo: "O tempo já tinha acabado.", fase: "O tempo já tinha acabado.", ja: "", cortada: "Essa alternativa foi cortada.",
    alvo: "Escolha outro jogador.", offline: "Sem conexão: a jogada não chegou.", anfitriao: "Só o anfitrião pode fazer isso.",
  };
  function jogada(m, desfazer) {
    const meu = L;
    meu.envio = conexao.online() ? "enviando" : "offline";
    enviar(m, (ok, motivo) => {
      if (L !== meu) return; // a fase já mudou
      if (ok === true || motivo === "ja") meu.envio = "confirmada";
      else if (ok === null) meu.envio = "lento";
      else {
        meu.envio = motivo === "prazo" || motivo === "fase" ? "encerrado" : motivo === "offline" ? "offline" : "recusada";
        if (desfazer) desfazer();
        const t = MOTIVO[motivo] === undefined ? (motivo && motivo.length > 12 ? motivo : "Não deu certo. Tente de novo.") : MOTIVO[motivo];
        if (t) aviso(t);
      }
      desenhar();
    });
  }
  const SELO = {
    enviando: "Enviando…", confirmada: "✓ Recebida pela sala", lento: "Conexão lenta, tentando de novo…",
    recusada: "Não foi aceita", encerrado: "Prazo encerrado", offline: "Sem conexão",
  };
  const selo = () => (L.envio ? `<p class="cel-envio envio-${L.envio}" role="status">${SELO[L.envio]}</p>` : "");
  const semTV = () => !!(e && e.semTV);
  const souAnfitriao = () => !!(e && e.anfitriao === id);

  function aviso(msg) {
    const el = raiz.querySelector("#c-aviso");
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(el._t);
    el._t = setTimeout(() => { el.hidden = true; }, 3500);
  }

  setInterval(() => {
    if (!e) return;
    atualizarRelogios(raiz, e.prazo ? Math.max(0, e.prazo - conexao.agora()) : null);
  }, 100);

  // ---------- Botão Voltar do celular: volta uma tela dentro do jogo ----------
  history.pushState({ qss: "marcador" }, "", location.href);
  addEventListener("popstate", () => {
    history.pushState({ qss: "marcador" }, "", location.href);
    const aberta = raiz.querySelector(".dialogo-fundo, .cel-folha-fundo, .cel-menu:not([hidden])");
    if (aberta) {
      if (aberta.classList.contains("cel-menu")) aberta.hidden = true;
      else if (aberta.querySelector('[data-a="guardar"]')) { L.carta = null; desenhar(); }
      else aberta.remove();
      return;
    }
    sair();
  });

  async function sair() {
    const emJogo = e && e.fase !== "lobby" && e.jogadores.some((j) => j.id === id);
    const ok = await confirmar(raiz.firstElementChild || raiz, {
      titulo: "Sair da sala?",
      texto: emJogo ? "Um robô assume o seu personagem até o fim da partida." : "Você pode entrar de novo pelo código.",
      sim: "Sair",
    });
    if (!ok) return;
    enviar({ t: "sair" });
    setTimeout(() => { location.href = "./"; }, 150);
  }

  // ---------- Cliques ----------
  raiz.addEventListener("click", async (ev) => {
    const b = ev.target.closest("[data-a]");
    if (!b || b.disabled) return;
    if (semTV()) liberarSom();
    const a = b.dataset.a;
    const v = b.dataset.v;
    if (a === "escolher") { escolha = v; desenhar(); }
    else if (a === "entrar") {
      const campo = raiz.querySelector("#nome");
      const n = campo ? campo.value.trim() : "";
      if (!n || !escolha) return;
      nome = n;
      try { localStorage.setItem("qss_nome", n); } catch (err) { /* ok */ }
      enviar({ t: "entrar", nome: n, personagem: escolha });
    } else if (a === "trocar") enviar({ t: "trocar", personagem: v });
    else if (a === "porta") { L.voto = Number(v); jogada({ t: "votar_porta", porta: L.voto }); desenhar(); }
    else if (a === "carta") { L.carta = L.carta === v ? null : v; desenhar(); }
    else if (a === "guardar") { L.carta = null; desenhar(); }
    else if (a === "alvo" || a === "usar") {
      const carta = L.carta;
      jogada({ t: "usar_carta", carta: carta, alvo: v || undefined }, () => { L.jogada = null; });
      L.jogada = { carta: carta, alvo: v || null };
      L.carta = null;
      desenhar();
    } else if (a === "responder") { if (L.resposta !== undefined && L.resposta !== null) return; L.resposta = Number(v); jogada({ t: "responder", opcao: L.resposta }, () => { if (L.envio === "recusada") L.resposta = null; }); desenhar(); }
    else if (a === "item") {
      const i = Number(v);
      L.ordem = L.ordem.indexOf(i) >= 0 ? L.ordem.filter((x) => x !== i) : L.ordem.concat([i]);
      desenhar();
    } else if (a === "limpar") { L.ordem = []; desenhar(); }
    else if (a === "enviar-ordem") { if (L.ordem.length === 4) { jogada({ t: "desafio", ordem: L.ordem }, () => { if (L.envio === "recusada") L.enviado = false; }); L.enviado = true; desenhar(); } }
    else if (a === "pir") { if (L.pir !== undefined) return; L.pir = Number(v); jogada({ t: "piramide", opcao: L.pir }); desenhar(); }
    // Anfitrião
    else if (a === "cmd") enviar({ t: "comando", acao: v, alvo: b.dataset.alvo });
    else if (a === "opcao") enviar({ t: "opcao", chave: v, valor: b.getAttribute("aria-pressed") !== "true" });
    else if (a === "convidar") convidar();
    // Menu
    else if (a === "menu") abrirMenu();
  });
  raiz.addEventListener("input", (ev) => {
    if (ev.target.id === "nome") { nome = ev.target.value; atualizarBotaoEntrar(); }
  });

  async function convidar() {
    const url = location.origin + location.pathname + "?sala=" + codigo;
    const texto = "Bora jogar Quem Sabe, Sobe! Entre na sala " + codigo + ":";
    try {
      if (navigator.share) { await navigator.share({ title: "Quem Sabe, Sobe!", text: texto, url: url }); return; }
    } catch (err) { if (err && err.name === "AbortError") return; }
    try { await navigator.clipboard.writeText(texto + " " + url); aviso("Convite copiado! Cole no grupo."); }
    catch (err) { aviso(url); }
  }

  // ---------- Menu ----------
  function abrirMenu() {
    let m = raiz.querySelector(".cel-menu");
    if (!m) { m = document.createElement("div"); m.className = "cel-menu"; raiz.firstElementChild.appendChild(m); }
    const host = souAnfitriao();
    const emJogo = e && e.fase !== "lobby";
    m.innerHTML = `<div class="cel-menu-caixa" role="dialog" aria-label="Menu">
      <button data-m="como">📖 Como jogar</button>
      ${semTV() ? `<button data-m="som">${estaMudo() ? "🔇 Ligar o som" : "🔊 Desligar o som"}</button>` : ""}
      ${host && emJogo && e.prazo ? `<button data-m="pular">⏭ Pular esta etapa</button>` : ""}
      ${host && emJogo ? `<button data-m="encerrar">⏹ Encerrar partida</button>` : ""}
      <button data-m="sair">🚪 Sair da sala</button>
      <a href="./">🏠 Início</a>
      <a href="../">🎮 Mais jogos</a>
      <button data-m="fechar" class="fechar">Fechar</button></div>`;
    m.hidden = false;
    m.onclick = async (ev) => {
      if (ev.target === m) { m.hidden = true; return; }
      const b = ev.target.closest("[data-m], a");
      if (!b) return;
      if (b.tagName === "A") {
        if (e && e.fase !== "lobby") { ev.preventDefault(); m.hidden = true; sair(); }
        return;
      }
      const a = b.dataset.m;
      m.hidden = true;
      if (a === "como") folhaInfo(raiz.firstElementChild, COMO_JOGAR);
      if (a === "som") { liberarSom(); alternarMudo(); }
      if (a === "pular") enviar({ t: "comando", acao: "pular" });
      if (a === "encerrar" && await confirmar(raiz.firstElementChild, { titulo: "Encerrar a partida?", texto: "Todo mundo volta para o lobby com os pontos zerados.", sim: "Encerrar" })) enviar({ t: "comando", acao: "encerrar" });
      if (a === "sair") sair();
    };
  }

  // ---------- Desenho ----------
  function desenhar() {
    if (!e) return;
    const eu = e.jogadores.find((j) => j.id === id);
    if (!eu) return desenharEntrada();

    const chave = e.fase + "-" + e.perguntaN + "-" + (e.piramide ? e.piramide.n : 0);
    if (chave !== chaveFase) {
      chaveFase = chave;
      const vv = voce || {};
      L = {
        ordem: vv.ordem ? vv.ordem.slice() : [], enviado: !!vv.ordem,
        resposta: vv.resposta == null ? null : vv.resposta,
        voto: vv.voto == null ? undefined : vv.voto,
        jogada: vv.jogada || null,
        pir: vv.pir == null ? undefined : vv.pir,
      };
      vibrar(e, eu);
      if (semTV()) sonsSemTV(e, eu);
    }
    if (!raiz.querySelector("#c-corpo")) {
      raiz.innerHTML = `<div class="cel" id="cel"><header class="cel-topo" id="c-topo"></header>
        <div class="cel-tempo" id="c-tempo" hidden><i></i></div><main class="cel-corpo" id="c-corpo"></main><div class="cel-aviso" id="c-aviso" hidden></div></div>`;
    }
    const cel = raiz.querySelector("#cel");
    cel.className = "cel fase-" + e.fase + (semTV() ? " sem-tv" : "");
    cel.style.setProperty("--cor", COR_PERSONAGEM[eu.personagem]);
    const info = semTV() && e.perguntaN && e.fase !== "lobby" && e.fase !== "podio"
      ? (e.fase.indexOf("piramide") === 0 ? "Pirâmide" : "R" + e.rodada + " · " + e.perguntaN + "/" + e.totalPerguntas) : "";
    por(raiz.querySelector("#c-topo"), `<div class="cel-eu"><span class="cel-rosto">${boneco(eu.personagem, { tamanho: 64 })}</span>
      <div><b>${souAnfitriao() ? "👑 " : ""}${esc(eu.nome)}</b><small>${milhar(eu.pontos)} pts${info ? " · " + info : ""}</small></div></div>
      <div class="cel-topo-dir"><div class="cel-sala">${esc(codigo)}<i title="reconectando" ${conectado ? "hidden" : ""}>●</i></div>
      <button class="cel-menu-botao" data-a="menu" aria-label="Menu" aria-haspopup="dialog">☰</button></div>`);
    const total = { portas: TEMPO.portas, resposta: e.opcoes.tempoLongo ? TEMPO.respostaLonga : TEMPO.resposta, desafio: TEMPO.desafio, piramide: TEMPO.piramide }[e.fase] || 0;
    const tempo = raiz.querySelector("#c-tempo");
    tempo.hidden = !(e.prazo && total);
    if (total) tempo.firstElementChild.dataset.barra = total; else delete tempo.firstElementChild.dataset.barra;

    const corpo = raiz.querySelector("#c-corpo");
    por(corpo, tela(eu));
    if (e.fase === "resposta" && L.resposta === null) ligarSabotagens(corpo, eu.sabotagens, e.pergunta.opcoes);
    if (e.fase === "lobby" && semTV()) desenharQR(qrcode, corpo.querySelector(".cel-qr"), location.origin + location.pathname + "?sala=" + codigo);
    const cv = corpo.querySelector("canvas.confete");
    if (cv && !cv._ligado) { cv._ligado = true; if (pararConfete) pararConfete(); pararConfete = confete(cv, 90); }
  }

  function desenharEntrada() {
    if (e.fase !== "lobby") {
      if (!raiz.querySelector(".ja-comecou")) raiz.innerHTML = `<div class="cel cel-centro ja-comecou">${LOGO}<p class="cel-texto">A partida já começou. ${e.semTV ? "Espere" : "Assista na TV e entre"} na próxima!</p><a class="cel-botao" href="./">Voltar ao início</a></div>`;
      return;
    }
    if (!raiz.querySelector("#nome")) {
      raiz.innerHTML = `<div class="cel cel-entrar">
        <h1 class="cel-logo pequeno">Quem Sabe, Sobe!</h1>
        <p class="cel-texto pequeno centro">Sala <b>${esc(codigo)}</b>${e.semTV ? " · sem TV" : ""}</p>
        <label class="cel-rotulo" for="nome">Seu nome</label>
        <input id="nome" class="cel-input" maxlength="14" placeholder="Como te chamam?" autocomplete="nickname" value="${esc(nome)}">
        <p class="cel-rotulo">Escolha seu personagem</p>
        <div class="cel-elenco" id="elenco"></div>
        <div class="cel-fixo"><button class="cel-botao" data-a="entrar" id="b-entrar"></button></div>
        <div class="cel-aviso" id="c-aviso" hidden></div></div>`;
    }
    const ocupados = {};
    e.jogadores.forEach((j) => { ocupados[j.personagem] = true; });
    if (escolha && ocupados[escolha]) escolha = null;
    por(raiz.querySelector("#elenco"), PERSONAGENS.map((p) => `<button class="cel-personagem${escolha === p ? " escolhido" : ""}" data-a="escolher" data-v="${p}" style="--cor:${COR_PERSONAGEM[p]}" ${ocupados[p] ? "disabled" : ""}>
      ${boneco(p, { tamanho: 118, pose: escolha === p ? "comemorando" : "parado" })}<span>${NOMES_PERSONAGEM[p]}</span>${ocupados[p] ? "<em>ocupado</em>" : ""}</button>`).join(""));
    atualizarBotaoEntrar();
  }

  function atualizarBotaoEntrar() {
    const b = raiz.querySelector("#b-entrar");
    if (!b || !e) return;
    const cheia = e.jogadores.length >= 6;
    const campo = raiz.querySelector("#nome");
    const n = (campo ? campo.value : "").trim();
    b.disabled = cheia || !n || !escolha;
    b.textContent = cheia ? "Sala cheia" : !n ? "Digite seu nome" : !escolha ? "Escolha um personagem" : "Entrar no palco!";
  }

  function mensagem(p, pose, titulo, texto, classe, extra) {
    return `<div class="cel-msg ${classe || ""}">${boneco(p, { pose: pose, tamanho: semTV() ? 150 : 210 })}<h2>${esc(titulo)}</h2><p>${esc(texto)}</p>${extra || ""}</div>`;
  }

  function nomeDe(idj) {
    const j = e.jogadores.find((x) => x.id === idj);
    return j ? j.nome : "";
  }

  // ---------- Uma tela por fase ----------
  function tela(eu) {
    const p = eu.personagem;
    const sem = semTV();
    switch (e.fase) {
      case "lobby": return telaLobby(eu);
      case "intro":
        if (sem) return `<div class="cel-msg">${boneco("clovis", { pose: "parado", tamanho: 170, falando: true })}<h2>Boa noite, auditório!</h2>
          <ol class="regras curtas">${FALAS.tutorial.map((t) => `<li>${esc(t)}</li>`).join("")}</ol></div>`;
        return mensagem(p, "correndo", "Prepare-se!", "O programa vai começar. Olho na TV!");
      case "portas": return telaPortas(eu);
      case "leitura": {
        const q = e.pergunta;
        const sofridas = e.ataques.filter((a) => a.para === eu.id);
        return `<div class="cel-leitura"><p class="cel-cat">${q ? q.icone : ""} ${esc(q ? q.categoria : "")}${q && q.dobro ? "<b> · vale o dobro</b>" : ""}</p>
          <h2>${esc(q ? q.texto : "")}</h2>
          ${sofridas.length ? `<p class="cel-alerta">${sofridas.map((a) => esc(nomeDe(a.de)) + " jogou " + CARTA_INFO[a.carta].icone + " " + CARTA_INFO[a.carta].nome + " em você!").join("<br>")}</p>` : ""}
          ${sem && q ? `<div class="cel-opcoes-previa">${q.opcoes.map((o, i) => `<span style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}"><b>${OPCOES[i].letra}</b> ${esc(o)}</span>`).join("")}</div>` : ""}
          <p class="cel-texto">${sem ? "Leia com calma: os botões já vão aparecer…" : "As respostas já vão aparecer…"}</p></div>`;
      }
      case "resposta": return telaResposta(eu);
      case "revelacao": return telaRevelacao(eu);
      case "placar": {
        const ordem = e.jogadores.slice().sort((a, b) => b.pontos - a.pontos);
        const pos = ordem.findIndex((j) => j.id === eu.id) + 1;
        if (sem) return `<div class="cel-painel"><h2>Placar da rodada ${e.rodada}</h2>${listaPlacar(ordem, (j) => milhar(j.pontos) + " pts")}</div>`;
        return mensagem(p, pos === 1 ? "comemorando" : "parado", pos + "º lugar", milhar(eu.pontos) + " pontos");
      }
      case "desafio": return telaDesafio(eu);
      case "desafio_rev": {
        const r = e.desafioRev && e.desafioRev.resultados[eu.id];
        const a = r ? r.acertos : 0;
        if (sem) {
          const d = e.desafio, rev = e.desafioRev;
          return `<div class="cel-painel"><h2>${a} de 4 no lugar · +${milhar(r ? r.ganho : 0)}</h2>
            <ol class="cel-ordem-certa">${rev.ordem.map((i) => `<li><span>${esc(d.itens[i])}</span><em>${esc(rev.valores[i])}</em></li>`).join("")}</ol>
            ${listaPlacar(e.jogadores.slice().sort((x, y) => y.pontos - x.pontos), (j) => "+" + milhar((rev.resultados[j.id] || {}).ganho || 0))}</div>`;
        }
        return mensagem(p, a >= 3 ? "comemorando" : "parado", a + " de 4 no lugar", "+" + milhar(r ? r.ganho : 0) + " pontos", a >= 3 ? "bom" : "");
      }
      case "piramide_intro":
        if (sem) return `<div class="cel-painel"><h2>A Pirâmide!</h2><p class="cel-texto pequeno">Acertou, sobe um degrau. O mais rápido sobe dois. Quem chegar ao 10 vence!</p>${listaPiramide()}</div>`;
        return mensagem(p, "parado", "A Pirâmide!", eu.degrau ? "Você sai do degrau " + eu.degrau + ". Responda rápido para subir!" : "Você sai do chão. Responda rápido para subir!");
      case "piramide": {
        const pr = e.piramide;
        return `<div class="cel-piramide"><p class="cel-cat">Degrau ${eu.degrau} de ${DEGRAUS}</p><h2>${esc(pr.texto)}</h2>
          <div class="cel-duas">${pr.opcoes.map((o, i) => `<button class="cel-opcao grande${L.pir === i ? " escolhida" : ""}" data-a="pir" data-v="${i}" ${L.pir !== undefined ? "disabled" : ""} style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}">
            <span class="letra">${OPCOES[i].letra}</span><span>${esc(o)}</span></button>`).join("")}</div>
          ${L.pir !== undefined ? selo() : ""}</div>`;
      }
      case "piramide_rev": {
        const pr = e.piramide;
        const certo = pr && pr.correta !== undefined && pr.respostas && pr.respostas[eu.id] === pr.correta;
        if (sem) return `<div class="cel-painel"><h2 class="${certo ? "bom" : "ruim"}">${certo ? "Subiu!" : "Ficou parado"}</h2>
          <p class="cel-texto pequeno">Certa: <b>${esc(pr.opcoes[pr.correta])}</b></p>${listaPiramide()}</div>`;
        return mensagem(p, certo ? "comemorando" : "sabotado", certo ? "Subiu!" : "Ficou parado", "Degrau " + eu.degrau + " de " + DEGRAUS, certo ? "bom" : "ruim");
      }
      case "podio": {
        const r = ranking(e.jogadores);
        const pos = r.findIndex((j) => j.id === eu.id) + 1;
        const botoes = souAnfitriao() ? `<button class="cel-botao" data-a="cmd" data-v="reiniciar">Jogar de novo</button>` : `<p class="cel-texto pequeno">O 👑 anfitrião pode começar outra partida.</p>`;
        if (sem) return `<div class="cel-painel podio-cel"><canvas class="confete"></canvas>${boneco(r[0].personagem, { pose: "comemorando", tamanho: 170 })}
          <h2>${esc(r[0].nome)} venceu!</h2>${listaPlacar(r, (j) => (j.degrau >= DEGRAUS ? "topo" : "degrau " + j.degrau) + " · " + milhar(j.pontos) + " pts")}${botoes}</div>`;
        return mensagem(p, pos === 1 ? "comemorando" : "parado", pos === 1 ? "Você venceu!" : pos + "º lugar", pos === 1 ? "Quem sabe, sobe!" : (r[0] ? r[0].nome : "") + " levou essa. Revanche?", pos === 1 ? "bom" : "", botoes);
      }
    }
    return "";
  }

  function listaPlacar(ordem, valor) {
    return `<ol class="cel-placar">${ordem.map((j, i) => `<li class="${j.id === id ? "eu" : ""}" style="--c:${COR_PERSONAGEM[j.personagem]}">
      <b>${i + 1}º</b><span class="mini">${boneco(j.personagem, { tamanho: 44 })}</span><span class="n">${esc(j.nome)}${j.robo ? " 🤖" : ""}</span><em>${valor(j)}</em></li>`).join("")}</ol>`;
  }

  function listaPiramide() {
    const ordem = ranking(e.jogadores);
    return `<ol class="cel-placar piramide-lista">${ordem.map((j) => `<li class="${j.id === id ? "eu" : ""}" style="--c:${COR_PERSONAGEM[j.personagem]}">
      <span class="mini">${boneco(j.personagem, { tamanho: 44 })}</span><span class="n">${esc(j.nome)}</span>
      <span class="degraus">${Array.from({ length: DEGRAUS }, (_, k) => `<i class="${k < j.degrau ? "on" : ""}"></i>`).join("")}</span><em>${j.degrau}</em></li>`).join("")}</ol>`;
  }

  function telaLobby(eu) {
    const ocupados = {};
    e.jogadores.forEach((j) => { ocupados[j.personagem] = true; });
    const host = souAnfitriao();
    const sem = semTV();
    const opcao = (chave, rotulo) => `<button class="cel-chave" data-a="opcao" data-v="${chave}" aria-pressed="${!!e.opcoes[chave]}" ${host ? "" : "disabled"}><i>${e.opcoes[chave] ? "✓" : ""}</i>${rotulo}</button>`;
    const jogadores = e.jogadores.map((j) => `<li style="--c:${COR_PERSONAGEM[j.personagem]}"><span class="mini">${boneco(j.personagem, { tamanho: 44 })}</span>
      <span class="n">${j.id === e.anfitriao ? "👑 " : ""}${esc(j.nome)}${j.robo ? " 🤖" : ""}${j.id === id ? " (você)" : ""}</span>
      ${host && j.id !== id ? `<button class="cel-tirar" data-a="cmd" data-v="remover" data-alvo="${esc(j.id)}" aria-label="Tirar ${esc(j.nome)}">✕</button>` : ""}</li>`).join("");
    return `<div class="cel-lobby">
      ${sem ? `<div class="cel-convite"><div class="cel-qr" aria-label="QR code para entrar"></div><div><p>Chame a turma pelo código</p><b class="cel-codigo-grande">${esc(codigo)}</b>
        <button class="cel-botao terciario pequeno" data-a="convidar">Enviar convite</button></div></div>`
        : `<div class="cel-msg compacta">${boneco(eu.personagem, { pose: "comemorando", tamanho: 150 })}<h2>Você é ${NOMES_PERSONAGEM[eu.personagem]}!</h2>
          <p>${host ? "Você é o 👑 anfitrião: comece a partida por aqui quando todos entrarem." : "Quando todo mundo entrar, o 👑 anfitrião começa a partida."}</p></div>`}
      <p class="cel-rotulo">Jogadores (${e.jogadores.length} de 6)</p>
      <ul class="cel-placar cel-jogadores">${jogadores}</ul>
      ${host ? `<div class="cel-linha"><button class="cel-botao terciario" data-a="cmd" data-v="robo" ${e.jogadores.length >= 6 ? "disabled" : ""}>+ Robô</button>
        <button class="cel-botao" data-a="cmd" data-v="comecar">Começar</button></div>` : ""}
      <p class="cel-rotulo">Opções${host ? "" : " (o anfitrião escolhe)"}</p>
      <div class="cel-chaves">${opcao("tempoLongo", "Tempo estendido (25 s)")}${opcao("sabotagens", "Cartas de sabotagem")}${sem ? "" : opcao("voz", "Ler as perguntas na TV")}</div>
      <p class="cel-rotulo">Trocar de personagem</p>
      <div class="cel-troca">${PERSONAGENS.filter((x) => !ocupados[x]).map((x) => `<button data-a="trocar" data-v="${x}" style="--cor:${COR_PERSONAGEM[x]}" aria-label="${NOMES_PERSONAGEM[x]}">${boneco(x, { tamanho: 70 })}</button>`).join("") || `<span class="cel-texto pequeno">Todos os personagens já foram escolhidos.</span>`}</div>
    </div>`;
  }

  function telaPortas(eu) {
    const cartas = (voce && voce.cartas) || [];
    const outros = e.jogadores.filter((j) => j.id !== eu.id);
    const portas = (e.portas || []).map((pt, i) => `<button class="cel-porta${L.voto === i ? " votada" : ""}${pt.surpresa ? " surpresa" : ""}" data-a="porta" data-v="${i}">
      <span>${pt.icone}</span><b>${esc(pt.nome)}</b>${L.voto === i ? "<i>seu voto" + (L.envio === "confirmada" ? " ✓" : "") + "</i>" : ""}${semTV() && pt.votos.length ? `<small>${pt.votos.length} voto${pt.votos.length > 1 ? "s" : ""}</small>` : ""}</button>`).join("");
    let mao = "";
    if (e.opcoes.sabotagens) {
      if (L.jogada) {
        const alvo = L.jogada.alvo ? nomeDe(L.jogada.alvo) : "";
        mao = `<p class="cel-jogada">🃏 ${CARTA_INFO[L.jogada.carta].nome}${alvo ? " em " + esc(alvo) : " ativado"}!</p>`;
      } else if (!cartas.length) mao = `<p class="cel-texto pequeno">Sem cartas agora. Você ganha uma nova a cada rodada.</p>`;
      else mao = `${voce && voce.bonus ? `<p class="cel-bonus">🎁 Carta extra por estar em último!</p>` : ""}<div class="cel-cartas">${cartas.map((c) => `<button class="cel-carta carta-${c}${L.carta === c ? " ativa" : ""}" data-a="carta" data-v="${c}"><span>${CARTA_INFO[c].icone}</span><b>${CARTA_INFO[c].nome}</b></button>`).join("")}</div>`;
    }
    let folha = "";
    if (L.carta && !L.jogada) {
      const info = CARTA_INFO[L.carta];
      folha = `<div class="cel-folha-fundo"><div class="cel-folha" role="dialog"><p><b>${info.icone} ${info.nome}:</b> ${info.desc}</p>
        ${info.alvo
          ? `<p class="cel-rotulo">Em quem?</p><div class="cel-alvos">${outros.map((j) => `<button data-a="alvo" data-v="${esc(j.id)}" style="--cor:${COR_PERSONAGEM[j.personagem]}">${boneco(j.personagem, { tamanho: 60 })}<span>${esc(j.nome)}</span></button>`).join("")}</div>`
          : `<button class="cel-botao" data-a="usar">Usar na próxima pergunta</button>`}
        <button class="cel-link" data-a="guardar">Guardar para depois</button></div></div>`;
    }
    return `<div class="cel-portas"><h2>Escolha a porta</h2><div class="cel-portas-grade">${portas}</div>${e.opcoes.sabotagens ? "<h3>Suas cartas</h3>" : ""}${mao}${folha}</div>`;
  }

  function telaResposta(eu) {
    const q = e.pergunta;
    if (L.resposta !== null && L.resposta !== undefined) {
      const o = OPCOES[L.resposta];
      return `<div class="cel-msg"><div class="cel-enviada" style="background:${o.cor};color:${o.texto}"><b>${o.letra}</b> ${esc(q.opcoes[L.resposta])}</div>
        <h2>${L.envio === "confirmada" ? "Resposta confirmada!" : L.envio === "encerrado" ? "Não deu tempo!" : "Resposta escolhida"}</h2>${selo()}<p>${semTV() ? "Esperando os outros…" : "Agora é torcer. Olho na TV."}</p></div>`;
    }
    const elim = (voce && voce.eliminadas) || [];
    return `<div class="cel-resposta"><p class="cel-pergunta${semTV() ? " grande" : ""}">${esc(q.texto)}</p><div class="cel-opcoes-area"><div class="cel-opcoes">
      ${q.opcoes.map((o, i) => `<button class="cel-opcao" data-a="responder" data-v="${i}" ${elim.indexOf(i) >= 0 ? "disabled" : ""} style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}">
        <span class="letra">${OPCOES[i].letra}</span><span class="txt">${elim.indexOf(i) >= 0 ? "✂️ cortada" : esc(o)}</span></button>`).join("")}
      </div></div></div>`;
  }

  function telaRevelacao(eu) {
    const r = e.revelacao && e.revelacao.respostas[eu.id];
    const q = e.pergunta;
    const certa = q && e.revelacao ? q.opcoes[e.revelacao.correta] : "";
    const acertou = r && r.ganho > 0;
    if (!semTV()) {
      if (acertou) return mensagem(eu.personagem, "comemorando", "Acertou!", "+" + milhar(r.ganho) + " pontos", "bom");
      return mensagem(eu.personagem, "sabotado", r && r.opcao === null ? "Não deu tempo!" : "Errou!", "A certa era: " + certa, "ruim");
    }
    const rev = e.revelacao;
    return `<div class="cel-painel"><h2 class="${acertou ? "bom" : "ruim"}">${acertou ? "Acertou! +" + milhar(r.ganho) : r && r.opcao === null ? "Não deu tempo!" : "Errou!"}</h2>
      <p class="cel-pergunta">${esc(q.texto)}</p>
      <div class="cel-opcoes-rev">${q.opcoes.map((o, i) => {
        const quem = e.jogadores.filter((j) => rev.respostas[j.id] && rev.respostas[j.id].opcao === i);
        return `<div class="${rev.correta === i ? "certa" : "errada"}" style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}"><b>${OPCOES[i].letra}</b><span>${esc(o)}</span>
          <small>${quem.map((j) => `<i style="background:${COR_PERSONAGEM[j.personagem]}">${esc(j.nome[0])}</i>`).join("")}</small></div>`;
      }).join("")}</div>
      ${listaPlacar(e.jogadores.slice().sort((a, b) => b.pontos - a.pontos), (j) => { const g = rev.respostas[j.id] ? rev.respostas[j.id].ganho : 0; return "+" + milhar(g) + " · " + milhar(j.pontos); })}</div>`;
  }

  function telaDesafio(eu) {
    const d = e.desafio;
    if (L.enviado) return mensagem(eu.personagem, "parado", L.envio === "confirmada" ? "Ordem confirmada!" : "Ordem escolhida", "Vamos ver quem acertou…", "", selo());
    return `<div class="cel-desafio"><p class="cel-selo">⚡ Desafio</p><h2>${esc(d.enunciado)}</h2>
      <p class="cel-texto pequeno">Toque na ordem: primeiro o ${esc(d.rotulos[0])}, por último o ${esc(d.rotulos[1])}.</p>
      <div class="cel-itens">${d.itens.map((it, i) => { const pos = L.ordem.indexOf(i); return `<button class="cel-item${pos >= 0 ? " marcado" : ""}" data-a="item" data-v="${i}"><b>${pos >= 0 ? pos + 1 : ""}</b><span>${esc(it)}</span></button>`; }).join("")}</div>
      <div class="cel-linha"><button class="cel-link" data-a="limpar" ${L.ordem.length ? "" : "disabled"}>Limpar</button>
      <button class="cel-botao" data-a="enviar-ordem" ${L.ordem.length === 4 ? "" : "disabled"}>Enviar ordem</button></div></div>`;
  }
}

function vibrar(e, eu) {
  if (!navigator.vibrate) return;
  try {
    if (e.fase === "leitura" && eu.sabotagens.length) navigator.vibrate([80, 60, 80, 60, 200]);
    if (e.fase === "revelacao") navigator.vibrate(((e.revelacao && e.revelacao.respostas[eu.id]) || {}).ganho > 0 ? 120 : [60, 40, 60]);
  } catch (err) { /* ok */ }
}

/** Sem TV, o próprio celular toca os efeitos (o botão fica no Menu). */
function sonsSemTV(e, eu) {
  const f = e.fase;
  if (f === "intro") som.vinheta();
  if (f === "leitura") { som.porta(); if (eu.sabotagens.length) setTimeout(som.splat, 600); }
  if (f === "revelacao") (((e.revelacao && e.revelacao.respostas[eu.id]) || {}).ganho > 0 ? som.certo : som.errado)();
  if (f === "placar" || f === "desafio_rev") som.moedas();
  if (f === "piramide_rev") som.sobe();
  if (f === "podio") som.fanfarra();
}

// ---------------- Sabotagens (efeitos na tela de resposta) ----------------
function ligarSabotagens(corpo, cartas, textos) {
  const area = corpo.querySelector(".cel-opcoes-area");
  if (!area || area._ligada) return;
  area._ligada = true;
  const timers = [];
  const vigia = setInterval(() => { if (!area.isConnected) { timers.forEach(clearInterval); clearInterval(vigia); } }, 500);

  if (cartas.indexOf("bombinhas") >= 0) {
    const botoes = Array.from(area.querySelectorAll(".cel-opcao"));
    timers.push(setInterval(() => {
      const ordem = [0, 1, 2, 3].sort(() => Math.random() - 0.5);
      botoes.forEach((b, i) => { b.style.order = ordem[i]; b.classList.remove("pulando"); void b.offsetWidth; b.classList.add("pulando"); });
    }, 1800));
  }
  if (cartas.indexOf("traca") >= 0) {
    const spans = Array.from(area.querySelectorAll(".cel-opcao .txt"));
    const comidas = textos.map(() => ({}));
    timers.push(setInterval(() => {
      spans.forEach((sp, i) => {
        if (sp.closest("button").disabled) return;
        const t = textos[i].split("");
        const letras = t.map((c, k) => (/\S/.test(c) && !comidas[i][k] ? k : -1)).filter((k) => k >= 0);
        if (letras.length <= Math.ceil(textos[i].replace(/\s/g, "").length * 0.45)) return;
        comidas[i][letras[Math.floor(Math.random() * letras.length)]] = true;
        sp.textContent = t.map((c, k) => (comidas[i][k] ? "·" : c)).join("");
      });
    }, 550));
    const tr = document.createElement("div");
    tr.className = "sab-tracas";
    tr.setAttribute("aria-hidden", "true");
    tr.innerHTML = [0, 1, 2].map((i) => `<span style="animation-delay:${i * 1.1}s;top:${15 + i * 28}%">🦋</span>`).join("");
    area.appendChild(tr);
  }
  if (cartas.indexOf("gelo") >= 0) gelo(area);
  if (cartas.indexOf("gosma") >= 0) gosma(area);
}

const RACHADURAS = [
  "M50,50 L30,20 L22,5 M30,20 L12,24", "M50,50 L78,30 L95,22 M78,30 L84,8", "M50,50 L70,74 L88,96 M70,74 L94,70",
  "M50,50 L28,70 L8,90 M28,70 L6,62", "M50,50 L52,20 L46,2 M50,50 L54,82 L50,99", "M50,50 L14,46 L2,40 M50,50 L86,52 L99,58",
];

/** Gelo por cima dos botões: 6 toques para quebrar. */
function gelo(area) {
  const NECESSARIOS = 6;
  let toques = 0;
  const b = document.createElement("button");
  b.className = "sab-gelo";
  b.setAttribute("aria-label", "Quebrar o gelo");
  const desenhar = () => {
    b.innerHTML = `<svg viewBox="0 0 100 100" preserveAspectRatio="none">${RACHADURAS.slice(0, toques).map((d) => `<path d="${d}"/>`).join("")}</svg>
      <span class="sab-dica">🧊 Congelou! Toque ${Math.max(0, NECESSARIOS - toques)}x para quebrar</span>`;
  };
  desenhar();
  b.addEventListener("click", (ev) => {
    ev.stopPropagation();
    toques++;
    b.classList.remove("treme", "treme2"); void b.offsetWidth;
    b.classList.add(toques % 2 ? "treme" : "treme2");
    desenhar();
    if (toques >= NECESSARIOS) { b.classList.add("quebrando"); setTimeout(() => b.remove(), 420); }
  });
  area.appendChild(b);
}

/** Meleca verde que só sai raspando com o dedo. */
function gosma(area) {
  const caixa = document.createElement("div");
  caixa.className = "sab-gosma";
  caixa.innerHTML = `<canvas></canvas><p class="sab-dica">🟢 Gosma! Raspe com o dedo</p>`;
  area.appendChild(caixa);
  const cv = caixa.querySelector("canvas");
  const w = (cv.width = cv.offsetWidth);
  const h = (cv.height = cv.offsetHeight);
  const g = cv.getContext("2d", { willReadFrequently: true });
  const grad = g.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, "#7be35f");
  grad.addColorStop(1, "#2f9e2a");
  g.fillStyle = grad;
  g.fillRect(0, 0, w, h * 0.9);
  for (let x = 10; x < w; x += 26 + Math.random() * 30) {
    g.beginPath();
    if (g.roundRect) g.roundRect(x, 0, 14 + Math.random() * 12, h * (0.9 + Math.random() * 0.1), 12);
    else g.rect(x, 0, 18, h * 0.95);
    g.fill();
  }
  g.fillStyle = "#c8ffb0aa";
  for (let i = 0; i < 26; i++) { g.beginPath(); g.arc(Math.random() * w, Math.random() * h * 0.85, 4 + Math.random() * 12, 0, Math.PI * 2); g.fill(); }
  g.globalCompositeOperation = "destination-out";
  let raspando = false, ultimo = null, contagem = 0;
  const raspar = (ev) => {
    const r = cv.getBoundingClientRect();
    const x = ((ev.clientX - r.left) / r.width) * w;
    const y = ((ev.clientY - r.top) / r.height) * h;
    g.lineWidth = 64;
    g.lineCap = "round";
    g.beginPath();
    g.moveTo(ultimo ? ultimo[0] : x, ultimo ? ultimo[1] : y);
    g.lineTo(x, y);
    g.stroke();
    ultimo = [x, y];
    if (++contagem % 8 === 0) {
      const d = g.getImageData(0, 0, w, h).data;
      let cheio = 0, total = 0;
      for (let i = 3; i < d.length; i += 4 * 40) { total++; if (d[i] > 40) cheio++; }
      if (cheio / total < 0.35) {
        caixa.classList.add("saindo");
        const dica = caixa.querySelector(".sab-dica");
        if (dica) dica.remove();
        setTimeout(() => caixa.remove(), 600);
      }
    }
  };
  cv.addEventListener("pointerdown", (ev) => { raspando = true; ultimo = null; cv.setPointerCapture(ev.pointerId); raspar(ev); });
  cv.addEventListener("pointermove", (ev) => { if (raspando) raspar(ev); });
  const sobe = () => { raspando = false; ultimo = null; };
  cv.addEventListener("pointerup", sobe);
  cv.addEventListener("pointercancel", sobe);
}

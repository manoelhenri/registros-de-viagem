// Celular: o controle de cada jogador. Também é a página inicial do jogo (abrir na TV ou
// entrar com o código). A tela é redesenhada por partes e só quando muda, para não apagar o
// que a pessoa está fazendo (raspando a gosma, digitando o nome, marcando a ordem).
import { boneco } from "./personagens.js";
import { esc, por, milhar, idDoAparelho, conectar, OPCOES, atualizarRelogios } from "./comum.js";
import { CARTA_INFO, COR_PERSONAGEM, NOMES_PERSONAGEM, PERSONAGENS, TEMPO, ranking } from "./regras.js";

const LOGO = `<h1 class="cel-logo">Quem Sabe,<br>Sobe!</h1>`;

// ---------------- Página inicial ----------------
export function iniciarInicio(raiz) {
  document.title = "Quem Sabe, Sobe!";
  const elenco = PERSONAGENS.map((p, i) => boneco(p, { tamanho: 96, pose: i % 2 ? "parado" : "comemorando" })).join("");
  raiz.innerHTML = `<div class="cel cel-centro inicio">
    ${LOGO}
    <p class="cel-texto">O show de perguntas da família: a TV é o palco, o celular é o controle.</p>
    <div class="inicio-elenco">${elenco}</div>
    <a class="cel-botao" href="?tv">Abrir o palco</a>
    <p class="cel-texto pequeno">Abra numa TV, computador ou tablet. Depois cada um entra pelo celular.</p>
    <p class="cel-rotulo">Já tem um código?</p>
    <form class="cel-codigo-linha" id="f-codigo">
      <input id="codigo" class="cel-codigo" maxlength="4" autocomplete="off" autocapitalize="characters" aria-label="Código da sala" placeholder="ABCD">
      <button class="cel-botao secundario" type="submit">Entrar</button>
    </form>
    <a class="inicio-mais" href="../">Mais jogos</a>
  </div>`;
  const input = raiz.querySelector("#codigo");
  input.addEventListener("input", () => { input.value = input.value.toUpperCase().replace(/[^A-Z]/g, ""); });
  raiz.querySelector("#f-codigo").addEventListener("submit", (ev) => {
    ev.preventDefault();
    if (input.value.length === 4) location.search = `?sala=${input.value}`;
    else input.focus();
  });
}

// ---------------- Jogo no celular ----------------
export function iniciarCelular(raiz, codigo) {
  document.title = `Quem Sabe, Sobe! · ${codigo}`;
  const id = idDoAparelho();
  let e = null;
  let voce = null;
  let conectado = false;
  let chaveFase = "";
  // Estado local da tela, zerado a cada fase
  let L = {};
  let nome = "";
  try { nome = localStorage.getItem("qss_nome") || ""; } catch { /* ok */ }
  let escolha = null;

  raiz.innerHTML = `<div class="cel cel-centro"><p class="cel-texto">Conectando à sala ${esc(codigo)}…</p></div>`;

  const conexao = conectar({
    codigo, papel: "jogador", id,
    aoEstado: (est, v) => { e = est; voce = v; desenhar(); },
    aoErro: (msg) => aviso(msg),
    aoRecusar: (motivo) => {
      raiz.innerHTML = `<div class="cel cel-centro">${LOGO}
        <p class="cel-texto">${motivo === "inexistente" ? `Não achei a sala ${esc(codigo)}. Confira o código na TV.` : "Não deu para entrar nessa sala."}</p>
        <a class="cel-botao" href="./">Digitar outro código</a></div>`;
    },
    aoMudarConexao: (ok) => { conectado = ok; const s = raiz.querySelector(".cel-sala i"); if (s) s.hidden = ok; },
  });
  const enviar = (m) => conexao.enviar(m);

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

  // ---------- cliques ----------
  raiz.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-a]");
    if (!b || b.disabled) return;
    const a = b.dataset.a;
    const v = b.dataset.v;
    if (a === "escolher") { escolha = v; desenhar(); }
    else if (a === "entrar") {
      const n = raiz.querySelector("#nome")?.value.trim() || "";
      if (!n || !escolha) return;
      nome = n;
      try { localStorage.setItem("qss_nome", n); } catch { /* ok */ }
      enviar({ t: "entrar", nome: n, personagem: escolha });
    } else if (a === "trocar") enviar({ t: "trocar", personagem: v });
    else if (a === "porta") { L.voto = Number(v); enviar({ t: "votar_porta", porta: L.voto }); desenhar(); }
    else if (a === "carta") { L.carta = L.carta === v ? null : v; desenhar(); }
    else if (a === "guardar") { L.carta = null; desenhar(); }
    else if (a === "alvo" || a === "usar") {
      const alvo = e.jogadores.find((j) => j.id === v);
      enviar({ t: "usar_carta", carta: L.carta, alvo: alvo?.id });
      L.jogada = alvo ? `${CARTA_INFO[L.carta].nome} em ${alvo.nome}!` : `${CARTA_INFO[L.carta].nome} ativado!`;
      L.carta = null;
      desenhar();
    } else if (a === "responder") {
      L.resposta = Number(v);
      enviar({ t: "responder", opcao: L.resposta });
      desenhar();
    } else if (a === "item") {
      const i = Number(v);
      L.ordem = L.ordem.includes(i) ? L.ordem.filter((x) => x !== i) : [...L.ordem, i];
      desenhar();
    } else if (a === "limpar") { L.ordem = []; desenhar(); }
    else if (a === "enviar-ordem") { if (L.ordem.length === 4) { enviar({ t: "desafio", ordem: L.ordem }); L.enviado = true; desenhar(); } }
    else if (a === "pir") { L.pir = Number(v); enviar({ t: "piramide", opcao: L.pir }); desenhar(); }
  });
  raiz.addEventListener("input", (ev) => {
    if (ev.target.id === "nome") { nome = ev.target.value; atualizarBotaoEntrar(); }
  });

  // ---------- desenho ----------
  function desenhar() {
    if (!e) return;
    const eu = e.jogadores.find((j) => j.id === id);
    if (!eu) return desenharEntrada();

    const chave = `${e.fase}-${e.perguntaN}-${e.piramide?.n ?? 0}`;
    if (chave !== chaveFase) {
      chaveFase = chave;
      L = { ordem: [], resposta: voce?.resposta ?? null, enviado: eu.pronto && e.fase === "desafio" };
      vibrar(e, eu);
    }
    if (!raiz.querySelector("#c-corpo")) {
      raiz.innerHTML = `<div class="cel" id="cel"><header class="cel-topo" id="c-topo"></header>
        <div class="cel-tempo" id="c-tempo" hidden><i></i></div><main class="cel-corpo" id="c-corpo"></main><div class="cel-aviso" id="c-aviso" hidden></div></div>`;
    }
    const cel = raiz.querySelector("#cel");
    cel.className = `cel fase-${e.fase}`;
    cel.style.setProperty("--cor", COR_PERSONAGEM[eu.personagem]);
    por(raiz.querySelector("#c-topo"), `<div class="cel-eu"><span class="cel-rosto">${boneco(eu.personagem, { tamanho: 64 })}</span>
      <div><b>${esc(eu.nome)}</b><small>${milhar(eu.pontos)} pts</small></div></div>
      <div class="cel-sala">${esc(codigo)}<i title="reconectando" ${conectado ? "hidden" : ""}>●</i></div>`);
    const total = { portas: TEMPO.portas, resposta: TEMPO.resposta, desafio: TEMPO.desafio, piramide: TEMPO.piramide }[e.fase] || 0;
    const tempo = raiz.querySelector("#c-tempo");
    tempo.hidden = !(e.prazo && total);
    tempo.firstElementChild.dataset.barra = total;
    if (!total) delete tempo.firstElementChild.dataset.barra;

    const corpo = raiz.querySelector("#c-corpo");
    por(corpo, tela(eu));
    if (e.fase === "resposta" && L.resposta === null) ligarSabotagens(corpo, eu.sabotagens, e.pergunta.opcoes);
  }

  function desenharEntrada() {
    if (e.fase !== "lobby") {
      if (!raiz.querySelector(".ja-comecou")) raiz.innerHTML = `<div class="cel cel-centro ja-comecou">${LOGO}<p class="cel-texto">A partida já começou. Assista na TV e entre na próxima!</p></div>`;
      return;
    }
    if (!raiz.querySelector("#nome")) {
      raiz.innerHTML = `<div class="cel cel-entrar">
        <h1 class="cel-logo pequeno">Quem Sabe, Sobe!</h1>
        <label class="cel-rotulo" for="nome">Seu nome</label>
        <input id="nome" class="cel-input" maxlength="14" placeholder="Como te chamam?" autocomplete="nickname" value="${esc(nome)}">
        <p class="cel-rotulo">Escolha seu personagem</p>
        <div class="cel-elenco" id="elenco"></div>
        <div class="cel-fixo"><button class="cel-botao" data-a="entrar" id="b-entrar"></button></div>
        <div class="cel-aviso" id="c-aviso" hidden></div></div>`;
    }
    const ocupados = new Set(e.jogadores.map((j) => j.personagem));
    if (escolha && ocupados.has(escolha)) escolha = null;
    por(raiz.querySelector("#elenco"), PERSONAGENS.map((p) => `<button class="cel-personagem${escolha === p ? " escolhido" : ""}" data-a="escolher" data-v="${p}" style="--cor:${COR_PERSONAGEM[p]}" ${ocupados.has(p) ? "disabled" : ""}>
      ${boneco(p, { tamanho: 118, pose: escolha === p ? "comemorando" : "parado" })}<span>${NOMES_PERSONAGEM[p]}</span>${ocupados.has(p) ? "<em>ocupado</em>" : ""}</button>`).join(""));
    atualizarBotaoEntrar();
  }

  function atualizarBotaoEntrar() {
    const b = raiz.querySelector("#b-entrar");
    if (!b || !e) return;
    const cheia = e.jogadores.length >= 6;
    const n = (raiz.querySelector("#nome")?.value || "").trim();
    b.disabled = cheia || !n || !escolha;
    b.textContent = cheia ? "Sala cheia" : !n ? "Digite seu nome" : !escolha ? "Escolha um personagem" : "Entrar no palco!";
  }

  function mensagem(p, pose, titulo, texto, classe = "") {
    return `<div class="cel-msg ${classe}">${boneco(p, { pose, tamanho: 210 })}<h2>${esc(titulo)}</h2><p>${esc(texto)}</p></div>`;
  }

  function tela(eu) {
    const p = eu.personagem;
    switch (e.fase) {
      case "lobby": {
        const ocupados = new Set(e.jogadores.map((j) => j.personagem));
        return `<div class="cel-msg">${boneco(p, { pose: "comemorando", tamanho: 200 })}
          <h2>Você é ${NOMES_PERSONAGEM[p]}!</h2><p>Quando todo mundo entrar, a partida começa pela TV.</p>
          <p class="cel-rotulo">Trocar de personagem</p>
          <div class="cel-troca">${PERSONAGENS.filter((x) => !ocupados.has(x)).map((x) => `<button data-a="trocar" data-v="${x}" style="--cor:${COR_PERSONAGEM[x]}" aria-label="${NOMES_PERSONAGEM[x]}">${boneco(x, { tamanho: 70 })}</button>`).join("")}</div></div>`;
      }
      case "intro": return mensagem(p, "correndo", "Prepare-se!", "O programa vai começar. Olho na TV!");
      case "portas": return telaPortas(eu);
      case "leitura": {
        const q = e.pergunta;
        return `<div class="cel-leitura"><p class="cel-cat">${q?.icone ?? ""} ${esc(q?.categoria)}${q?.dobro ? "<b> · vale o dobro</b>" : ""}</p>
          <h2>${esc(q?.texto)}</h2>
          ${eu.sabotagens.length ? `<p class="cel-alerta">Você foi sabotado! ${eu.sabotagens.map((c) => CARTA_INFO[c].icone).join(" ")}</p>` : ""}
          <p class="cel-texto">As respostas já vão aparecer…</p></div>`;
      }
      case "resposta": return telaResposta(eu);
      case "revelacao": {
        const r = e.revelacao?.respostas[eu.id];
        const certa = e.pergunta && e.revelacao ? e.pergunta.opcoes[e.revelacao.correta] : "";
        if (r && r.ganho > 0) return mensagem(p, "comemorando", "Acertou!", `+${milhar(r.ganho)} pontos`, "bom");
        return mensagem(p, "sabotado", r?.opcao === null ? "Não deu tempo!" : "Errou!", `A certa era: ${certa}`, "ruim");
      }
      case "placar": {
        const pos = e.jogadores.slice().sort((a, b) => b.pontos - a.pontos).findIndex((j) => j.id === eu.id) + 1;
        return mensagem(p, pos === 1 ? "comemorando" : "parado", `${pos}º lugar`, `${milhar(eu.pontos)} pontos`);
      }
      case "desafio": return telaDesafio(eu);
      case "desafio_rev": {
        const r = e.desafioRev?.resultados[eu.id];
        const a = r?.acertos ?? 0;
        return mensagem(p, a >= 3 ? "comemorando" : "parado", `${a} de 4 no lugar`, `+${milhar(r?.ganho ?? 0)} pontos`, a >= 3 ? "bom" : "");
      }
      case "piramide_intro":
        return mensagem(p, "parado", "A Pirâmide!", eu.degrau ? `Você sai do degrau ${eu.degrau}. Responda rápido para subir!` : "Você sai do chão. Responda rápido para subir!");
      case "piramide": {
        const pr = e.piramide;
        return `<div class="cel-piramide"><p class="cel-cat">Degrau ${eu.degrau} de 10</p><h2>${esc(pr.texto)}</h2>
          <div class="cel-duas">${pr.opcoes.map((o, i) => `<button class="cel-opcao grande${L.pir === i ? " escolhida" : ""}" data-a="pir" data-v="${i}" ${L.pir !== undefined ? "disabled" : ""} style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}">
            <span class="letra">${OPCOES[i].letra}</span><span>${esc(o)}</span></button>`).join("")}</div>
          ${L.pir !== undefined ? `<p class="cel-texto">Resposta enviada!</p>` : ""}</div>`;
      }
      case "piramide_rev": {
        const pr = e.piramide;
        const certo = pr?.correta !== undefined && pr.respostas?.[eu.id] === pr.correta;
        return mensagem(p, certo ? "comemorando" : "sabotado", certo ? "Subiu!" : "Ficou parado", `Degrau ${eu.degrau} de 10`, certo ? "bom" : "ruim");
      }
      case "podio": {
        const r = ranking(e.jogadores);
        const pos = r.findIndex((j) => j.id === eu.id) + 1;
        return mensagem(p, pos === 1 ? "comemorando" : "parado", pos === 1 ? "Você venceu!" : `${pos}º lugar`, pos === 1 ? "Quem sabe, sobe!" : `${r[0]?.nome} levou essa. Revanche?`, pos === 1 ? "bom" : "");
      }
    }
    return "";
  }

  function telaPortas(eu) {
    const cartas = voce?.cartas ?? [];
    const outros = e.jogadores.filter((j) => j.id !== eu.id);
    const portas = (e.portas ?? []).map((pt, i) => `<button class="cel-porta${L.voto === i ? " votada" : ""}${pt.surpresa ? " surpresa" : ""}" data-a="porta" data-v="${i}">
      <span>${pt.icone}</span><b>${esc(pt.nome)}</b>${L.voto === i ? "<i>seu voto</i>" : ""}</button>`).join("");
    let mao;
    if (L.jogada) mao = `<p class="cel-jogada">🃏 ${esc(L.jogada)}</p>`;
    else if (!cartas.length) mao = `<p class="cel-texto pequeno">Sem cartas agora. Você ganha uma nova a cada rodada.</p>`;
    else mao = `<div class="cel-cartas">${cartas.map((c) => `<button class="cel-carta carta-${c}${L.carta === c ? " ativa" : ""}" data-a="carta" data-v="${c}"><span>${CARTA_INFO[c].icone}</span><b>${CARTA_INFO[c].nome}</b></button>`).join("")}</div>`;
    let folha = "";
    if (L.carta && !L.jogada) {
      const info = CARTA_INFO[L.carta];
      folha = `<div class="cel-folha" role="dialog"><p><b>${info.icone} ${info.nome}:</b> ${info.desc}</p>
        ${info.alvo
          ? `<p class="cel-rotulo">Em quem?</p><div class="cel-alvos">${outros.map((j) => `<button data-a="alvo" data-v="${esc(j.id)}" style="--cor:${COR_PERSONAGEM[j.personagem]}">${boneco(j.personagem, { tamanho: 60 })}<span>${esc(j.nome)}</span></button>`).join("")}</div>`
          : `<button class="cel-botao" data-a="usar">Usar na próxima pergunta</button>`}
        <button class="cel-link" data-a="guardar">Guardar para depois</button></div>`;
    }
    return `<div class="cel-portas"><h2>Escolha a porta</h2><div class="cel-portas-grade">${portas}</div><h3>Suas cartas</h3>${mao}${folha}</div>`;
  }

  function telaResposta(eu) {
    const q = e.pergunta;
    if (L.resposta !== null && L.resposta !== undefined) {
      const o = OPCOES[L.resposta];
      return `<div class="cel-msg"><div class="cel-enviada" style="background:${o.cor};color:${o.texto}"><b>${o.letra}</b> ${esc(q.opcoes[L.resposta])}</div>
        <h2>Resposta enviada!</h2><p>Agora é torcer. Olho na TV.</p></div>`;
    }
    const elim = voce?.eliminadas ?? [];
    return `<div class="cel-resposta"><p class="cel-pergunta">${esc(q.texto)}</p><div class="cel-opcoes-area"><div class="cel-opcoes">
      ${q.opcoes.map((o, i) => `<button class="cel-opcao" data-a="responder" data-v="${i}" ${elim.includes(i) ? "disabled" : ""} style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}">
        <span class="letra">${OPCOES[i].letra}</span><span class="txt">${elim.includes(i) ? "✂️ cortada" : esc(o)}</span></button>`).join("")}
      </div></div></div>`;
  }

  function telaDesafio(eu) {
    const d = e.desafio;
    if (L.enviado) return mensagem(eu.personagem, "parado", "Ordem enviada!", "Vamos ver quem acertou…");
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
    if (e.fase === "revelacao") navigator.vibrate((e.revelacao?.respostas[eu.id]?.ganho ?? 0) > 0 ? 120 : [60, 40, 60]);
  } catch { /* ok */ }
}

// ---------------- Sabotagens (efeitos na tela de resposta) ----------------
function ligarSabotagens(corpo, cartas, textos) {
  const area = corpo.querySelector(".cel-opcoes-area");
  if (!area || area._ligada) return;
  area._ligada = true;
  const timers = [];
  const parar = () => timers.forEach(clearInterval);
  const vigia = setInterval(() => { if (!area.isConnected) { parar(); clearInterval(vigia); } }, 500);

  if (cartas.includes("bombinhas")) {
    const botoes = [...area.querySelectorAll(".cel-opcao")];
    timers.push(setInterval(() => {
      const ordem = [0, 1, 2, 3].sort(() => Math.random() - 0.5);
      botoes.forEach((b, i) => { b.style.order = ordem[i]; b.classList.remove("pulando"); void b.offsetWidth; b.classList.add("pulando"); });
    }, 1800));
  }
  if (cartas.includes("traca")) {
    const spans = [...area.querySelectorAll(".cel-opcao .txt")];
    const comidas = textos.map(() => new Set());
    timers.push(setInterval(() => {
      spans.forEach((sp, i) => {
        if (sp.closest("button").disabled) return;
        const t = textos[i];
        const letras = [...t].map((c, k) => (/\S/.test(c) && !comidas[i].has(k) ? k : -1)).filter((k) => k >= 0);
        if (letras.length <= Math.ceil(t.replace(/\s/g, "").length * 0.45)) return;
        comidas[i].add(letras[Math.floor(Math.random() * letras.length)]);
        sp.textContent = [...t].map((c, k) => (comidas[i].has(k) ? "·" : c)).join("");
      });
    }, 550));
    const tr = document.createElement("div");
    tr.className = "sab-tracas";
    tr.setAttribute("aria-hidden", "true");
    tr.innerHTML = [0, 1, 2].map((i) => `<span style="animation-delay:${i * 1.1}s;top:${15 + i * 28}%">🦋</span>`).join("");
    area.appendChild(tr);
  }
  if (cartas.includes("gelo")) gelo(area);
  if (cartas.includes("gosma")) gosma(area);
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
    g.moveTo(...(ultimo ?? [x, y]));
    g.lineTo(x, y);
    g.stroke();
    ultimo = [x, y];
    if (++contagem % 8 === 0) {
      const d = g.getImageData(0, 0, w, h).data;
      let cheio = 0, total = 0;
      for (let i = 3; i < d.length; i += 4 * 40) { total++; if (d[i] > 40) cheio++; }
      if (cheio / total < 0.35) { caixa.classList.add("saindo"); caixa.querySelector(".sab-dica")?.remove(); setTimeout(() => caixa.remove(), 600); }
    }
  };
  cv.addEventListener("pointerdown", (ev) => { raspando = true; ultimo = null; cv.setPointerCapture(ev.pointerId); raspar(ev); });
  cv.addEventListener("pointermove", (ev) => raspando && raspar(ev));
  const sobe = () => { raspando = false; ultimo = null; };
  cv.addEventListener("pointerup", sobe);
  cv.addEventListener("pointercancel", sobe);
}

// Tela da TV: o palco. Fica num quadro fixo de 1920x1080 que se ajusta a qualquer tela.
// Cada região (topo, centro, apresentador, fila de jogadores) só é redesenhada quando muda,
// para as animações dos personagens não recomeçarem a cada voto.
import { boneco } from "./personagens.js";
import { liberarSom, alternarMudo, estaMudo, som } from "./som.js";
import { esc, por, milhar, idAleatorio, conectar, OPCOES, lampadas, relogio, atualizarRelogios, contar, confete } from "./comum.js";
import qrcode from "./qrcode.js";
import { CARTA_INFO, COR_PERSONAGEM, NOMES_PERSONAGEM, DEGRAUS, TEMPO, ranking } from "./regras.js";

const LETRAS = "BCDFGHJKLMNPQRSTVWXZ"; // só consoantes: o código nunca forma palavra

export function iniciarTV(raiz) {
  document.title = "Quem Sabe, Sobe! · TV";
  raiz.innerHTML = `
    <div class="tv-fora"><div class="tv-palco"><div class="palco" id="palco">
      ${fundo()}
      <div id="topo"></div>
      <div id="centro"></div>
      <div id="apresentador" class="apresentador"></div>
      <div id="vagas-vazias" class="fila"></div>
      <div id="fila" class="fila"></div>
      <div id="ataques" class="ataques"></div>
      <div class="tv-cantos">
        <button id="b-som" title="Som" aria-label="Ligar ou desligar o som"></button>
        <button id="b-pular" title="Pular esta etapa" aria-label="Pular esta etapa">⏭</button>
        <span id="offline" class="tv-offline" hidden>reconectando…</span>
      </div>
    </div></div></div>`;
  const $ = (id) => raiz.querySelector("#" + id);
  const palcoEl = raiz.querySelector(".tv-palco");
  const escala = () => { palcoEl.style.transform = `translate(-50%, -50%) scale(${Math.min(innerWidth / 1920, innerHeight / 1080)})`; };
  escala();
  addEventListener("resize", escala);

  const bSom = $("b-som");
  const marcarSom = () => { bSom.textContent = estaMudo() ? "🔇" : "🔊"; };
  marcarSom();
  bSom.onclick = () => { liberarSom(); alternarMudo(); marcarSom(); };

  let sala = null;
  try { sala = JSON.parse(sessionStorage.getItem("qss_tv") || "null"); } catch { /* ok */ }
  let conexao = null;
  let e = null;
  let chaveFase = "";
  let inicioFase = 0;
  let nJog = 0;
  let ultimoSeg = -1;
  let pararConfete = null;
  const timers = [];

  const comando = (acao, alvo) => { liberarSom(); conexao?.enviar({ t: "comando", acao, alvo }); };
  $("b-pular").onclick = () => comando("pular");

  function abrir(criar) {
    if (!sala || criar) {
      sala = { codigo: Array.from(crypto.getRandomValues(new Uint8Array(4)), (b) => LETRAS[b % LETRAS.length]).join(""), chave: idAleatorio(24) };
      try { sessionStorage.setItem("qss_tv", JSON.stringify(sala)); } catch { /* ok */ }
    }
    conexao?.fechar();
    conexao = conectar({
      codigo: sala.codigo, papel: "tv", chave: sala.chave, criar: true,
      aoEstado: (est) => { e = est; desenhar(); },
      aoRecusar: () => abrir(true), // código já usado ou sala apagada: cria outra
      aoMudarConexao: (ok) => { $("offline").hidden = ok; },
    });
  }
  abrir(false);

  // Nova sala (botão do pódio)
  raiz.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-acao]");
    if (!b) return;
    const acao = b.dataset.acao;
    if (acao === "nova") { e = null; abrir(true); return; }
    comando(acao, b.dataset.alvo);
  });

  // Relógio, tique-taque e trocas de pose dentro da mesma fase
  setInterval(() => {
    if (!e || !conexao) return;
    const restante = e.prazo ? Math.max(0, e.prazo - conexao.agora()) : null;
    const s = atualizarRelogios(raiz, restante);
    if (s !== null && s !== ultimoSeg && s <= 5 && s > 0 && ["resposta", "desafio", "piramide", "portas"].includes(e.fase)) som.tic();
    ultimoSeg = s;
  }, 100);

  function desenhar() {
    if (!e) return;
    const chave = `${e.fase}-${e.perguntaN}-${e.piramide?.n ?? 0}`;
    if (chave !== chaveFase) {
      chaveFase = chave;
      inicioFase = performance.now();
      sons(e);
      timers.splice(0).forEach(clearTimeout);
      // Algumas cenas mudam sozinhas depois de um tempo (porta abrindo, personagens correndo)
      if (e.fase === "leitura") [1900, 2100].forEach((ms) => timers.push(setTimeout(desenhar, ms)));
      if (e.fase === "intro") timers.push(setTimeout(desenhar, 2700));
    }
    if (e.fase === "lobby" && e.jogadores.length > nJog) som.entrou();
    nJog = e.jogadores.length;
    const desde = performance.now() - inicioFase;
    const naPiramide = e.fase.startsWith("piramide");

    $("palco").className = `palco fase-${e.fase}${e.pergunta?.dobro && e.fase !== "lobby" ? " dobro" : ""}`;
    $("b-pular").hidden = e.fase === "lobby" || e.fase === "podio";
    por($("topo"), topo(e));
    por($("centro"), centro(e, desde));
    desenharApresentador($("apresentador"), e);
    if (!naPiramide && e.fase !== "podio") desenharFila($("fila"), $("vagas-vazias"), e, desde);
    else { por($("fila"), ""); $("fila").replaceChildren(); por($("vagas-vazias"), ""); }
    por($("ataques"), e.fase === "leitura" ? ataques(e) : "");

    if (e.fase === "lobby") desenharQR(raiz.querySelector(".convite-qr"), `${location.origin}${location.pathname}?sala=${e.codigo}`);
    const cv = raiz.querySelector("canvas.confete");
    if (cv && !cv._ligado) { cv._ligado = true; pararConfete?.(); pararConfete = confete(cv); }
    if (conexao) atualizarRelogios(raiz, e.prazo ? Math.max(0, e.prazo - conexao.agora()) : null);
  }
}

// ---------------- Sons por fase ----------------
function sons(e) {
  const f = e.fase;
  if (f === "intro") som.vinheta();
  if (f === "portas") som.tac();
  if (f === "leitura") { som.porta(); e.ataques.forEach((_, i) => setTimeout(som.splat, 2100 + i * 450)); }
  if (f === "revelacao") Object.values(e.revelacao?.respostas ?? {}).some((r) => r.ganho > 0) ? som.certo() : som.errado();
  if (f === "placar" || f === "desafio_rev") som.moedas();
  if (f === "piramide_rev") som.sobe();
  if (f === "podio") som.fanfarra();
}

// ---------------- Cenário ----------------
function fundo() {
  const brilhos = Array.from({ length: 26 }, (_, i) => `<i style="left:${(i * 37) % 100}%;top:${(i * 53) % 70}%;animation-delay:${(i % 7) * 0.4}s"></i>`).join("");
  return `<div class="fundo"><div class="holofote h1"></div><div class="holofote h2"></div><div class="holofote h3"></div>
    <div class="cortina e"></div><div class="cortina d"></div><div class="piso"></div><div class="brilhos">${brilhos}</div></div>`;
}

function logo(grande) {
  const palavras = ["QUEM", "SABE,", "SOBE!"];
  return `<div class="logo${grande ? " grande" : ""}">${palavras.map((p, i) => `<span class="logo-p p${i}">${[...p].map((l, j) => `<b style="animation-delay:${((i * 5 + j) * 0.06).toFixed(2)}s">${l}</b>`).join("")}</span>`).join("")}</div>`;
}

function topo(e) {
  const host = location.host.replace(/^www\./, "");
  let meio = "";
  if (e.fase === "lobby") meio = "Esperando jogadores";
  else if (e.fase.startsWith("piramide")) meio = "A Pirâmide";
  else if (e.fase.startsWith("desafio")) meio = `Desafio · Rodada ${e.rodada}`;
  else if (e.fase === "podio") meio = "Fim de jogo";
  else if (e.perguntaN > 0) meio = `Rodada ${e.rodada} · Pergunta ${e.perguntaN} de ${e.totalPerguntas}`;
  const dobro = e.rodada === 3 && e.perguntaN >= 7 && e.fase !== "podio" && !e.fase.startsWith("piramide") ? `<span class="selo-dobro">×2</span>` : "";
  return `${e.fase !== "lobby" ? logo(false) : ""}
    ${meio ? `<div class="topo-meio">${meio}${dobro}</div>` : ""}
    <div class="topo-codigo"><span>${esc(host)}${esc(location.pathname.replace(/\/$/, ""))}</span><b>${esc(e.codigo)}</b></div>`;
}

function desenharQR(alvo, url) {
  if (!alvo || alvo.dataset.url === url) return;
  alvo.dataset.url = url;
  const q = qrcode(0, "M");
  q.addData(url);
  q.make();
  alvo.innerHTML = q.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
}

// ---------------- Apresentador ----------------
function desenharApresentador(el, e) {
  if (e.fase === "podio") { por(el, ""); el._fala = null; return; }
  const intro = e.fase === "intro";
  el.classList.toggle("no-centro", intro);
  const pose = e.fase === "revelacao" || e.fase === "desafio_rev" ? "comemorando" : "parado";
  const chave = `${pose}-${intro}`;
  if (el._chave !== chave) {
    el._chave = chave;
    el.innerHTML = `<div class="balao" hidden></div><div class="clovis">${boneco("clovis", { pose, tamanho: intro ? 520 : 330 })}</div>`;
    el._fala = null;
  }
  const balao = el.querySelector(".balao");
  if (el._fala !== e.fala) {
    el._fala = e.fala;
    balao.hidden = !e.fala;
    balao.textContent = e.fala;
    balao.style.animation = "none"; void balao.offsetWidth; balao.style.animation = "";
    const svg = el.querySelector(".boneco");
    svg?.classList.add("falando");
    clearTimeout(el._t);
    el._t = setTimeout(() => svg?.classList.remove("falando"), 2400);
  }
}

// ---------------- Fila de jogadores nos pedestais ----------------
function posicoes(n, lobby) {
  const ini = lobby ? 420 : 470;
  const fim = 1880;
  const largura = (fim - ini) / Math.max(n, lobby ? 6 : n);
  return Array.from({ length: n }, (_, i) => ini + largura * (i + 0.5) + (lobby ? 0 : (fim - ini - largura * n) / 2));
}

function poseDe(j, e, desde, lider) {
  if (e.fase === "revelacao") { const r = e.revelacao?.respostas[j.id]; return r && r.ganho > 0 ? "comemorando" : "sabotado"; }
  if (e.fase === "desafio_rev") return (e.desafioRev?.resultados[j.id]?.acertos ?? 0) >= 3 ? "comemorando" : "parado";
  if (e.fase === "intro") return desde < 2600 ? "correndo" : "comemorando";
  if (e.fase === "leitura" && desde < 1800) return "correndo";
  if ((e.fase === "leitura" || e.fase === "resposta") && j.sabotagens.length) return desde > 2000 || e.fase === "resposta" ? "sabotado" : "correndo";
  if (e.fase === "placar" && j.id === lider) return "comemorando";
  return "parado";
}

function desenharFila(fila, vazias, e, desde) {
  const lobby = e.fase === "lobby";
  const xs = posicoes(e.jogadores.length, lobby);
  const lider = e.jogadores.length ? e.jogadores.reduce((a, b) => (b.pontos > a.pontos ? b : a)).id : null;
  const tam = e.jogadores.length > 4 ? 230 : 260;
  por(vazias, lobby ? posicoes(6, true).slice(e.jogadores.length).map((x) => `<div class="vaga vazia" style="left:${x}px"><div class="pedestal"></div><span>?</span></div>`).join("") : "");

  const vivos = new Set(e.jogadores.map((j) => j.id));
  fila.querySelectorAll(".vaga").forEach((v) => { if (!vivos.has(v.dataset.id)) v.remove(); });
  e.jogadores.forEach((j, i) => {
    let v = fila.querySelector(`.vaga[data-id="${CSS.escape(j.id)}"]`);
    if (!v) {
      v = document.createElement("div");
      v.className = "vaga";
      v.dataset.id = j.id;
      v.innerHTML = `<div class="v-topo"></div><div class="boneco-lugar"></div><div class="pedestal"></div>
        <div class="placa"><b></b><span><i class="robo"></i><em class="pts">0</em> pts</span></div><div class="mao"></div>
        <button class="tirar" data-acao="remover" title="Tirar da sala" aria-label="Tirar da sala">✕</button>`;
      fila.appendChild(v);
    }
    v.style.left = `${xs[i]}px`;
    v.style.setProperty("--cor", COR_PERSONAGEM[j.personagem]);
    v.style.animationDelay = `${i * 0.18}s`;
    v.classList.toggle("entrando", e.fase === "intro");
    v.classList.toggle("desligado", !j.conectado);
    v.querySelector(".tirar").dataset.alvo = j.id;
    v.querySelector(".tirar").hidden = !lobby;
    v.querySelector(".placa b").textContent = j.nome;
    v.querySelector(".robo").textContent = j.robo ? "🤖 " : "";
    contar(v.querySelector(".pts"), j.pontos);

    const lugar = v.querySelector(".boneco-lugar");
    const pose = poseDe(j, e, desde, lider);
    const chave = `${j.personagem}-${pose}-${tam}`;
    if (lugar._chave !== chave) { lugar._chave = chave; lugar.innerHTML = boneco(j.personagem, { pose, tamanho: tam }); }

    let topoHtml = "";
    if (j.pronto) topoHtml += `<div class="pronto">✓</div>`;
    if (j.sabotagens.length && (e.fase === "resposta" || (e.fase === "leitura" && desde > 2000))) {
      topoHtml += `<div class="sabotagens">${j.sabotagens.map((c) => `<span>${CARTA_INFO[c].icone}</span>`).join("")}</div>`;
    }
    const r = e.revelacao?.respostas[j.id];
    if (e.fase === "revelacao" && r) topoHtml += `<div class="ganho ${r.ganho ? "bom" : "zero"}">${r.ganho ? `+${milhar(r.ganho)}` : r.opcao === null ? "sem resposta" : "errou!"}</div>`;
    if (e.fase === "desafio_rev" && e.desafioRev) topoHtml += `<div class="ganho bom">+${milhar(e.desafioRev.resultados[j.id]?.ganho ?? 0)}</div>`;
    por(v.querySelector(".v-topo"), topoHtml);
    por(v.querySelector(".mao"), j.nCartas > 0 && !lobby ? Array.from({ length: j.nCartas }, (_, k) => `<i style="--k:${k}"></i>`).join("") : "");
  });
}

// ---------------- Centro do palco, por fase ----------------
function centro(e, desde) {
  switch (e.fase) {
    case "lobby": return lobby(e);
    case "intro": return `<div class="intro"><div class="intro-raios"></div>${logo(true)}</div>`;
    case "portas": return portas(e);
    case "leitura": case "resposta": case "revelacao": return pergunta(e, desde);
    case "placar": return placar(e);
    case "desafio": case "desafio_rev": return desafio(e);
    case "piramide_intro": case "piramide": case "piramide_rev": return piramide(e);
    case "podio": return podio(e);
  }
  return "";
}

function lobby(e) {
  const host = location.host + location.pathname.replace(/\/$/, "");
  return `<div class="lobby">${logo(true)}
    <div class="lobby-direita">
      <div class="convite">
        <div class="convite-qr" aria-label="QR code para entrar"></div>
        <div>
          <p>Aponte a câmera do celular ou entre em</p>
          <p class="convite-url">${esc(host)}</p>
          <p>com o código</p>
          <div class="codigo-grande">${[...e.codigo].map((l) => `<span>${esc(l)}</span>`).join("")}</div>
          <p class="convite-dica">De 1 a 6 jogadores · cada um escolhe seu personagem</p>
        </div>
      </div>
      <div class="lobby-botoes">
        <button class="botao secundario" data-acao="robo" ${e.jogadores.length >= 6 ? "disabled" : ""}>+ Robô</button>
        <button class="botao principal" data-acao="comecar" ${e.jogadores.length ? "" : "disabled"}>Começar ▶</button>
      </div>
    </div></div>`;
}

function portas(e) {
  if (!e.portas) return "";
  const html = e.portas.map((p, i) => {
    const votos = e.jogadores.filter((j) => p.votos.includes(j.id));
    return `<div class="porta${p.surpresa ? " surpresa" : ""}" style="animation-delay:${i * 0.12}s">
      <div class="porta-placa">${esc(p.nome)}</div>
      <div class="porta-batente">${lampadas(250, 330, 42, 6)}<div class="porta-folha"><span class="porta-icone">${p.icone}</span><i class="macaneta"></i></div></div>
      <div class="porta-votos">${votos.map((j) => `<i style="background:${COR_PERSONAGEM[j.personagem]}">${esc(j.nome[0])}</i>`).join("")}</div>
    </div>`;
  }).join("");
  return `<div class="portas-area"><h2 class="titulo-fase">Escolham a porta no celular!</h2>
    <div class="portas">${html}</div>
    <div class="relogio-canto">${relogio(TEMPO.portas)}</div>
    <p class="dica-fase">Use uma carta para sabotar alguém: ninguém sabe quem foi até a pergunta aparecer!</p></div>`;
}

function pergunta(e, desde) {
  const p = e.pergunta;
  if (!p) return "";
  const abrindo = e.fase === "leitura" && desde < 1900;
  const porta = e.portas?.[e.portaEscolhida ?? 0];
  if (abrindo && porta) {
    return `<div class="pergunta-area"><div class="porta-abrindo">
      <div class="porta-batente grande">${lampadas(360, 470, 44, 8)}<div class="luz-porta"></div><div class="porta-folha abre"><span class="porta-icone">${porta.icone}</span></div></div>
      <div class="porta-nome">${esc(porta.surpresa ? `Surpresa: ${p.categoria}!` : p.categoria)}</div></div></div>`;
  }
  let corpo;
  if (e.fase === "leitura") corpo = `<div class="prepare">Prepare o dedo…</div>`;
  else {
    const rev = e.revelacao;
    corpo = `<div class="opcoes">${p.opcoes.map((o, i) => {
      const quem = rev ? e.jogadores.filter((j) => rev.respostas[j.id]?.opcao === i) : [];
      return `<div class="opcao${rev ? (rev.correta === i ? " certa" : " errada") : ""}" style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto};animation-delay:${i * 0.08}s">
        <span class="letra">${OPCOES[i].letra}</span><span class="opcao-texto">${esc(o)}</span>
        ${quem.length ? `<span class="quem">${quem.map((j) => `<i style="background:${COR_PERSONAGEM[j.personagem]}" title="${esc(j.nome)}">${esc(j.nome[0])}</i>`).join("")}</span>` : ""}
      </div>`;
    }).join("")}</div>`;
  }
  return `<div class="pergunta-area"><div class="cartao-pergunta">
      <div class="pergunta-cat"><span>${p.icone}</span> ${esc(p.categoria)} ${p.dobro ? `<b class="selo-dobro">VALE O DOBRO</b>` : ""}</div>
      <h1>${esc(p.texto)}</h1>${corpo}</div>
    ${e.fase === "resposta" ? `<div class="relogio-canto">${relogio(TEMPO.resposta)}</div>` : ""}</div>`;
}

/** Cartas de sabotagem voando de quem jogou para quem recebeu. */
function ataques(e) {
  const xs = posicoes(e.jogadores.length, false);
  const idx = (id) => e.jogadores.findIndex((j) => j.id === id);
  return e.ataques.map((a, i) => {
    const de = idx(a.de), para = idx(a.para);
    if (de < 0 || para < 0) return "";
    const atraso = 1.9 + i * 0.45;
    return `<div class="projetil" style="left:${xs[de]}px;--dx:${xs[para] - xs[de]}px;animation-delay:${atraso}s">${CARTA_INFO[a.carta].icone}</div>
      <div class="splat splat-${a.carta}" style="left:${xs[para]}px;animation-delay:${(atraso + 0.55).toFixed(2)}s"><span>${CARTA_INFO[a.carta].nome}!</span></div>`;
  }).join("");
}

function placar(e) {
  const max = Math.max(1, ...e.jogadores.map((j) => j.pontos));
  const ordem = e.jogadores.slice().sort((a, b) => b.pontos - a.pontos);
  const pilhas = e.jogadores.map((j) => {
    const altura = 40 + (300 * j.pontos) / max;
    const moedas = Math.max(1, Math.round(altura / 22));
    const pos = ordem.indexOf(j) + 1;
    return `<div class="pilha" style="--cor:${COR_PERSONAGEM[j.personagem]}">
      <div class="pilha-num">${milhar(j.pontos)}</div>
      <div class="pilha-moedas" style="height:${altura}px">${Array.from({ length: moedas }, (_, k) => `<i style="bottom:${k * 20}px;animation-delay:${(k * 0.05).toFixed(2)}s"></i>`).join("")}</div>
      <div class="pilha-nome">${pos === 1 ? "👑 " : `${pos}º `}${esc(j.nome)}</div></div>`;
  }).join("");
  return `<div class="placar"><h2 class="titulo-fase">Placar</h2><div class="pilhas">${pilhas}</div></div>`;
}

function desafio(e) {
  const d = e.desafio;
  if (!d) return "";
  const rev = e.desafioRev;
  const lista = rev ? rev.ordem.map((i) => ({ item: d.itens[i], valor: rev.valores[i] })) : d.itens.map((item) => ({ item, valor: "" }));
  return `<div class="desafio"><div class="desafio-selo">⚡ DESAFIO ⚡</div><h1>${esc(d.enunciado)}</h1>
    <div class="desafio-escala"><span>${esc(d.rotulos[0])}</span><i></i><span>${esc(d.rotulos[1])}</span></div>
    <div class="desafio-itens">${lista.map((x, k) => `<div class="desafio-item${rev ? " revelado" : ""}" style="animation-delay:${k * 0.15}s">
      ${rev ? `<b class="desafio-pos">${k + 1}</b>` : ""}<span>${esc(x.item)}</span>${rev ? `<em>${esc(x.valor)}</em>` : ""}</div>`).join("")}</div>
    ${rev ? "" : `<div class="relogio-canto">${relogio(TEMPO.desafio)}</div>`}</div>`;
}

function piramide(e) {
  const base = 1040, alturaDegrau = 68;
  const pr = e.piramide;
  const porDegrau = new Map();
  for (const j of e.jogadores) porDegrau.set(j.degrau, [...(porDegrau.get(j.degrau) ?? []), j]);
  const degraus = Array.from({ length: DEGRAUS }, (_, i) => {
    const n = i + 1, larg = 1180 - i * 92;
    return `<div class="degrau${n === DEGRAUS ? " topo-pir" : ""}" style="width:${larg}px;bottom:${1080 - base + i * alturaDegrau}px;height:${alturaDegrau}px;margin-left:${-larg / 2}px"><span>${n === DEGRAUS ? "🏆" : n}</span></div>`;
  }).join("");
  const alpinistas = e.jogadores.map((j) => {
    const viz = porDegrau.get(j.degrau) ?? [j];
    const k = viz.indexOf(j);
    const larg = j.degrau === 0 ? 1300 : 1180 - (j.degrau - 1) * 92;
    const passo = Math.min(120, (larg - 60) / viz.length);
    const x = (k - (viz.length - 1) / 2) * passo;
    const acertou = pr?.correta !== undefined && pr.respostas?.[j.id] === pr.correta;
    const pose = e.fase === "piramide_rev" ? (acertou ? "comemorando" : "sabotado") : j.pronto ? "correndo" : "parado";
    return `<div class="alpinista" style="bottom:${1080 - base + j.degrau * alturaDegrau - 8}px;transform:translateX(${x}px)">
      ${boneco(j.personagem, { pose, tamanho: 130 })}<span class="alpinista-nome" style="background:${COR_PERSONAGEM[j.personagem]}">${esc(j.nome)}</span></div>`;
  }).join("");
  let cartao = "";
  if (e.fase === "piramide_intro") cartao = `<div class="cartao-pergunta pir"><h1>A Pirâmide!</h1><p class="pir-regra">Pergunta relâmpago: acertou, sobe um degrau. O mais rápido sobe dois. Quem chegar ao topo primeiro vence!</p></div>`;
  if (pr) {
    cartao = `<div class="cartao-pergunta pir"><h1>${esc(pr.texto)}</h1><div class="opcoes duas">${pr.opcoes.map((o, i) =>
      `<div class="opcao${pr.correta !== undefined ? (pr.correta === i ? " certa" : " errada") : ""}" style="--c:${OPCOES[i].cor};--t:${OPCOES[i].texto}"><span class="letra">${OPCOES[i].letra}</span><span class="opcao-texto">${esc(o)}</span></div>`).join("")}</div></div>`;
  }
  return `<div class="piramide"><div class="piramide-degraus">${degraus}${alpinistas}</div>${cartao}
    ${e.fase === "piramide" ? `<div class="relogio-canto pir">${relogio(TEMPO.piramide)}</div>` : ""}</div>`;
}

function podio(e) {
  const r = ranking(e.jogadores);
  const lugares = [r[1], r[0], r[2]];
  const alturas = [230, 330, 160];
  const pos = [2, 1, 3];
  const blocos = lugares.map((j, i) => j
    ? `<div class="podio-lugar" style="--cor:${COR_PERSONAGEM[j.personagem]};animation-delay:${[0.6, 1.2, 0][i]}s">
        ${boneco(j.personagem, { pose: pos[i] === 1 ? "comemorando" : "parado", tamanho: pos[i] === 1 ? 330 : 260 })}
        <div class="podio-bloco" style="height:${alturas[i]}px"><b>${pos[i]}º</b><span>${esc(j.nome)}</span>
        <small>${j.degrau >= DEGRAUS ? "chegou ao topo" : `degrau ${j.degrau}`} · ${milhar(j.pontos)} pts</small></div></div>`
    : `<div class="podio-lugar vazio"></div>`).join("");
  return `<div class="podio"><canvas class="confete"></canvas>
    <h1 class="campeao">${r[0] ? `${esc(r[0].nome)} venceu!` : "Fim de jogo"}</h1>
    <p class="campeao-sub">${r[0] ? NOMES_PERSONAGEM[r[0].personagem] : ""}</p>
    <div class="podio-blocos">${blocos}</div>
    ${r.length > 3 ? `<div class="podio-resto">${r.slice(3).map((j, i) => `<span>${i + 4}º ${esc(j.nome)} · ${milhar(j.pontos)}</span>`).join("")}</div>` : ""}
    <div class="podio-botoes"><button class="botao principal" data-acao="reiniciar">Jogar de novo</button><button class="botao secundario" data-acao="nova">Nova sala</button></div></div>`;
}

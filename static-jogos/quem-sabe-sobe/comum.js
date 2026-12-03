// Peças usadas pela TV e pelo celular: conexão com a sala, texto seguro, relógio, confete,
// tela acesa. Escrito sem "?." e "??" para rodar no navegador das TVs Samsung desde 2019
// (Chromium 63 a 76); não use esses atalhos nos arquivos deste jogo.

const LOCAL = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
const PEDIDO = new URLSearchParams(location.search).get("servidor") || "";
/**
 * Servidor das salas. Em localhost, usa o wrangler dev (ou ?servidor=). Numa prévia do
 * Cloudflare Pages (*.pages.dev), aceita ?servidor= só para um Worker *.workers.dev: é assim
 * que a homologação liga a prévia da branch ao servidor de homologação, sem tocar a produção.
 */
export const SERVIDOR = LOCAL
  ? PEDIDO || "ws://" + location.hostname + ":8787"
  : /\.pages\.dev$/.test(location.hostname) && /^wss:\/\/[a-z0-9-]+(\.[a-z0-9-]+)*\.workers\.dev$/.test(PEDIDO)
    ? PEDIDO
    : "wss://salas.manoelhenrique.com";

/** Escapa texto que vem de jogadores antes de entrar no HTML. */
export const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** Troca o HTML de um elemento só quando mudou (assim as animações não recomeçam à toa). */
export function por(el, html) {
  if (!el) return;
  if (el._h !== html) {
    el.innerHTML = html;
    el._h = html;
  }
}

export const milhar = (n) => Number(n || 0).toLocaleString("pt-BR");

export function idAleatorio(tam = 20) {
  const b = crypto.getRandomValues(new Uint8Array(tam));
  return Array.from(b, (x) => "abcdefghijklmnopqrstuvwxyz0123456789"[x % 36]).join("");
}

/**
 * Segredo de sessão do aparelho (protocolo 2). Fica só neste celular e na sala; os outros
 * jogadores veem apenas o id público que a sala sorteia. É uma chave nova, separada do
 * antigo "qss_id", que na versão 1 circulava para todo mundo.
 */
export function sessaoDoAparelho() {
  try {
    let s = localStorage.getItem("qss_sessao");
    if (!s || !/^[a-z0-9]{20,40}$/.test(s)) {
      s = idAleatorio(24);
      localStorage.setItem("qss_sessao", s);
    }
    return s;
  } catch (err) {
    return idAleatorio(24);
  }
}

// ?demo: a sala roda no próprio navegador (jogo/local.js), sem servidor.
export const DEMO = /[?&]demo(=|&|$)/.test(location.search);

const ACOES_DE_FASE = ["votar_porta", "usar_carta", "responder", "desafio", "piramide"];
const mediana = (l) => { const o = l.slice().sort((x, y) => x - y); return o[Math.floor(o.length / 2)]; };

/**
 * Conexão em tempo real com a sala (protocolo 2). Reconecta sozinha se a internet piscar.
 * - Relógio: pings com a hora do aparelho; a diferença para o servidor é a mediana das 5
 *   últimas medidas, descontando metade do tempo de ida e volta.
 * - Ações: enviar(msg, aoConfirmar) numera a ação, anexa a fase atual (para não valer numa
 *   fase que já passou) e reenvia depois de uma reconexão; a sala responde
 *   {t:"ack", a, ok, motivo} e não refaz uma ação repetida.
 * aoRecusar(motivo): "inexistente" | "ocupada" | "chave" | "dados" | "cheia" | "removido".
 */
export function conectar({ codigo, papel, chave, sessao, criar, semTV, aoEstado, aoErro, aoRecusar, aoMudarConexao }) {
  const avisar = (ok) => { if (aoMudarConexao) aoMudarConexao(ok); };
  let ws = null;
  let vivo = true;
  let tentativas = 0;
  let timer = 0;
  let ping = 0;
  let offset = 0;
  let medidas = [];
  let recebido = 0;
  let seq = 0;
  let proxima = 1;
  const pendentes = {}; // a -> {msg, aoConfirmar, em}

  const mandar = (m) => { if (ws && ws.readyState === 1) { ws.send(JSON.stringify(m)); return true; } return false; };
  const medir = () => mandar({ t: "ping", c: Date.now() });

  const abrir = () => {
    const q = new URLSearchParams({ papel: papel });
    if (chave) q.set("chave", chave);
    if (sessao) { q.set("v", "2"); q.set("sessao", sessao); }
    if (criar) q.set("criar", "1");
    if (criar && semTV) q.set("semtv", "1");
    try { ws = DEMO && window.__qssWebSocketLocal ? new window.__qssWebSocketLocal(SERVIDOR + "/palco/" + codigo + "?" + q) : new WebSocket(SERVIDOR + "/palco/" + codigo + "?" + q); } catch (err) { return depois(); }
    let recusada = false;
    ws.onopen = () => {
      tentativas = 0;
      avisar(true);
      clearInterval(ping);
      // 5 medidas logo de cara, depois uma a cada 15 s (serve também para manter a conexão viva)
      for (let i = 0; i < 5; i++) setTimeout(medir, i * 250);
      ping = setInterval(medir, 15000);
      // Ações que ficaram sem confirmação antes de cair (a sala ignora repetidas)
      Object.keys(pendentes).forEach((a) => {
        const p = pendentes[a];
        if (Date.now() - p.em > 20000) { delete pendentes[a]; if (p.aoConfirmar) p.aoConfirmar(false, "offline"); }
        else mandar(p.msg);
      });
    };
    ws.onmessage = (ev) => {
      let m;
      try { m = JSON.parse(ev.data); } catch (err) { return; }
      if (m.t === "estado") {
        if (!medidas.length) offset = m.estado.agora - Date.now();
        if (typeof m.estado.seq === "number") seq = m.estado.seq;
        // Confirma que a pergunta chegou: a resposta só abre quando todos receberam.
        const p = m.estado.pergunta;
        if (papel === "jogador" && m.estado.fase === "leitura" && p && recebido < p.n) {
          recebido = p.n;
          mandar({ t: "recebi", n: p.n });
        }
        aoEstado(m.estado, m.voce);
      } else if (m.t === "pong") {
        if (typeof m.c === "number") {
          const volta = Date.now();
          medidas.push(m.agora + (volta - m.c) / 2 - volta);
          if (medidas.length > 5) medidas.shift();
          offset = mediana(medidas);
        }
      } else if (m.t === "ack") {
        const p = pendentes[m.a];
        if (!p) return;
        delete pendentes[m.a];
        if (p.aoConfirmar) p.aoConfirmar(!!m.ok, m.motivo || null);
      } else if (m.t === "erro") {
        if (m.codigo) { recusada = true; vivo = false; if (aoRecusar) aoRecusar(m.codigo); }
        else if (aoErro) aoErro(m.msg);
      }
    };
    ws.onclose = () => {
      clearInterval(ping);
      avisar(false);
      if (vivo && !recusada) depois();
    };
  };
  const depois = () => {
    tentativas++;
    clearTimeout(timer);
    timer = setTimeout(abrir, Math.min(5000, 400 * Math.pow(2, tentativas)));
  };
  abrir();
  // Depois da primeira conexão, nunca mais pedir para criar: só voltar.
  setTimeout(() => { criar = false; }, 3000);

  return {
    /** Manda uma ação. aoConfirmar(ok, motivo) é chamado com a resposta da sala (ou "offline"). */
    enviar(msg, aoConfirmar) {
      if (msg.t === "ping" || msg.t === "recebi" || (!sessao && papel !== "tv")) { mandar(msg); return; }
      const a = proxima++;
      const m = Object.assign({}, msg, { a: a });
      if (ACOES_DE_FASE.indexOf(msg.t) >= 0 || (msg.t === "comando" && msg.acao === "pular")) m.f = seq;
      pendentes[a] = { msg: m, aoConfirmar: aoConfirmar, em: Date.now() };
      mandar(m);
      // Sem resposta em 8 s (conexão ruim): avisa a tela, mas a ação continua guardada para reenvio.
      setTimeout(() => { if (pendentes[a] && aoConfirmar) aoConfirmar(null, "lento"); }, 8000);
    },
    agora: () => Date.now() + offset,
    online: () => !!(ws && ws.readyState === 1),
    fechar() { vivo = false; clearTimeout(timer); clearInterval(ping); try { ws.close(); } catch (err) { /* ok */ } },
  };
}

/** Cores e letras das alternativas. */
export const OPCOES = [
  { letra: "A", cor: "#1FD1C1", texto: "#0b2b33" },
  { letra: "B", cor: "#FF4FA3", texto: "#fff" },
  { letra: "C", cor: "#FFBE0B", texto: "#3a2a00" },
  { letra: "D", cor: "#8338EC", texto: "#fff" },
];

/** Moldura de lâmpadas que piscam em sequência, como letreiro de auditório. */
export function lampadas(largura, altura, passo = 48, raio = 7) {
  const pontos = [];
  const nx = Math.round(largura / passo);
  const ny = Math.round(altura / passo);
  for (let i = 0; i <= nx; i++) pontos.push([(i * largura) / nx, 0]);
  for (let i = 1; i <= ny; i++) pontos.push([largura, (i * altura) / ny]);
  for (let i = nx - 1; i >= 0; i--) pontos.push([(i * largura) / nx, altura]);
  for (let i = ny - 1; i >= 1; i--) pontos.push([0, (i * altura) / ny]);
  const c = pontos.map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="${raio}" class="lampada l${i % 3}"/>`).join("");
  return `<svg class="lampadas" width="${largura}" height="${altura}" viewBox="${-raio * 2} ${-raio * 2} ${largura + raio * 4} ${altura + raio * 4}" style="margin:${-raio * 2}px">${c}</svg>`;
}

/** Relógio redondo; o número e o arco são atualizados por atualizarRelogios(). */
export function relogio(total) {
  const r = 54;
  const c = (2 * Math.PI * r).toFixed(1);
  return `<div class="relogio" data-relogio="${total}"><svg viewBox="0 0 130 130"><circle cx="65" cy="65" r="${r}" class="relogio-fundo"/><circle cx="65" cy="65" r="${r}" class="relogio-arco" stroke-dasharray="${c}" stroke-dashoffset="0"/></svg><b></b></div>`;
}

/** Atualiza relógios e barras de tempo. Devolve os segundos que faltam (ou null). */
export function atualizarRelogios(raiz, restante) {
  const s = restante === null ? null : Math.ceil(restante / 1000);
  raiz.querySelectorAll("[data-relogio]").forEach((el) => {
    if (restante === null) return;
    const total = Number(el.dataset.relogio);
    const k = Math.max(0, Math.min(1, restante / total));
    const arco = el.querySelector(".relogio-arco");
    const c = Number(arco.getAttribute("stroke-dasharray"));
    arco.setAttribute("stroke-dashoffset", String(c * (1 - k)));
    el.classList.toggle("urgente", s <= 5);
    const b = el.querySelector("b");
    if (b.textContent !== String(s)) {
      b.textContent = String(s);
      b.style.animation = "none";
      void b.offsetWidth;
      b.style.animation = "";
    }
  });
  raiz.querySelectorAll("[data-barra]").forEach((el) => {
    if (restante === null) return;
    el.style.width = `${Math.min(100, (restante / Number(el.dataset.barra)) * 100)}%`;
  });
  return s;
}

/** Número que sobe contando até o valor novo. */
export function contar(el, valor, duracao = 1000) {
  if (!el) return;
  const de = el._v == null ? valor : el._v;
  el._v = valor;
  cancelAnimationFrame(el._raf);
  if (de === valor) { el.textContent = milhar(valor); return; }
  const t0 = performance.now();
  const passo = (t) => {
    const k = Math.min(1, (t - t0) / duracao);
    el.textContent = milhar(Math.round(de + (valor - de) * (1 - (1 - k) ** 3)));
    if (k < 1) el._raf = requestAnimationFrame(passo);
  };
  el._raf = requestAnimationFrame(passo);
}

/** Chuva de confete num canvas. Devolve a função que para. */
export function confete(cv, quantidade = 160) {
  const g = cv.getContext("2d");
  const cores = ["#FF4FA3", "#1FD1C1", "#FFBE0B", "#3A86FF", "#2DC653", "#E8B64A", "#fff"];
  let w = (cv.width = cv.offsetWidth);
  let h = (cv.height = cv.offsetHeight);
  const pedacos = Array.from({ length: quantidade }, () => ({
    x: Math.random() * w, y: -Math.random() * h, vx: (Math.random() - 0.5) * 2, vy: 2 + Math.random() * 3,
    r: Math.random() * Math.PI, vr: (Math.random() - 0.5) * 0.2, t: 6 + Math.random() * 8, cor: cores[Math.floor(Math.random() * cores.length)],
  }));
  let raf = 0;
  const passo = () => {
    if (!cv.isConnected) return;
    w = cv.width = cv.offsetWidth;
    h = cv.height = cv.offsetHeight;
    g.clearRect(0, 0, w, h);
    for (const p of pedacos) {
      p.x += p.vx + Math.sin(p.y / 40);
      p.y += p.vy;
      p.r += p.vr;
      if (p.y > h + 20) { p.y = -20; p.x = Math.random() * w; }
      g.save();
      g.translate(p.x, p.y);
      g.rotate(p.r);
      g.fillStyle = p.cor;
      g.fillRect(-p.t / 2, -p.t / 4, p.t, (p.t / 2) * Math.abs(Math.cos(p.r * 2)) + 1);
      g.restore();
    }
    raf = requestAnimationFrame(passo);
  };
  passo();
  return () => cancelAnimationFrame(raf);
}

/** Mantém a tela acesa enquanto a página está aberta (o celular e a TV não apagam no meio). */
export function manterTelaAcesa() {
  if (!("wakeLock" in navigator)) return;
  let trava = null;
  const pedir = () => {
    if (document.visibilityState !== "visible" || trava) return;
    navigator.wakeLock.request("screen").then((t) => {
      trava = t;
      t.addEventListener("release", () => { trava = null; });
    }).catch(() => { /* negado ou sem suporte: segue normal */ });
  };
  document.addEventListener("visibilitychange", pedir);
  document.addEventListener("click", pedir, { once: true });
  pedir();
}

/** Janela de confirmação dentro da página (o navegador de alguns apps bloqueia confirm()). */
export function confirmar(raiz, { titulo, texto, sim, nao = "Cancelar" }) {
  return new Promise((ok) => {
    const fundo = document.createElement("div");
    fundo.className = "dialogo-fundo";
    fundo.innerHTML = '<div class="dialogo" role="dialog" aria-modal="true"><h2></h2><p></p><div class="dialogo-botoes"><button class="dialogo-nao"></button><button class="dialogo-sim"></button></div></div>';
    fundo.querySelector("h2").textContent = titulo;
    fundo.querySelector("p").textContent = texto || "";
    fundo.querySelector(".dialogo-sim").textContent = sim;
    fundo.querySelector(".dialogo-nao").textContent = nao;
    const fim = (v) => { fundo.remove(); ok(v); };
    fundo.querySelector(".dialogo-sim").onclick = () => fim(true);
    fundo.querySelector(".dialogo-nao").onclick = () => fim(false);
    fundo.addEventListener("click", (ev) => { if (ev.target === fundo) fim(false); });
    raiz.appendChild(fundo);
    fundo.querySelector(".dialogo-nao").focus();
  });
}

/** Desenha um QR code (SVG) dentro do elemento. */
export function desenharQR(qrcode, alvo, url) {
  if (!alvo || alvo.dataset.url === url) return;
  alvo.dataset.url = url;
  const q = qrcode(0, "M");
  q.addData(url);
  q.make();
  alvo.innerHTML = q.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
}

/** O jogador está pronto? Robôs ficam prontos no tempo de resposta deles. */
export function estaPronto(j, e, agora) {
  if (j.pronto) return true;
  return j.prontoEm != null && agora - e.aberturaEm >= j.prontoEm;
}

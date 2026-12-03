// Peças usadas pela TV e pelo celular: conexão com a sala, texto seguro, relógio, confete,
// tela acesa. Escrito sem "?." e "??" para rodar no navegador das TVs Samsung desde 2019
// (Chromium 63 a 76); não use esses atalhos nos arquivos deste jogo.

const LOCAL = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
/** Servidor das salas. Em localhost, usa o wrangler dev (ou ?servidor=). */
export const SERVIDOR = LOCAL
  ? new URLSearchParams(location.search).get("servidor") || "ws://" + location.hostname + ":8787"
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

export function idDoAparelho() {
  try {
    let id = localStorage.getItem("qss_id");
    if (!id || !/^[a-z0-9]{6,40}$/.test(id)) {
      id = idAleatorio(16);
      localStorage.setItem("qss_id", id);
    }
    return id;
  } catch {
    return idAleatorio(16);
  }
}

/**
 * Conexão em tempo real com a sala. Reconecta sozinha se a internet piscar e guarda a
 * diferença de relógio com o servidor para os cronômetros.
 * aoRecusar(motivo): "inexistente" | "ocupada" | "chave" | "dados".
 */
export function conectar({ codigo, papel, chave, id, criar, semTV, aoEstado, aoErro, aoRecusar, aoMudarConexao }) {
  const avisar = (ok) => { if (aoMudarConexao) aoMudarConexao(ok); };
  let ws = null;
  let vivo = true;
  let tentativas = 0;
  let timer = 0;
  let ping = 0;
  let offset = 0;
  let recebido = 0;

  const abrir = () => {
    const q = new URLSearchParams({ papel });
    if (chave) q.set("chave", chave);
    if (id) q.set("id", id);
    if (criar) q.set("criar", "1");
    if (criar && semTV) q.set("semtv", "1");
    try { ws = new WebSocket(`${SERVIDOR}/palco/${codigo}?${q}`); } catch { return depois(); }
    let recusada = false;
    ws.onopen = () => {
      tentativas = 0;
      avisar(true);
      clearInterval(ping);
      ping = setInterval(() => ws.readyState === 1 && ws.send(JSON.stringify({ t: "ping" })), 20000);
    };
    ws.onmessage = (ev) => {
      let m;
      try { m = JSON.parse(ev.data); } catch { return; }
      if (m.t === "estado") {
        offset = m.estado.agora - Date.now();
        // Confirma que a pergunta chegou: a resposta só abre quando todos receberam.
        const p = m.estado.pergunta;
        if (papel === "jogador" && m.estado.fase === "leitura" && p && recebido < p.n) {
          recebido = p.n;
          ws.send(JSON.stringify({ t: "recebi", n: p.n }));
        }
        aoEstado(m.estado, m.voce);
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
    timer = setTimeout(abrir, Math.min(5000, 400 * 2 ** tentativas));
  };
  abrir();
  // Depois da primeira conexão, nunca mais pedir para criar: só voltar.
  const semCriar = () => { criar = false; };
  setTimeout(semCriar, 3000);

  return {
    enviar(msg) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(msg)); },
    agora: () => Date.now() + offset,
    fechar() { vivo = false; clearTimeout(timer); clearInterval(ping); try { ws.close(); } catch { /* ok */ } },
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

// Quem Sabe, Sobe!: escolhe a tela pelo endereço.
//   ?tv          palco (TV, computador ou tablet)
//   ?semtv       cria uma sala sem TV (cada celular mostra tudo)
//   ?sala=ABCD   controle no celular
//   ?demo        demonstração no celular: sala no próprio navegador, com robôs
//   ?demo=tv     demonstração na TV: só robôs, começa sozinha
//   (nada)       página inicial
import { iniciarTV } from "./tv.js";
import { iniciarCelular, iniciarInicio } from "./celular.js";

window.__qssOk = true;
const q = new URLSearchParams(location.search);
const raiz = document.getElementById("raiz");
const sala = (q.get("sala") || "").toUpperCase();
if (q.has("demo")) {
  // A demonstração carrega o motor da sala só quando pedida (jogo/demo.js chama as telas).
  const s = document.createElement("script");
  s.type = "module";
  s.src = "jogo/demo.js";
  document.head.appendChild(s);
} else if (q.has("tv")) iniciarTV(raiz);
else if (q.has("semtv")) iniciarCelular(raiz, "", { criar: true });
else if (/^[A-Z]{4}$/.test(sala)) iniciarCelular(raiz, sala);
else iniciarInicio(raiz);

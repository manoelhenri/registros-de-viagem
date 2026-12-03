// Entrada do modo demonstração (?demo e ?demo=tv). Ver jogo/local.js.
import { WebSocketLocal, encherDeRobos } from "./local.js";
import { iniciarTV } from "../tv.js";
import { iniciarCelular } from "../celular.js";

window.__qssWebSocketLocal = WebSocketLocal;
const raiz = document.getElementById("raiz");
if (new URLSearchParams(location.search).get("demo") === "tv") {
  iniciarTV(raiz);
  encherDeRobos(4, true);
} else {
  iniciarCelular(raiz, "DEMO", { criar: true });
  encherDeRobos(3, false);
}

// Arte 2.0 (em teste): bonecos de massinha renderizados no Blender, em folhas de sprite a 12 qps.
// Só liga com ?arte=2 no endereço (ou localStorage qss_arte = "2"); sem isso o jogo usa os desenhos
// em vetor de personagens.js, como sempre. ES2019 (TVs Samsung 2019 a 2021): nada de ?. ou ??.
//
// Cada folha é uma fileira de quadros recortados pela mesma caixa (arte/quem-sabe-sobe/animar_elenco.py).
// O índice (arte2/folhas.js) diz onde a caixa fica dentro do quadro inteiro, para os pés de todas as
// ações caírem no mesmo lugar. A animação é só CSS: background-position com steps(n), sem JavaScript
// por quadro, então a interface continua a 60 qps e a arte troca de quadro a cada 83 ms.
import { FOLHAS } from "./arte2/folhas.js";

const QPS = 12;
const PES = 436; // linha dos pés dentro do quadro de 360x480
const ALTURA_REF = 280; // altura de um boneco médio no quadro; "tamanho" do jogo vale isto

function ligado() {
  try {
    if (/[?&]arte=2(&|$)/.test(location.search)) return true;
    return localStorage.getItem("qss_arte") === "2";
  } catch (e) {
    return false;
  }
}
export const ARTE2 = typeof location !== "undefined" && ligado();

const ID = { pastel: "pastelzinho" };
// pose do jogo -> ação da folha (e se repete)
const ACAO = {
  parado: ["entrada", false, true],
  correndo: ["entrada", false],
  entrada: ["entrada", false],
  comemorando: ["acertou", true],
  acertou: ["acertou", true],
  errou: ["errou", true],
  sabotado: ["sabotado", true],
  vitoria: ["vitoria", true],
  celebra: ["celebra", true],
};

const criadas = {};
function regra(chave, n, w) {
  if (criadas[chave]) return;
  criadas[chave] = true;
  let estilo = document.getElementById("qss-folhas");
  if (!estilo) {
    estilo = document.createElement("style");
    estilo.id = "qss-folhas";
    estilo.textContent = ".folha{position:relative;display:block;pointer-events:none}.folha>i{position:absolute;display:block;background-repeat:no-repeat}";
    document.head.appendChild(estilo);
  }
  estilo.textContent += "@keyframes " + chave + "{from{background-position:0 0}to{background-position:-" + w + "px 0}}";
}

/** HTML do boneco em sprite, ou null se não houver folha (o chamador cai no desenho em vetor). */
export function sprite(id, pose, tamanho) {
  if (!ARTE2) return null;
  const quem = ID[id] || id;
  const a = ACAO[pose] || ACAO.parado;
  const k = quem + "-" + a[0];
  const m = FOLHAS[k];
  if (!m) return null;
  const esc = tamanho / ALTURA_REF;
  const w = Math.round(m.w * esc), h = Math.round(m.h * esc);
  const caixaW = Math.round(m.quadroW * esc), caixaH = Math.round(PES * esc);
  const fundo = "background-image:url(arte2/" + k + ".webp);background-size:" + w * m.quadros + "px " + h + "px;";
  let anim;
  if (a[2]) {
    // parado: último quadro da entrada, sem animação
    anim = "background-position:-" + w * (m.quadros - 1) + "px 0;";
  } else {
    const chave = "f-" + k + "-" + w;
    if (a[1]) {
      regra(chave, m.quadros, w * m.quadros);
      anim = "animation:" + chave + " " + (m.quadros / QPS).toFixed(3) + "s steps(" + m.quadros + ") infinite;";
    } else {
      // uma vez só, parando no último quadro
      regra(chave + "-u", m.quadros - 1, w * (m.quadros - 1));
      anim = "animation:" + chave + "-u " + ((m.quadros - 1) / QPS).toFixed(3) + "s steps(" + (m.quadros - 1) + ") 1 forwards;";
    }
  }
  const x = Math.round(m.x * esc), y = Math.round(m.y * esc);
  return '<div class="boneco folha pose-' + pose + '" style="width:' + caixaW + "px;height:" + caixaH + 'px" aria-hidden="true">' +
    '<i style="left:' + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px;" + fundo + anim + '"></i></div>';
}

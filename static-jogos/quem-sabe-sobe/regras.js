// Regras do Quem Sabe, Sobe!: constantes e contas puras, sem tela e sem rede.
// Usado pelas telas (TV e celular) e pelo servidor das salas (salas/src/palco.js),
// então tempos, pontos e nomes nunca divergem entre as duas pontas.

export const PERSONAGENS = ["jandir", "bibi", "pastel", "caju", "rainha", "dj"];
export const CARTAS = ["gosma", "gelo", "bombinhas", "traca", "meio"];

export const NOMES_PERSONAGEM = {
  jandir: "Seu Jandir",
  bibi: "Dona Bibi",
  pastel: "Pastelzinho",
  caju: "Capitã Caju",
  rainha: "Rainha da Micareta",
  dj: "DJ Brega",
};

export const COR_PERSONAGEM = {
  jandir: "#3A86FF",
  bibi: "#2DC653",
  pastel: "#FFBE0B",
  caju: "#FB5607",
  rainha: "#E63946",
  dj: "#8338EC",
};

export const CARTA_INFO = {
  gosma: { nome: "Gosma", icone: "🟢", desc: "Cobre a tela do alvo de meleca. Ele tem que raspar pra ver.", alvo: true },
  gelo: { nome: "Gelo", icone: "🧊", desc: "Congela os botões do alvo. Ele tem que quebrar o gelo.", alvo: true },
  bombinhas: { nome: "Bombinhas", icone: "💥", desc: "As respostas do alvo pulam de lugar.", alvo: true },
  traca: { nome: "Traça", icone: "🦋", desc: "Traças comem as letras das respostas do alvo.", alvo: true },
  meio: { nome: "Meio a meio", icone: "✂️", desc: "Some com duas respostas erradas. Só pra você.", alvo: false },
};

export const TEMPO = {
  intro: 7000,
  portas: 15000,
  leitura: 4000,
  /** Espera extra máxima pelos "recebi" dos celulares antes de abrir a resposta. */
  folgaRecebi: 2000,
  resposta: 15000,
  revelacao: 5500,
  placar: 5000,
  desafio: 35000,
  desafioRev: 7000,
  piramideIntro: 6500,
  piramide: 7000,
  piramideRev: 3200,
  /** Sala parada por 2 horas é apagada. */
  limpeza: 2 * 60 * 60 * 1000,
};

export const TOTAL_PERGUNTAS = 9;
export const PERGUNTAS_POR_RODADA = 3;
export const DEGRAUS = 10;
export const MAX_RELAMPAGO = 15;
export const MAX_JOGADORES = 6;
export const MAX_CARTAS = 3;
export const MAX_SABOTAGENS_POR_ALVO = 2;

export function rodadaDa(perguntaN) {
  return Math.min(3, Math.ceil(perguntaN / PERGUNTAS_POR_RODADA));
}

/** 500 por acertar + até 500 pela rapidez. Rodada 3 vale o dobro. */
export function pontosResposta(acertou, ms, dobro) {
  if (!acertou) return 0;
  const restante = Math.max(0, TEMPO.resposta - ms) / TEMPO.resposta;
  const base = 500 + Math.round((500 * restante) / 10) * 10;
  return dobro ? base * 2 : base;
}

/** 250 por item na posição certa, mais 500 se acertar tudo. */
export function pontosDesafio(acertos) {
  return acertos * 250 + (acertos === 4 ? 500 : 0);
}

/** Quem está na frente começa a pirâmide alguns degraus acima. */
export function degrauInicial(pontos, maiorPontuacao) {
  if (maiorPontuacao <= 0) return 0;
  return Math.round((3 * pontos) / maiorPontuacao);
}

export function embaralhar(lista, aleatorio = Math.random) {
  const a = lista.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(aleatorio() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

export function sortear(lista, aleatorio = Math.random) {
  return lista[Math.floor(aleatorio() * lista.length)];
}

/** Ordem final: degrau na pirâmide e, no empate, pontos. */
export function ranking(jogadores) {
  return jogadores.slice().sort((a, b) => b.degrau - a.degrau || b.pontos - a.pontos);
}

/** Falas do apresentador, Clóvis Holofote. */
export const FALAS = {
  intro: ["Boa noite, auditório! Quem sabe, sobe!", "Luzes, câmera e conhecimento! Vamos começar!"],
  portas: [
    "Escolham uma porta! E guardem uma maldade pros amigos...",
    "Três portas e uma surpresa. Votem rápido!",
    "Hora de escolher o assunto. Cartas na mão, hein?",
  ],
  dobro: ["Última rodada: cada pergunta vale o DOBRO!"],
  leitura: ["Atenção pra pergunta...", "Valendo!", "Olho na tela!"],
  revelacaoBoa: ["Que cabeça!", "Sabe tudo!", "É disso que o povo gosta!"],
  revelacaoRuim: ["Ninguém acertou! Que vergonha, auditório!", "Ixi... zerou geral!"],
  desafio: ["Desafio relâmpago! Coloquem tudo em ordem!"],
  piramideIntro: ["Chegou a hora da Pirâmide! Quem estava na frente sai na vantagem."],
  piramide: ["Sobe quem sabe!", "Rápido! O mais veloz sobe dois degraus!", "Pé na escada!"],
  podio: ["Temos um campeão! Palmas pra ele!"],
};

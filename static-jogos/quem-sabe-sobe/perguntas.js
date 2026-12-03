// Perguntas do Quem Sabe, Sobe! A primeira opção de cada pergunta é a certa; o servidor
// das salas (salas/src/palco.js) embaralha antes de mandar para os celulares.
// Ao incluir pergunta: confira o fato, 4 opções diferentes, a certa em primeiro.

export const CATEGORIAS = {
  brasil: {
    nome: "Brasilzão",
    icone: "🇧🇷",
    relacionadas: ["geografia", "historia", "comida"],
    perguntas: [
      ["Em que ano Brasília foi inaugurada?", ["1960", "1954", "1964", "1950"]],
      ["Quantos estados tem o Brasil, sem contar o Distrito Federal?", ["26", "27", "25", "24"]],
      ["Qual é o maior estado brasileiro em área?", ["Amazonas", "Pará", "Mato Grosso", "Minas Gerais"]],
      ["Quem proclamou a Independência do Brasil, em 1822?", ["Dom Pedro I", "Dom Pedro II", "Tiradentes", "Deodoro da Fonseca"]],
      ["Qual cidade é chamada de \"Terra da Garoa\"?", ["São Paulo", "Curitiba", "Porto Alegre", "Florianópolis"]],
      ["Qual é o estado mais populoso do Brasil?", ["São Paulo", "Minas Gerais", "Rio de Janeiro", "Bahia"]],
    ],
  },
  geografia: {
    nome: "Pelo Mapa",
    icone: "🗺️",
    relacionadas: ["brasil", "animais", "ciencia"],
    perguntas: [
      ["Qual é o ponto mais alto do Brasil?", ["Pico da Neblina", "Pico da Bandeira", "Monte Roraima", "Pico das Agulhas Negras"]],
      ["Bonito, famosa pelo ecoturismo, fica em qual estado?", ["Mato Grosso do Sul", "Goiás", "Mato Grosso", "Tocantins"]],
      ["Fernando de Noronha pertence a qual estado?", ["Pernambuco", "Rio Grande do Norte", "Paraíba", "Ceará"]],
      ["Qual é o maior bioma do Brasil?", ["Amazônia", "Cerrado", "Mata Atlântica", "Caatinga"]],
      ["Qual é o maior rio do Brasil em volume de água?", ["Amazonas", "São Francisco", "Paraná", "Tocantins"]],
      ["Em que estado ficam os Lençóis Maranhenses?", ["Maranhão", "Piauí", "Ceará", "Bahia"]],
    ],
  },
  musica: {
    nome: "Solta o Som",
    icone: "🎤",
    relacionadas: ["anos90", "tv", "brasil"],
    perguntas: [
      ["Quem compôs \"Garota de Ipanema\" com Vinicius de Moraes?", ["Tom Jobim", "Chico Buarque", "João Gilberto", "Toquinho"]],
      ["Qual dupla gravou \"Evidências\" em 1990?", ["Chitãozinho & Xororó", "Zezé Di Camargo & Luciano", "Leandro & Leonardo", "João Paulo & Daniel"]],
      ["Luiz Gonzaga ficou conhecido como o Rei do quê?", ["Baião", "Xote", "Samba", "Frevo"]],
      ["Qual banda gravou \"Pelados em Santos\"?", ["Mamonas Assassinas", "Raimundos", "Skank", "Os Paralamas do Sucesso"]],
      ["De que país veio o reggae?", ["Jamaica", "Cuba", "Estados Unidos", "Brasil"]],
      ["O axé music nasceu em qual cidade?", ["Salvador", "Recife", "Fortaleza", "Rio de Janeiro"]],
    ],
  },
  futebol: {
    nome: "Bola na Rede",
    icone: "⚽",
    relacionadas: ["anos90", "historia", "geografia"],
    perguntas: [
      ["Quantas Copas do Mundo a seleção brasileira já venceu?", ["5", "4", "6", "3"]],
      ["Em que ano o Brasil ganhou sua primeira Copa do Mundo?", ["1958", "1962", "1950", "1970"]],
      ["A Copa de 2002 foi disputada na Coreia do Sul e em qual outro país?", ["Japão", "China", "Tailândia", "Austrália"]],
      ["Qual jogador ficou conhecido como \"Rei do Futebol\"?", ["Pelé", "Garrincha", "Zico", "Ronaldo"]],
      ["Quantos jogadores cada time tem em campo numa partida de futebol?", ["11", "10", "12", "9"]],
      ["Qual seleção venceu o Brasil por 7 a 1 na Copa de 2014?", ["Alemanha", "Holanda", "Argentina", "Espanha"]],
    ],
  },
  ciencia: {
    nome: "Cabeça de Cientista",
    icone: "🧪",
    relacionadas: ["animais", "geografia", "comida"],
    perguntas: [
      ["Qual planeta é conhecido como planeta vermelho?", ["Marte", "Júpiter", "Vênus", "Mercúrio"]],
      ["Quantos ossos tem o corpo humano adulto?", ["206", "186", "226", "212"]],
      ["Qual gás as plantas absorvem na fotossíntese?", ["Gás carbônico", "Oxigênio", "Nitrogênio", "Hélio"]],
      ["Qual é o símbolo químico do ouro?", ["Au", "Ag", "Or", "Go"]],
      ["Qual é o maior planeta do Sistema Solar?", ["Júpiter", "Saturno", "Netuno", "Terra"]],
      ["A que temperatura a água ferve ao nível do mar?", ["100 °C", "90 °C", "120 °C", "80 °C"]],
    ],
  },
  comida: {
    nome: "Panela no Fogo",
    icone: "🍲",
    relacionadas: ["brasil", "geografia", "tv"],
    perguntas: [
      ["O acarajé é um prato típico de qual estado?", ["Bahia", "Pernambuco", "Maranhão", "Sergipe"]],
      ["O pão de queijo é típico de qual estado?", ["Minas Gerais", "Goiás", "São Paulo", "Paraná"]],
      ["O tacacá é um prato típico de qual região?", ["Norte", "Nordeste", "Sul", "Centro-Oeste"]],
      ["O brigadeiro ganhou esse nome em homenagem a quem?", ["Eduardo Gomes", "Duque de Caxias", "Santos Dumont", "Getúlio Vargas"]],
      ["Qual é o ingrediente principal do guacamole?", ["Abacate", "Tomate", "Pepino", "Pimentão"]],
      ["A feijoada tradicional é feita com qual feijão?", ["Preto", "Carioca", "Branco", "Fradinho"]],
    ],
  },
  tv: {
    nome: "Plim Plim",
    icone: "📺",
    relacionadas: ["musica", "anos90", "comida"],
    perguntas: [
      ["Quem apresentou o \"Domingão\" de 1989 a 2021?", ["Faustão", "Gugu", "Luciano Huck", "Silvio Santos"]],
      ["Como se chamava a vilã de Adriana Esteves em \"Avenida Brasil\"?", ["Carminha", "Nazaré", "Odete Roitman", "Flora"]],
      ["Em \"O Clone\", quem interpretou a personagem Jade?", ["Giovanna Antonelli", "Deborah Secco", "Juliana Paes", "Letícia Sabatella"]],
      ["O quadro \"Porta da Esperança\" era de qual programa?", ["Programa Silvio Santos", "Domingão do Faustão", "Caldeirão do Huck", "Domingo Legal"]],
      ["Qual apresentadora ficou conhecida como \"Rainha dos Baixinhos\"?", ["Xuxa", "Angélica", "Eliana", "Mara Maravilha"]],
      ["No seriado \"Chaves\", qual personagem vivia dentro de um barril?", ["Chaves", "Kiko", "Seu Madruga", "Chiquinha"]],
    ],
  },
  anos90: {
    nome: "Túnel do Tempo",
    icone: "📼",
    relacionadas: ["musica", "futebol", "tv"],
    perguntas: [
      ["Em que ano o Real entrou em circulação?", ["1994", "1990", "1996", "1992"]],
      ["Qual bichinho virtual japonês virou febre no fim dos anos 90?", ["Tamagotchi", "Furby", "Pokémon", "Game Boy"]],
      ["Em que país o Brasil conquistou o tetra, em 1994?", ["Estados Unidos", "França", "Itália", "México"]],
      ["Qual série infantil da TV Cultura, de 1994, se passava num castelo?", ["Castelo Rá-Tim-Bum", "Mundo da Lua", "TV Colosso", "Glub Glub"]],
      ["Qual console a Sony lançou em 1994?", ["PlayStation", "Mega Drive", "Super Nintendo", "Nintendo 64"]],
      ["Em que ano morreu o piloto Ayrton Senna?", ["1994", "1992", "1996", "1990"]],
    ],
  },
  animais: {
    nome: "Bicharada",
    icone: "🦜",
    relacionadas: ["ciencia", "geografia", "comida"],
    perguntas: [
      ["Qual é o maior mamífero do mundo?", ["Baleia-azul", "Elefante-africano", "Girafa", "Tubarão-baleia"]],
      ["Quantas patas tem uma aranha?", ["8", "6", "10", "12"]],
      ["O tuiuiú, símbolo do Pantanal, é um...", ["Pássaro", "Peixe", "Réptil", "Macaco"]],
      ["Qual é o animal terrestre mais rápido?", ["Guepardo", "Leão", "Cavalo", "Avestruz"]],
      ["O mico-leão-dourado vive em qual bioma?", ["Mata Atlântica", "Caatinga", "Pampa", "Pantanal"]],
      ["Qual destes animais é um mamífero?", ["Golfinho", "Tubarão", "Pinguim", "Jacaré"]],
    ],
  },
  historia: {
    nome: "Era uma Vez",
    icone: "📜",
    relacionadas: ["brasil", "futebol", "anos90"],
    perguntas: [
      ["Em que ano a frota de Pedro Álvares Cabral chegou ao Brasil?", ["1500", "1492", "1530", "1498"]],
      ["Qual princesa assinou a Lei Áurea?", ["Isabel", "Leopoldina", "Maria", "Teresa Cristina"]],
      ["Em que ano foi assinada a Lei Áurea?", ["1888", "1822", "1889", "1871"]],
      ["Quem foi o primeiro presidente do Brasil?", ["Deodoro da Fonseca", "Floriano Peixoto", "Getúlio Vargas", "Prudente de Morais"]],
      ["Em que ano o ser humano pisou na Lua pela primeira vez?", ["1969", "1965", "1972", "1961"]],
      ["Qual foi a primeira capital do Brasil?", ["Salvador", "Rio de Janeiro", "São Paulo", "Recife"]],
    ],
  },
};

export const PRIMEIRAS_PORTAS = ["brasil", "musica", "futebol", "animais"];

export const DESAFIOS = [
  {
    enunciado: "Coloque em ordem, do mais antigo ao mais recente",
    rotulos: ["mais antigo", "mais recente"],
    itens: [["Chegada de Cabral", "1500"], ["Independência", "1822"], ["Proclamação da República", "1889"], ["Inauguração de Brasília", "1960"]],
  },
  {
    enunciado: "Coloque os planetas em ordem, do menor ao maior",
    rotulos: ["menor", "maior"],
    itens: [["Mercúrio", "4.879 km"], ["Marte", "6.779 km"], ["Terra", "12.742 km"], ["Júpiter", "139.820 km"]],
  },
  {
    enunciado: "Coloque os estados em ordem de área, do menor ao maior",
    rotulos: ["menor", "maior"],
    itens: [["Sergipe", "~22 mil km²"], ["Rio de Janeiro", "~44 mil km²"], ["Paraná", "~199 mil km²"], ["Amazonas", "~1,56 mi km²"]],
  },
  {
    enunciado: "Ordene as Copas que o Brasil venceu, da mais antiga à mais recente",
    rotulos: ["mais antiga", "mais recente"],
    itens: [["Suécia", "1958"], ["Chile", "1962"], ["México", "1970"], ["Estados Unidos", "1994"]],
  },
  {
    enunciado: "Coloque os bichos em ordem de peso, do mais leve ao mais pesado",
    rotulos: ["mais leve", "mais pesado"],
    itens: [["Beija-flor", "~4 g"], ["Gato", "~4 kg"], ["Cavalo", "~500 kg"], ["Elefante", "~6 t"]],
  },
  {
    enunciado: "Coloque em ordem, do mais antigo ao mais recente",
    rotulos: ["mais antigo", "mais recente"],
    itens: [["Primeira transmissão de rádio no Brasil", "1922"], ["Primeira TV no Brasil", "1950"], ["Plano Real", "1994"], ["Pix", "2020"]],
  },
];

/** Pirâmide final: perguntas rápidas de duas opções. A primeira é a certa. */
export const RELAMPAGO = [
  ["O Sol é uma estrela ou um planeta?", ["Estrela", "Planeta"]],
  ["Brasília fica no Centro-Oeste ou no Sudeste?", ["Centro-Oeste", "Sudeste"]],
  ["Para a botânica, o tomate é fruto ou legume?", ["Fruto", "Legume"]],
  ["O que chegou primeiro ao Brasil: rádio ou televisão?", ["Rádio", "Televisão"]],
  ["A baleia é peixe ou mamífero?", ["Mamífero", "Peixe"]],
  ["Como o rio São Francisco é apelidado?", ["Velho Chico", "Velho Rio"]],
  ["A água congela a 0 °C ou a 10 °C?", ["0 °C", "10 °C"]],
  ["O Cristo Redentor fica em qual cidade?", ["Rio de Janeiro", "São Paulo"]],
  ["Quem tem mais patas: aranha ou formiga?", ["Aranha", "Formiga"]],
  ["Na seleção, Pelé ficou famoso com qual camisa?", ["10", "9"]],
  ["O morcego é ave ou mamífero?", ["Mamífero", "Ave"]],
  ["Quem nasce no Paraná é...", ["Paranaense", "Paraense"]],
  ["Quem nasce no Pará é...", ["Paraense", "Paranaense"]],
  ["Qual é a capital da Bahia?", ["Salvador", "Recife"]],
  ["Quantos dias tem um ano bissexto?", ["366", "365"]],
  ["Quantas cavidades tem o coração humano?", ["4", "2"]],
  ["O que pesa mais: 1 kg de algodão ou 1 kg de ferro?", ["Pesam igual", "O ferro"]],
  ["O chocolate é feito de quê?", ["Cacau", "Café"]],
  ["Quantas pernas tem o Saci-pererê?", ["Uma", "Duas"]],
  ["A Copa de 2014 foi em qual país?", ["Brasil", "Rússia"]],
  ["Tradicionalmente, quantas cores tem o arco-íris?", ["7", "9"]],
  ["Qual é a capital do Amazonas?", ["Manaus", "Belém"]],
  ["O pinguim consegue voar?", ["Não", "Sim"]],
  ["O Brasil fica em qual continente?", ["América do Sul", "América Central"]],
];

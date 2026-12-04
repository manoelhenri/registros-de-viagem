# Quem Sabe, Sobe! 2.0: roteiro de câmera e reações

Complemento 3 do plano: câmera para cada momento da partida, com os personagens reagindo ao que
**de fato** aconteceu na sala (nada de reação sorteada que contradiz o placar).

## Princípios

1. **A TV é um palco de 1920x1080 fixo** (`tv.js`). "Câmera" aqui é o enquadramento do cenário
   pré-renderizado e o movimento 2D dele no navegador (zoom, deslocamento, corte), nunca 3D em
   tempo real: as TVs de 2019 a 2021 não aguentam WebGL pesado.
2. **Arte a 12 qps, interface a 60 qps.** Sprites trocam de quadro a cada 83 ms; o movimento da
   câmera (transform no canvas ou CSS) e os textos andam liso. É o que dá o ar de stop-motion sem
   travar a leitura.
3. **Todo movimento cabe no tempo da fase** do `regras.js` (`TEMPO`). A câmera nunca atrasa o jogo:
   se a fase acabar antes da animação, corta para a próxima.
4. **Reação = evento do servidor.** As reações abaixo saem de campos que o `publico()` já manda
   (`revelacao.respostas`, `ataques`, `pontos`, `pir`), comparando o estado novo com o anterior.
5. **Ninguém lê com a câmera mexendo.** Durante a leitura e a resposta, a câmera fica parada.

## Ações dos personagens (sprites)

Renderizadas por `arte/quem-sabe-sobe/animar_elenco.py` (quadros a 12 qps, folha WebP transparente):

| Ação | Quadros | Repete | Quando entra |
|---|---|---|---|
| `parado` | 1 (por enquanto) | sim | fundo de qualquer momento |
| `entrada` | 18 (1,5 s) | não | camarim, ao escolher o personagem; abertura |
| `acertou` | 8 | sim | revelação, para quem acertou |
| `errou` | 12 | sim | revelação, para quem errou ou não respondeu |
| `vitoria` | 12 | sim | topo da pirâmide e placar (líder) |
| `celebra` | 24 (2 s) | sim | pódio: comemoração própria do vencedor |

Expressões: em `errou` o rosto fica triste (olhar para o chão, sobrancelha de preocupado, boca em
arco para baixo); em `acertou`, `vitoria` e `celebra`, boca mais aberta e sobrancelha erguida.

Comemoração própria (`celebra`): Jandir dá uma volta no lugar com o punho no alto (a outra mão
no bigode); Bibi rebola com as mãos abanando; Capitã Caju bate continência e estufa o peito;
Rainha sambando com os braços alternando; DJ arranha o disco e aponta para o alto; Zeca
decola como um foguete; Faísca dá soco no ar com a lâmpada acesa; Pastelzinho pula girando e o
chapéu voa.

Próximas ações: `sabotado` (uma por carta: gelo, gosma, traças) e `pensando` (respirando,
olhando a pergunta).

### Clóvis

Fica atrás do púlpito. Quatro gestos do braço livre (`QSS_GESTO`): `aceno` (abertura, despedida),
`aponta` ("Valendo!", pergunta), `comemora` (virada, vitória, todos acertaram) e `espanto`
(sabotagem, ninguém acertou). A cabeça não mexe entre gestos, então as quatro bocas são recortes
pequenos por cima de qualquer gesto (`clovis_camadas.py`), trocados pela linha do tempo da fala.
O gesto é escolhido pelo gatilho da fala (o mesmo nome de `falas_clovis.json`).

## Momento a momento

Tempos entre parênteses: duração da fase no `regras.js`.

### Abertura (`intro`, 13 s)
- **Plano 1 (0 a 2 s):** cortina fechada, luzes da faixa de lâmpadas acendendo da esquerda para a
  direita (sequência na interface, não no render).
- **Plano 2 (2 a 4 s):** cortina abre; o canhão-chapéu do Clóvis acende primeiro (brilho por cima
  do sprite); zoom lento de 1,0 para 1,08 no Clóvis.
- **Plano 3 (4 a 13 s):** Clóvis fala as três falas da abertura com a boca trocada pela
  `sincronia.py`. Os bonecos da sala entram um por um com `entrada`, em ordem de chegada, a cada
  0,6 s, lado a lado sobre o tablado.

### Camarim (lobby)
- Câmera parada, plano aberto do camarim: espelho com lâmpadas, araras e um tablado por vaga.
- Ao escolher um personagem: corte para a vaga dele com `entrada` (1,5 s) e a frase de apresentação
  do personagem; volta ao plano aberto. Duas escolhas ao mesmo tempo entram em fila de 0,8 s.
- Quem sai libera a vaga: o boneco sai de cena (deslize para fora, 0,3 s) e a vaga apaga.

### Portas (`portas`, 15 s)
- Plano do corredor já posicionado nas quatro portas (nada de caminhada longa: crítica [WP] do
  benchmark). Travelling lateral de 4% em 15 s, só para não ficar parado.
- Cada voto acende a placa da porta com o rosto do jogador. Nos últimos 3 s, zoom de 1,0 para 1,1 na
  porta que está ganhando; empate: a câmera fica no meio.
- Vencedora: a porta abre (6 quadros) e corte direto para a sala do tema.

### Sala do tema e leitura (`leitura`, 3 a 6,5 s)
- **Uma sala de uma cor só por família de temas** (benchmark, item 2), com o material do kit que
  combina com a família. Plano fixo, pergunta em branco no alto, sem caixa.
- Câmera parada. Os bonecos ficam no chão em `parado`. Clóvis lê em voz alta só com a opção ligada.

### Resposta (`resposta`, 15 s ou 25 s no modo família)
- Plano de cima (benchmark, item 3): as quatro alternativas como placas creme com moldura dourada
  no chão; os bonecos em volta, **sem mostrar quem escolheu o quê** (a escolha é segredo até a
  revelação; o servidor só conta quem já respondeu).
- Quem respondeu ganha um "✓" na placa do jogador. Sabotagem: o efeito aparece no boneco do alvo
  (gelo, gosma, traças) e o nome de quem atacou aparece por 1,5 s.

### Revelação (`revelacao`, 4,5 s)
- **0 a 1,5 s:** cada boneco **anda até a placa que o jogador escolheu** (deslize de 0,6 s com o
  quadro de passo), em ordem de quem respondeu primeiro.
- **1,5 a 2,2 s:** a placa certa acende; as outras apagam.
- **2,2 a 4,5 s:** quem acertou faz `acertou`, quem errou ou não respondeu faz `errou`. Os pontos
  sobem nas placas dos jogadores.
- Reações e falas do Clóvis a partir de `revelacao.respostas`:
  - todos acertaram: zoom out leve e fala de "sala inteira sabia";
  - ninguém acertou: câmera fica no Clóvis, fala `revelacaoRuim`;
  - só um acertou: zoom de 1,0 para 1,15 nesse boneco;
  - quem foi sabotado e acertou mesmo assim: destaque com fala própria (evento: está em
    `ataques` como alvo e acertou).

### Placar (`placar`, 5 s, fim de cada rodada)
- Pilhas de moedas atrás de medalhões com o rosto (benchmark, item 6), subindo da esquerda para a
  direita. Quem **passou alguém** (posição nova menor que a anterior) faz `acertou`; quem caiu de
  posição, `errou`. O líder fica com o canhão de luz do Clóvis apontado para ele (cone por cima).

### Desafio (`desafio`, 35 s; `desafio_rev`, 7 s)
- Plano fixo com a interface do desafio grande; os bonecos pequenos embaixo. Na revelação, mesma
  lógica de `acertou`/`errou` por jogador.

### Pirâmide (`piramide_intro`, 6,5 s; `piramide`, 7 s; `piramide_rev`, 3,2 s)
- **Intro:** câmera parte da base e sobe até o topo em 4 s (deslocamento vertical do cenário),
  volta para enquadrar todos; cada boneco entra no degrau de largada com `entrada`.
- **Pergunta:** câmera parada enquadrando do degrau mais baixo ocupado ao mais alto + 2.
- **Revelação:** quem sobe pula para o degrau novo (o pulo de `entrada` a partir do quadro 6);
  quem ficou faz `errou`. A câmera acompanha o líder (deslocamento de 0,5 s).
- A 2 degraus do topo, fala de "quase no topo" (já gravada) e zoom 1,1 no líder.

### Pódio (`podio`)
- Corte para o pódio: cilindro vermelho de purpurina para o vencedor, os outros em volta (benchmark,
  item 8), confete na interface.
- Vencedor faz `celebra` (a comemoração própria do personagem); os outros `acertou` em meia
  velocidade. Clóvis em `comemora` com a fala de vitória.

## O que falta medir

- Memória decodificada de uma sala cheia (6 personagens x 5 ações) contra o limite de 96 MB.
- Tempo de troca de quadro com 6 sprites na Samsung 2019 (Chromium 63).

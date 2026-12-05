# Quem Sabe, Sobe! 2.0: registro de execução

Diário das etapas: o que foi feito, como foi testado, decisões e pendências. Mais recente em cima.
"Teste real" = rodou de verdade (Node, navegador automatizado ou wrangler local). "Simulação" =
modelo com hipóteses declaradas, não gente jogando.

## 4/12/2026 (fim da noite): Clóvis novo e palco claro na TV

Aprovado pelo dono ("siga").

- **Clóvis 2.0 na TV** (com `?arte=2`): `clovis_camadas.py` gera os quatro gestos recortados, a
  fileira de bocas e `arte2/clovis.js`. O gesto muda pela fase (`gestoDoClovis()`): aponta na
  leitura e na abertura da Pirâmide, comemora na revelação, no desafio e no placar, espanto quando
  ninguém acertou, aceno no resto. Enquanto o balão aparece, a boca troca a 12 qps só com CSS.
- **Palco claro** com a chave: fundo lilás e rosa, piso creme, brilhos dourados; títulos e dicas
  que ficam direto sobre o fundo passaram para tinta escura (eram brancos).
- **Teste real** (Playwright com relógio acelerado, `?demo=tv&arte=2`): partida inteira, das
  12 fases da intro ao pódio, com captura de cada uma; nenhum erro de JavaScript. Campeã no pódio
  com a comemoração própria. 18 testes do motor passando; ES2019 conferido.
- Pendências: portas ainda roxas escuras (destoam do palco claro, mas leem bem), lobby não
  conferido com a arte nova (precisa do servidor local), celular segue no vetor.

## 4/12/2026 (noite): reação de sabotado e bonecos novos na TV de verdade

Aprovado pelo dono ("continue").

- **Ação `sabotado`** (12 quadros): treme e encolhe com as mãos na cabeça e cara de preocupado; o
  efeito da carta (gelo, gosma, traças) continua vindo por cima, na interface. Pastelzinho também.
- **Ligado no jogo, atrás de chave:** `arte2.js` + `arte2/` (48 folhas WebP + `folhas.js`, 4 MB).
  `boneco()` em `personagens.js` usa a folha quando `?arte=2` está no endereço e o tamanho é de TV
  (120 px ou mais); sem a chave, nada muda. Animação só com CSS (`steps()`), sem JavaScript por
  quadro. Poses novas no `tv.js`: `acertou`/`errou` na revelação, `vitoria` para o líder no
  placar, `celebra` para o campeão no pódio; o vetor cai na pose parecida (`POSE_VETOR`).
- **Teste real** (Playwright, 1920x1080, `?demo=tv&arte=2`, 48 s de partida com robôs): bonecos
  novos na fila da TV em todas as fases, quem errou com cara triste na revelação, pés no pedestal,
  sem erro de JavaScript (o único erro do console é a fonte do Google bloqueada no ambiente).
  ES2019 conferido com acorn nos quatro arquivos; 18 testes do motor passando; `npm run
  build:jogos` copia `arte2/`.
- Camarim com o botão "Sabotado".
- Ainda no vetor: Clóvis na TV (as camadas dele existem, falta ligar), cenário de fundo da TV
  (ainda o roxo escuro antigo) e o celular.

## 4/12/2026 (fim de tarde): expressões, comemoração própria, Pastelzinho e gestos do Clóvis

Aprovado pelo dono ("pode seguir").

- **Expressões:** em `errou` o rosto fica triste em todos (olhar para o chão, sobrancelha de
  preocupado, boca em arco para baixo; a Bibi faz bico com o batom); em `acertou`, `vitoria` e
  `celebra`, boca mais aberta e sobrancelha erguida.
- **Pulo da entrada** 50% mais alto.
- **Comemoração própria** (`celebra`, 24 quadros, 2 s): uma por personagem (ver
  `docs/QSS-2-CAMERA.md`).
- **Pastelzinho** entrou nas cinco ações (`pastelzinho_b.py` com `QSS_ACAO`, chaves próprias; na
  comemoração pula girando e o chapéu voa) e no camarim, com o mesmo enquadramento do elenco.
- **Clóvis:** quatro gestos do braço livre (`QSS_GESTO`: aceno, aponta, comemora, espanto) e
  `clovis_camadas.py`, que recorta as bocas como camadas pequenas por cima de qualquer gesto.
- Nova leva: 8 personagens x 5 ações = 592 quadros (~55 min). **40 folhas = 149,5 MB
  decodificados** (3,4 MB em disco). Por fase: revelação de 6 jogadores ~23 MB, camarim com os 8 na
  entrada ~48 MB, pódio ~15 MB. **Regra para o jogo: carregar só as folhas da fase e soltar ao
  sair** (com tudo carregado de uma vez passaria dos 96 MB).
- Camarim atualizado (8 personagens, botão de comemoração): 6 folhas, 38,3 MB, interface a 58 qps.
- Cenários: luz ambiente pela metade e exposição -0,3; parede e cortina com mais cor. O chão ainda
  está claro demais.
- `rolo_elenco.py`: vídeo de conferência com o elenco inteiro, ação por ação.
- **Camadas do Clóvis medidas:** 4 gestos de 640x800 + bocas de 131x63 px (1,6% da imagem), 168 KB
  em disco no total. Teste de emenda (gesto "comemora" + boca A de outro render): o recorte não
  aparece. `som/fala_camadas.py` monta a fala do jeito do jogo (gesto + boca por cima): cinco falas,
  169 quadros.

## 4/12/2026 (tarde): animações do elenco, camarim e roteiro de câmera

Aprovado pelo dono ("Prossiga") depois da escalação.

- **Ações animadas** em `elenco.py` (`QSS_ACAO` + `QSS_T`): `entrada` (agacha, pula, cai
  amassando e acena), `acertou` (soco no ar), `errou` (murcha, braços caídos, balança) e `vitoria`
  (pulinhos com os braços para cima). Os braços trocam de pose pela ação (calculada a partir do
  ombro e do tamanho do braço de cada um); o corpo inteiro pula, amassa e balança por um pivô no
  chão. A mão que segura objeto (lâmpada da Faísca) fica parada (`segura=True`).
- Poses paradas corrigidas: Bibi com a mão na cintura e DJ apontando para a sala (eram quatro com a
  mão na cabeça); Zeca 25% maior.
- `animar_elenco.py`: 7 personagens x 4 ações = 350 quadros a 12 qps, 360x480, 16 amostras,
  **~4 s por quadro** (24 min no total, CPU de 2 núcleos). Monta uma folha WebP por ação, recortada
  pela união das caixas de todos os quadros, e `folhas.json` com o recorte de cada uma.
- **Medição real de memória:** as 28 folhas somam **80,6 MB decodificados** (2,1 MB em disco);
  sem o recorte seriam 242 MB. Mesmo com tudo carregado, cabe no limite de 96 MB da TV; carregando
  só as ações da fase, uma sala de 6 fica em ~20 a 35 MB.
- `prototipos/camarim.html`: protótipo do camarim (palco 1920x1080 no canvas, espelho com lâmpadas,
  cortina, seis tablados): escolher entra com `entrada` e frase própria; botões testam as reações
  em todos. Medido no Chromium do ambiente: 6 folhas, 21,7 MB, interface a 53 qps em máquina sem
  GPU. Publicado como página privada para o dono testar. Usa `roundRect` (Chromium 99+): quando
  for para o jogo, trocar por caminho desenhado à mão por causa das TVs.
- `docs/QSS-2-CAMERA.md`: roteiro de câmera e reações de cada fase, ligado a eventos reais do
  servidor (`revelacao.respostas`, `ataques`, posições).
- Corredor e pirâmide mudados para o claro pastel do benchmark (parede lilás, chão creme e rosa,
  céu rosa e lilás).
- Vozes do Clóvis regeradas (ambiente reciclado; Kokoro reinstalado do GitHub).
- Clóvis v3 com as quatro bocas novas (720x900, 32 amostras) e vídeo de fala refeito (161 quadros).
- Corredor e pirâmide claros renderizados (1280x720, 32 amostras). Autocrítica: ficaram lavados,
  com pouco contraste (parede quase branca, cortina rosa em vez de vermelha); a próxima passada
  baixa a exposição e satura as portas e a cortina.
- Autocrítica: o rosto não muda nas reações (quem erra continua sorrindo); o pulo da entrada é
  baixo; ainda falta a celebração própria de cada um e as ações do Pastelzinho e do Clóvis.

## 4/12/2026: Clóvis v3, elenco completo e escalação clara

- **Decisões do dono sobre originalidade** (depois do benchmark com as capturas reais): Clóvis
  "Holofote na cabeça", Dona Bibi "Bobes e lenço", Zeca continua astronauta com desenho bem
  diferente do deles.
- `clovis.py` v3: careca, bigode fino, canhão de luz de palco como chapéu (lata preta, aro e garfo
  dourados, lente acesa), paletó de veludo xadrez (`kit.xadrez_veludo`), lenço de pescoço
  estampado e microfone de fio. Saíram topete, lantejoulas e gravata-borboleta. Ganhou
  `QSS_SPRITE=1`. As quatro bocas e o vídeo de fala ainda são da v2: refazer junto com a animação.
- `elenco.py`: Bibi de bobes coloridos e lenço, Zeca Foguete (capacete de aquário, roupa de papel
  alumínio, botões de bala) e Professora Faísca (cabelo espetado, jaleco, óculos de solda,
  lâmpada com faíscas); correções de pose do Jandir e do DJ, capa enrolada da Caju.
- `escalacao.py`: junta os sprites transparentes num fundo claro (lilás para rosa, chão creme,
  purpurina e lâmpadas douradas), como pede o benchmark, e gera o teste de silhueta. Nove
  personagens (sete jogadores, Pastelzinho e Clóvis), 32 amostras, ~1,5 min por sprite.
- **Silhueta:** os nove se distinguem só pela sombra.
- Autocrítica: quatro personagens põem a mão na cabeça na pose parada (Jandir, Bibi, Rainha e DJ),
  o que fica repetitivo lado a lado; o Zeca está pequeno perto dos outros; o paletó do Clóvis saiu
  mais vermelho que vinho. Nada disso é animação ainda: são poses de referência.

## 3/12/2026 (noite, 7): cinco jogadores no estilo B

- Ambiente de trabalho recriado (o anterior foi reciclado): branch `qss-2` recuperada do GitHub e
  `bpy 5.3.0` reinstalado. Nada se perdeu, porque tudo estava commitado.
- `arte/quem-sabe-sobe/elenco.py <jandir|bibi|caju|rainha|dj>`: Seu Jandir (alto e magro,
  barriga, camisa estampada, bigodão, óculos de arame), Dona Bibi (baixa e larga, penteado
  enorme, flor de plástico, colar e brincos de pérola, batom), Capitã Caju (um caju de peito
  estufado, quepe de papelão com estrela, capa vermelha, mãos na cintura), Rainha da Micareta
  (leque de plumas, tiara e top de lantejoulas, saia de franja, dançando) e DJ Brega (topete
  gigante de massinha, ombreiras, óculos de acrílico rosa, corrente dourada, fone no pescoço).
  Cada um com a cor de identidade do jogo. Materiais novos no kit: tecido estampado e acrílico.
- **Descoberta medida:** a superfície visível de uma metaball é 0,575 x o raio (limiar 0,6). A
  primeira rodada saiu com corpos finos e cabeças soltas por isso; `corpo()` agora compensa e
  recebe as medidas reais.
- **Teste de silhueta** (complemento do elenco: "reconhecível só pela sombra"): os seis em preto
  sobre creme, lado a lado; nenhum se confunde com outro.
- Renders 720x900, 56 amostras, ~1,5 min cada.
- Autocrítica: três personagens apontam para cima na pose de apresentação (Jandir, Pastelzinho e
  DJ); a capa da Caju é uma placa reta; a costura da barra da Bibi aparece solta embaixo; o rosto
  do DJ é pequeno e simples para o topete que tem. Zeca Foguete e Professora Faísca ainda não
  foram feitos.

## 3/12/2026 (noite, 6): boca do Clóvis sincronizada com a fala

- `clovis.py` ganhou bocas trocáveis por `QSS_BOCA`: fechada (linha sorridente), A (aberta e alta,
  língua e dentes de cima), E (larga e baixa, dentes de cima e de baixo; serve para E e I) e O
  (redonda; serve para O e U). Quatro renders de 720x900, 48 amostras, ~2 min cada.
- `som/sincronia.py`: linha do tempo da boca a 12 qps a partir do áudio e do texto. Mede a
  energia em janelas de 1/12 s; onde há voz, a boca é a da vogal da sílaba que cai ali (sílabas
  espalhadas em ordem pelos trechos com voz); sem voz, fechada; sílaba longa fecha no último
  quadro. Aproximado de propósito, como boneco de TV, não dublagem.
- `som/video_fala.py`: vídeo de teste com quatro falas (abertura, gelo, virada, quase no topo),
  161 quadros a 12 qps, legenda desenhada por cima, 495 KB.
- No jogo, a linha do tempo vai num JSON por fala e o navegador troca a boca; as bocas são
  camadas pequenas sobre o Clóvis parado, não o quadro inteiro (a medir quando o Clóvis virar
  sprite).

## 3/12/2026 (noite, 5): voz do Clóvis decidida

- **Decisão do dono: voz Kokoro `pm_santa`** (a primeira voz masculina) para o Clóvis.
- `som/falas_clovis.json`: 26 falas fixas por gatilho (abertura, portas, surpresa, pergunta,
  todos acertaram, ninguém acertou, virada, líder disparou, empate, os quatro ataques, carta para
  o último, rodada em dobro, desafio, pirâmide, quase no topo, vitória, despedida). Nome de
  jogador não entra no áudio; vai na legenda.
- `som/gerar_falas.py` gera um MP3 por fala: 26 falas em 53 s de CPU, 544 KB no total (64 kbps).
  A página de teste de som ganhou a seção com todas as falas.
- Pendente: a boca do Clóvis em quatro formas (fechada, A, E, O) sincronizada pela duração de
  cada fala; perguntas continuam na voz do aparelho (opção da sala) ou só na legenda.

## 3/12/2026 (noite, 4): identidade sonora, voz do Clóvis e demonstração do controle

- **Identidade sonora** (`arte/quem-sabe-sobe/som/identidade.py`, numpy, sem gravação nem banco
  de sons): vinheta de 4,8 s (motivo de quatro notas que sobe, xilofone e pianinho de brinquedo,
  kazoo, palmas e apito de êmbolo no "Sobe!"), acertou, errou, porta abre, gosma, sobe degrau e
  vitória. Conferido por espectrograma (sem estalos no fim das notas depois do ajuste, sem
  saturação); **eu não consigo ouvir**: a avaliação de timbre é do dono.
- **Voz do Clóvis, prova de conceito** com a mesma fala nos três caminhos, numa página de teste
  publicada como artefato (modelo em `som/teste-de-som.modelo.html`):
  - A, pré-renderizada: espeak-ng pt-BR local e gratuito (`som/voz_espeak.py`). Soa robótico. A
    voz natural gratuita planejada (Piper, voz pt_BR "faber") está no Hugging Face, que a rede
    deste ambiente bloqueia; liberar `huggingface.co` nas configurações destrava o teste.
  - B, navegador: `speechSynthesis` pt-BR ao vivo; depende da voz instalada no aparelho.
  - C, murmúrio: sílabas sintetizadas no ritmo e na entonação da frase, com legenda.
- **Voz natural de IA, sem serviço pago:** o Kokoro (modelo aberto de voz, Apache 2.0, 82 M
  parâmetros) roda neste ambiente e tem três vozes pt-BR (`pm_santa`, `pm_alex`, `pf_dora`). Os
  arquivos do modelo vêm das releases do GitHub (o Hugging Face continua bloqueado). Três frases
  geradas em 9 s no total (`som/voz_kokoro.py`). A página de teste ganhou as três vozes na opção A.
- **Demonstração do controle no celular**: vídeo de 82 s gravado por navegador automatizado
  (iPhone 13) no modo `?demo` (`testes/quem-sabe-sobe/video-demo-celular.cjs`): entrada, escolha
  do personagem, lobby com robôs, voto de porta, carta de sabotagem, pergunta, revelação e um
  congelamento sofrido. É o controle atual com o protocolo 2; o visual novo do celular ainda não
  foi feito.
- Com isso, os 8 itens da primeira entrega visual (complemento 10) foram entregues para avaliação.

## 3/12/2026 (noite, 3): corredor das portas, pirâmide e teste de animação medido

- **Clóvis v2:** cabeça 18% maior (presa a um pivô), pescoço mais curto e grosso, lantejoulas
  maiores (agora leem como lantejoula), faixa dourada encostada no púlpito.
- **Corredor das portas** (`corredor_portas.py`, 1920x1080, 64 amostras, 12,5 min): quatro
  portas em arco com batente creme e lâmpadas de letreiro, três de madeira pintada com almofadas
  e maçaneta, a Surpresa com cortina de veludo cortada no formato do arco; cortinas de palco e
  bambinela; chão em xadrez. As plaquinhas saem em branco e o script grava a posição delas
  (`-placas.json`); o navegador escreveu os temas por cima no teste (texto nítido, nada na imagem).
- **Pirâmide** (`piramide.py`): dez degraus de madeira pintada nas cores da paleta, lâmpadas na
  quina de degraus alternados, estrela dourada acesa no topo, céu de papelão pintado com nuvens
  de feltro e estrelas de papel. A v1 (câmera baixa) ficou bonita mas errada para o jogo: não se
  via o piso dos degraus, onde os bonecos ficam. A v2 sobe a câmera e aprofunda os degraus. O
  script grava a linha de pouso e a escala de cada degrau (`-degraus.json`) para os sprites.
- **Teste de animação** (`animacao_teste.py`): pulinho de comemoração do Pastelzinho, 12 quadros
  a 12 qps, com antecipação, esticar e amassar, olhos e boca trocados no ar. Resultado medido
  (real, não estimado):

| Medida | Valor |
|---|---|
| Render por quadro (450x600, 32 amostras, 2 núcleos) | 17,8 a 18,9 s (média 18,2 s); 3 min 39 s no total |
| Folha de sprites (corte comum 402x392, grade 4x3) | 1608x1176 px |
| Arquivo WebP (qualidade 82, alfa) | 105 KB (PNG: 848 KB) |
| Memória depois de decodificar | 7,2 MB por folha (largura x altura x 4 bytes) |
| Reprodução no Chromium (corredor + 2 sprites + zoom de câmera + faixa animada, 1920x1080, 5 s) | 300 quadros de tela a 16,7 ms (p95 16,8 ms); 61 trocas de quadro da arte (12 qps); desenho por quadro 0,10 ms (p95 0,20 ms); heap JS 1,5 MB |

  A arte troca de quadro a 12 qps enquanto câmera e interface andam na taxa da tela, no mesmo
  laço (`requestAnimationFrame`): separação do complemento 7 comprovada no teste.

### Limites propostos a partir da medição

- **Memória de sprites na TV: até 96 MB decodificados ao mesmo tempo** (cerca de 13 folhas deste
  tamanho). Carregar só as animações dos personagens que estão na sala e da fase atual; liberar
  as outras. Com 8 personagens x ~10 animações carregados de uma vez seriam ~580 MB: inviável em
  TV, por isso a regra de carregar por fase.
- **Por folha:** até 8 MB decodificados e 150 KB em WebP.
- **Custo de render do elenco:** ~1.200 quadros x 18 s ≈ 6 horas de CPU neste ambiente; dá para
  fazer em lotes noturnos sem serviço pago.
- Medição em TV real (Samsung 2019 a 2021) continua pendente: o Chromium daqui é desktop.

### Autocrítica

- Corredor: parede lisa demais (o desgaste da madeira não aparece de longe), o chão não reflete
  as lâmpadas, e ainda é uma parede, não um corredor com profundidade em camadas.
- Pirâmide v1: piso dos degraus invisível (corrigido na v2). Na composição com sprites, o boneco na escala natural cobria 7 degraus: para 6 jogadores caberem subindo, o boneco precisa ter cerca de 3 degraus de altura (decisão de escala: a pirâmide é grande, os bonecos pequenos nela).
- Animação: o pulo é baixo e as pernas esticam em vez de o corpo inteiro subir; falta a sombra de
  contato no sprite (no GIF ela foi desenhada por cima, como o navegador fará).

## 3/12/2026 (noite, 2): estilo B aprovado, Pastelzinho B refinado e Clóvis v1

- **Decisão do dono: estilo B ("Programa de auditório")** para todo o elenco.
- Peças compartilhadas saíram para `arte/quem-sabe-sobe/pecas.py` (corpo de pastel por malha,
  tubos, metaballs, olhos, bocas); `pastelzinho.py` continua gerando as três propostas.
- `pastelzinho_b.py <apresentando|vitoria|close>`: chapéu de feltro torneado com pregas
  irregulares, copa caída e costura na faixa; boca em D colada na superfície (língua e dentes de
  feltro); pose de vitória com olhos felizes trocados, braços em V, pulo e confete de papel; close
  do material. O feltro ganhou penugem fina em segunda escala.
- `clovis.py`: primeira versão do Clóvis Holofote atrás de um púlpito octogonal de madeira
  pintada, com paletó de lantejoulas (material novo `kit.lantejoulas`), cabeça de feltro com
  queixão, nariz de bola, olhos de pingue-pongue com pálpebra, topete de massinha com brilho,
  gravata-borboleta, microfone de plástico e um canhão de luz por trás.
- Renders enviados (800x1000, 72 amostras): Pastelzinho B apresentando, vitória e close
  (~3,5 min cada) e Clóvis v1 (~3 min). Foram três rodadas no Clóvis: a primeira em alta saiu com
  cabeça solta do pescoço, topete flutuando e dentes na frente do rosto (o teste em baixa
  resolução escondia isso). Regra nova: revisar em 480x600 antes de cada render final.
- Autocrítica: no close, o feltro ainda parece liso, os pontos da costura parecem tijolinhos e as
  sobrancelhas parecem tubo de borracha; no Clóvis, pescoço comprido e fino demais, cabeça pequena
  para um "bonecão", lantejoulas lendo como purpurina (pequenas demais) e a faixa dourada solta do
  púlpito.

## 3/12/2026 (noite): três propostas do Pastelzinho e benchmark

- `arte/quem-sabe-sobe/pastelzinho.py A|B|C`: corpo modelado por malha (meia-lua com dobra
  embaixo, perfil estufado, aba fina, ondulação e marcas de garfo na borda, leve assimetria), não
  por primitivas. Mesma luz, câmera e tablado nas três. Render de cada uma: cerca de 2 min
  (800x1000, 48 amostras, CPU de 2 núcleos).
  - A "Feira": massa frita (dourada, mais escura na aba, bolhas), olhos de botão costurados,
    boca de feltro, membros de massinha.
  - B "Programa de auditório": feltro com costura aparente, olhos de boneco, sobrancelhas de
    feltro, pernas e braços de arame, luvas.
  - C "Brinquedo de lata": madeira pintada, rosto numa placa pintada (troca por expressão),
    braços e pescoço de mola, base torneada.
- Autocrítica antes da revisão do dono: o braço levantado da A parece um cano e a mão é pequena;
  o chapéu é o mesmo nas três e ainda parece nuvem de massinha; nenhuma tem pose de vitória nem
  close de material ainda (ficam para depois da escolha do estilo, para não multiplicar render).
- `docs/QSS-2-BENCHMARK.md`: análise tela por tela a partir de textos de análises e da Wikipedia.
  **As capturas em si ainda não foram vistas**: o ambiente na nuvem não acessa esses sites e o
  navegador do app no computador do dono recusou a PlayStation Store e o Worthplaying com erro de
  certificado (provável filtro de rede). Pendente: prints ou vídeo enviados pelo dono, ou o
  navegador do app numa rede sem filtro.

## 3/12/2026: etapas 0 e 1 (fundação técnica)

### Feito

- Branch `qss-2` criada a partir da `main` (c11b5c5, o jogo publicado). `arte/`, `docs/` e
  `testes/` entraram no `.eleventyignore`.
- **Motor da sala** (`static-jogos/quem-sabe-sobe/jogo/sala.js`, classe `MotorSala`): todas as
  regras saíram de `salas/src/palco.js`, que virou um adaptador de ~100 linhas (WebSocket com
  hibernação, storage e alarme). O motor recebe relógio, sorteio, clientes, salvar e agendar por
  injeção, então o mesmo código roda no servidor, no navegador (modo demonstração) e nos testes,
  com sorteio por semente.
- **Protocolo 2**:
  - segredo de sessão (`qss_sessao`, nova chave no `localStorage`) separado do **id público**
    sorteado pela sala; o segredo nunca sai em mensagem para outros aparelhos;
  - toda ação leva um número `a` e recebe `{t:"ack", a, ok, motivo}`; ação repetida (reenvio
    depois de cair) é confirmada sem ser refeita;
  - ações de fase levam a fase `f` (`seq`) e são recusadas se a fase já mudou; "pular" com a
    mesma fase duas vezes só pula uma;
  - limites: 20 mensagens por segundo por conexão, 2 KB por mensagem, 16 conexões por sala;
  - relógio: 5 pings ao conectar e um a cada 15 s; diferença = mediana das 5 últimas medidas
    descontando metade da ida e volta;
  - confirmações zeram a cada partida.
- **Compatibilidade**: o servidor aceita protocolo 1 (páginas antigas abertas durante a
  publicação). Um cliente v1 não pode usar como id o id público de alguém (recusado), e o segredo
  v2 nunca circula, então o protocolo antigo não abre brecha no novo. A chave `ACEITA_V1` desliga
  o protocolo 1 depois da transição.
- **Migração** (`migrar()`): sala salva pelo servidor antigo ganha os campos novos sem perder a
  partida.
- **Celular**: estados de envio visíveis (enviando, recebida pela sala, conexão lenta, não aceita,
  prazo encerrado, sem conexão); a escolha volta atrás quando a sala recusa. Ids comparados pelo
  id público que vem em `voce.id`.
- **Modo demonstração**: `?demo` (celular, sala no próprio navegador com 3 robôs) e `?demo=tv`
  (TV com 4 robôs, começa sozinha). O motor só é baixado nesse modo.
- **Homologação**: ambiente `homologacao` no `wrangler.jsonc` (Worker separado, sem domínio) e
  `?servidor=` aceito só em `*.pages.dev` apontando para `*.workers.dev`. Falta publicar (ver
  pendências).
- **Arte**: `arte/quem-sabe-sobe/kit.py` (materiais procedurais, luz, câmera, render) e a prancha
  de materiais.

### Testes reais

| Teste | Como | Resultado |
|---|---|---|
| Motor e protocolo (18 casos) | `node --test testes/quem-sabe-sobe/*.test.mjs` | 18 de 18 passam |
| Partida TV + 2 celulares + robôs, queda e volta, saída no meio, "Jogar de novo" | Playwright (Chromium, iPhone 13) contra `wrangler dev` | Pódio, sem erro de JavaScript |
| Partida sem TV, 3 celulares | Playwright contra `wrangler dev` | Pódio, sem erro de JavaScript |
| Modo demonstração (TV e celular) | Playwright, sem servidor | Fases avançam; selo "✓ Recebida pela sala" aparece; só erro de rede das fontes do Google (bloqueadas neste ambiente) |
| Migração: servidor antigo cria a sala no meio da partida, servidor novo continua | `wrangler dev` com o mesmo estado, trocando o código | TV volta; jogador v1 volta como ele mesmo e a partida avança pelo alarme |
| Rollback: servidor novo cria, antigo continua | idem | Sala avança; TV volta; jogador v2 é recusado (esperado: antigo não conhece o segredo) e o segredo não serve como id v1 |
| ES2019 (TVs antigas) | `acorn --ecma2019` em todos os `.js` do jogo | Sem erro |
| Builds do blog, jogos e receitas | `npm run build`, `build:jogos`, `build:receitas` | Sem erro e sem aviso novo |

### Simulações (hipóteses, não gente real)

`node testes/quem-sabe-sobe/simular-equilibrio.mjs`. Perfis: craque (85% de acerto, rápido),
médio (62%), lento (62%, devagar), criança (40%, devagar), chutador (28%, muito rápido).
Leitura: adulto 200 palavras/min, criança 110, mais 2,5 s para decidir.

### Pirâmide (5.000 partidas por elenco)

| Jogadores | Vitórias por perfil | Virada | Relâmpagos (média) | Sem ninguém no topo |
|---|---|---|---|---|
| craque, crianca | craque 100% | 0% | 6.3 | 0% |
| medio, lento | medio 94% · lento 6% | 32% | 7.2 | 0% |
| craque, medio, crianca | craque 98% · medio 2% | 6% | 5.4 | 0% |
| medio, medio, lento, crianca | medio 97% · lento 2% · crianca 0% | 53% | 6.4 | 0% |
| craque, medio, lento, crianca, chutador | craque 80% · chutador 17% · medio 3% · lento 0% · crianca 0% | 23% | 6.2 | 0% |
| craque, medio, medio, lento, crianca, chutador | craque 79% · chutador 16% · medio 4% · lento 0% | 25% | 6.3 | 0% |

### Cronômetros (651 perguntas; palavras com alternativas: mediana 14, maior 38)

| Leitor | Resposta | Perguntas com aperto (< 5 s de folga) | Pior caso |
|---|---|---|---|
| adulto (200 ppm) | 15 s | 0.0% | nunca falta |
| adulto (200 ppm) | 25 s | 0.0% | nunca falta |
| criança (110 ppm) | 15 s | 1.4% | 1.1 s a menos |
| criança (110 ppm) | 25 s | 0.0% | nunca falta |

**Leitura dos números:**

- A pirâmide premia quem sabe mais, como deve, mas **o chutador rápido vence 16% a 17% das
  partidas com 5 ou 6 jogadores**: na relâmpago de duas opções, chutar rápido dá 50% de acerto e
  o bônus de velocidade. Proposta para a etapa de regras: bônus de velocidade só para quem
  respondeu depois de um tempo mínimo de leitura, ou relâmpago com 3 opções.
- Entre craque e criança, a criança nunca vence: o modo família precisa de compensação própria
  (largada maior para quem está atrás, ou relâmpago adaptada).
- Cronômetros: com 15 s, 1,4% das perguntas não dão tempo para uma criança ler tudo (no pior
  caso faltam 1,1 s). Com 25 s, nenhuma. **Decisão proposta: modo família usa 25 s por padrão.**

### Decisões

- O segredo de sessão usa uma chave nova (`qss_sessao`) em vez do antigo `qss_id`, porque o
  `qss_id` já circulou como id público na versão 1.
- O celular novo só fala o protocolo 2. Ordem de publicação: Worker primeiro, páginas depois
  (ver o roteiro).
- O motor não usa `?.`, `??` nem APIs novas, porque roda também no navegador das TVs.

### Pendências

- Publicar o Worker de homologação (`npx wrangler deploy --env homologacao`) e confirmar a
  prévia da branch `qss-2` no Cloudflare Pages: precisa de acesso ao painel/token da Cloudflare.
- Prancha de materiais, versão 1 (5 renders até aqui; ~5 min cada, 1600x1000, 64 amostras, CPU
  de 2 núcleos): enviada ao dono. Autocrítica antes da revisão dele: massinha, papelão, plástico,
  metal e lâmpada já se leem; o feltro ainda parece borracha, o desgaste da madeira só aparece de
  perto (some na bancada) e o papel está chapado demais. Esses três são os próximos ajustes.
- Etapa 2 (benchmark visual, roteiro de câmera) e o restante da primeira entrega visual.
- Desligar o protocolo 1 uma semana depois da publicação (`ACEITA_V1 = false`).
- Limitação conhecida da transição: um jogador que entrou pelo protocolo 1 continua com o id
  público servindo de credencial até o protocolo 1 ser desligado.

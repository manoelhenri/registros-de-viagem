# Quem Sabe, Sobe! 2.0: roteiro de execução

Documento de trabalho dos agentes. O planejamento completo, com as decisões do dono, está no
documento "Quem Sabe, Sobe! 2.0 · Planejamento" (Claude Docs). Este arquivo diz **o que já foi
feito, o que falta e o que depende de aprovação**. O diário de execução, testes e decisões fica
em [QSS-2-REGISTRO.md](QSS-2-REGISTRO.md); a direção de arte, em [QSS-2-ARTE.md](QSS-2-ARTE.md).

## Regras desta fase

- Tudo na branch `qss-2`. **Nada na `main` e nada em produção sem aprovação explícita do Manoel.**
- O jogo publicado (`jogos.manoelhenrique.com/quem-sabe-sobe/`) continua funcionando como está.
- Referência de experiência: Conhecimento É Poder (PS4) e Knowledge is Power: Decades. Chegar o
  mais perto possível da sensação, do ritmo e do humor, **sem reutilizar nenhum asset deles**.
- Tudo é feito por IA e ferramentas automatizadas; contratar artista não é a saída padrão.
  Quando uma técnica não chega lá, testar outra abordagem automatizada e melhorar o pipeline.
- Sem serviço pago sem autorização.
- Testes reais e simulações são registrados separadamente; nunca declarar uma verificação que
  não aconteceu.

## Complementos obrigatórios (aprovados em 3/12/2026)

1. **Direção artística exigente.** Nada de personagem montado com esferas e cilindros. Três
   propostas do Pastelzinho (proporções, materiais, expressividade e acabamento diferentes), em
   render real. O resto do elenco só depois da aprovação do estilo.
2. **Benchmark visual** com capturas reais dos dois jogos de referência, tela por tela: inicial,
   seleção, lobby, apresentador, portas, poderes, perguntas, minijogos, pirâmide, pódio, controle
   no celular, animações e enquadramentos. Material de estudo, nunca asset.
3. **Roteiro de câmera** para cada momento (plano geral, aproximação, reação individual,
   ultrapassagem, ataque, celebração), com personagens reagindo a acontecimentos reais da partida.
4. **Seleção como camarim:** apresentação, pose, animação e descrição com humor por personagem;
   entrada e celebração de vitória próprias.
5. **Clóvis Holofote fala.** Prova de conceito: voz pré-renderizada (síntese local gratuita),
   voz do navegador e murmúrios.
6. **Homologação isolada** antes do lançamento; protocolo antigo sem brecha para o novo;
   migração, rollback e compatibilidade testados antes de tocar a produção.
7. **Performance medida:** limite de memória dos sprites decodificados; uma animação completa
   medida de ponta a ponta antes de multiplicar; arte a 12 qps separada da fluidez da interface.
8. **Equilíbrio:** alternativas acessíveis aos poderes com impacto equivalente; pirâmide
   simulada com 2 a 6 jogadores, níveis e velocidades diferentes; cronômetros validados para
   perguntas curtas e longas, principalmente no modo família.
9. **Desenvolvimento só por IA.**
10. **Primeira entrega visual** (para aprovação, nada além disso antes do ok): prancha de
    materiais, três Pastelzinhos, primeiro Clóvis, corredor das portas, primeira composição da
    pirâmide, teste de animação, teste de identidade sonora, demonstração do controle no celular.

## Etapas

| Etapa | Conteúdo | Situação |
|---|---|---|
| 0 | Branch, documentos, `.eleventyignore`, testes de base | Feita (3/12) |
| 1a | Motor da sala separado do Cloudflare (`jogo/sala.js`) | Feita (3/12) |
| 1b | Protocolo 2: segredo de sessão, id público, ACK, fase nas ações, limites, relógio por RTT | Feita (3/12) |
| 1c | Compatibilidade com o protocolo 1, migração e rollback testados no wrangler | Feita (3/12) |
| 1d | Modo demonstração (`?demo`, `?demo=tv`) e estados de envio no celular | Feita (3/12) |
| 1e | Ambiente de homologação (config pronta; falta publicar o Worker de homologação) | Pendente: precisa do painel da Cloudflare |
| 2 | Benchmark visual + roteiro de câmera + bíblia de arte | Benchmark por texto feito; capturas pendentes (ver QSS-2-BENCHMARK.md) |
| 3 | Primeira entrega visual (os 8 itens do complemento 10) | Em andamento: estilo B escolhido; feitos prancha v1, Pastelzinho B, Clóvis v2, corredor, pirâmide e teste de animação; identidade sonora, prova de voz e vídeo do controle entregues: **aguardando avaliação do dono** |
| 4+ | Elenco, cenários, animações, modos | Bloqueado até aprovar a etapa 3 |

## Ordem de publicação quando houver aprovação

O celular novo fala só o protocolo 2, e o servidor novo fala os dois. Por isso:

1. Publicar **primeiro o Worker** (`salas/`) e conferir que o jogo atual continua funcionando
   (protocolo 1, páginas antigas).
2. Só depois publicar as páginas do jogo (protocolo 2).
3. Uma semana depois, desligar o protocolo 1 (`ACEITA_V1 = false` em `salas/src/palco.js`).

**Rollback:** voltar Worker e páginas juntos. Testado: salas criadas pelo servidor novo continuam
avançando no servidor antigo, mas quem entrou pelo protocolo 2 precisa entrar de novo (o servidor
antigo não conhece o segredo de sessão). Por isso o rollback das páginas vem junto.

## Homologação (complemento 6)

- `salas/wrangler.jsonc` tem o ambiente `homologacao`: Worker `salas-jogos-homologacao`, sem
  domínio próprio, com salas e dados separados da produção (custo zero no plano grátis).
- A prévia da branch no Cloudflare Pages (`qss-2.<projeto>.pages.dev`) aceita
  `?servidor=wss://salas-jogos-homologacao.<subdomínio>.workers.dev` (só endereços `*.workers.dev`,
  só em `*.pages.dev`; em produção o parâmetro é ignorado).
- **Falta:** publicar esse Worker uma vez (`npx wrangler deploy --env homologacao`, com um token
  da Cloudflare) e confirmar que o projeto de jogos gera prévia para a branch `qss-2`. As duas
  coisas dependem de acesso ao painel da Cloudflare, que este ambiente não tem.

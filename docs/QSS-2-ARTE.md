# Quem Sabe, Sobe! 2.0: direção de arte

Estado: **rascunho de trabalho**. Nada aqui está aprovado além da prancha de materiais, quando
ela for aprovada.

## Linguagem

Estúdio de TV brasileiro em miniatura, filmado como stop-motion: madeira pintada e gasta,
feltro, papelão, papel colorido, massinha com digitais, plástico de brinquedo, metal pintado e
lâmpadas de letreiro. Uma luz principal quente de estúdio, contra-luz e preenchimento frio.

## Pipeline (tudo automatizado)

- Blender 5.3 em Python (`bpy`), sem interface, Cycles na CPU.
- `arte/quem-sabe-sobe/kit.py`: paleta, materiais, luz, câmera, render. Cada material é
  procedural, para não depender de textura baixada.
- Um script por peça (`prancha_materiais.py`, depois `pastelzinho_a.py` etc.), sempre com
  `python3 <script> <saida.png>`.
- Os PNGs de prova ficam fora do repositório (só scripts entram); os finais do jogo vão para
  `static-jogos/quem-sabe-sobe/` depois de aprovados e medidos.

## Critérios de revisão (o que reprova uma imagem)

- Forma que se lê como primitiva do Blender (esfera, cilindro, cubo) sem intenção.
- Material de plástico genérico onde deveria haver feltro, massinha ou madeira.
- Luz chapada, sem direção; contraste lavado.
- Simetria perfeita em coisa feita à mão.
- Qualquer semelhança com personagem, cenário ou logotipo dos jogos de referência.

## Pastelzinho: três propostas (complemento 1)

Os três partem do mesmo personagem (um pastel de feira com personalidade), mas mudam o que
importa para o estilo do elenco inteiro:

| Proposta | Proporção | Material | Expressão | Acabamento |
|---|---|---|---|---|
| A: "Feira" | Atarracado, 2 cabeças de altura, braços curtos | Massinha com digitais e marcas de garfo na borda | Olhos de botão costurados, boca de feltro trocável | Stop-motion cru, imperfeito |
| B: "Programa de auditório" | Mais alto, pernas finas de arame, mãos de luva | Feltro com costura aparente e massa só no rosto | Sobrancelhas grandes e móveis, olhos pintados | Boneco de TV infantil, limpo |
| C: "Brinquedo de lata" | Corpo achatado, base de pé de mesa | Madeira pintada e metal pintado | Expressões em placas trocáveis (como bonecos de mola) | Brinquedo antigo, verniz e desgaste |

Modelagem por malha: base subdividida esculpida por código (amassados, borda ondulada do
pastel, assimetria), não por primitivas empilhadas. Cada proposta sai em três renders: frente
3/4, pose de vitória e um close do material.

## Prancha de materiais

`arte/quem-sabe-sobe/prancha_materiais.py`: oito amostras sobre uma bancada de madeira pintada
(tabuinha rosa, almofada de feltro, caixa de papelão, cartão de papel dobrado, massinha,
cubo de plástico, lata dourada, lâmpada de letreiro).

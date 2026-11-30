/**
 * Cria automaticamente o formulário de avaliação por pares no Google Forms.
 *
 * Como usar (uma única vez):
 *   1. Acesse https://script.google.com, clique em "Novo projeto".
 *   2. Apague o conteúdo e cole este arquivo inteiro.
 *   3. Clique em Executar (função criarFormulario) e autorize o acesso ao Google Forms.
 *   4. Em "Registro de execução" aparecem dois links: o de EDIÇÃO e o de RESPOSTA
 *      (este é o que você envia aos colegas).
 *
 * O formulário é anônimo: não coleta e-mail nem exige login. NÃO altere os
 * prefixos "[ID]" dos títulos: o script de análise (analisar_respostas.py)
 * usa esses prefixos para reconhecer cada coluna do CSV.
 *
 * ARQUIVO GERADO a partir de avaliacao/instrumento.json por
 * avaliacao/gerar_apps_script.py. Para mudar perguntas, edite o JSON e gere de novo.
 */

const INSTRUMENTO = {
  "titulo": "Avaliação do Software Educacional de Compiladores (subconjunto de Python)",
  "versao": "2.1",
  "escala_concordancia": {
    "min": 1,
    "max": 5,
    "rotulo_min": "Discordo totalmente",
    "rotulo_max": "Concordo totalmente"
  },
  "consentimento": {
    "id": "TCLE",
    "titulo": "[TCLE] Li as informações acima e concordo em participar voluntariamente desta avaliação anônima.",
    "aceite": "Concordo em participar",
    "recusa": "Não concordo"
  },
  "perfil": [
    {
      "id": "P1",
      "titulo": "[P1] Qual é a sua situação na disciplina de Compiladores?",
      "opcoes": [
        "Estou cursando",
        "Já cursei",
        "Ainda não cursei"
      ]
    }
  ],
  "objetivas": [
    {
      "id": "O1",
      "titulo": "[O1] Analise  x = 1 + 2 * 3  na ferramenta. Na AST, qual operação fica mais próxima da raiz da expressão do lado direito?",
      "opcoes": [
        "A soma (+)",
        "A multiplicação (*)",
        "As duas ficam no mesmo nível",
        "Não sei"
      ],
      "correta": "A soma (+)"
    }
  ],
  "novidade": [
    {
      "id": "N1",
      "titulo": "[N1] A ligação entre a árvore, as tabelas e o código (ao clicar em um nó, token ou símbolo, o trecho correspondente é destacado) ajudou você a entender como o código-fonte se transforma na árvore sintática (AST).",
      "nao_se_aplica": false
    },
    {
      "id": "N2",
      "titulo": "[N2] As mensagens de erro, que explicam a regra violada e sugerem a correção, ajudaram você a entender e corrigir os erros.",
      "nao_se_aplica": false
    }
  ],
  "gerais": [
    {
      "id": "G1",
      "titulo": "[G1] A interface foi fácil de entender e utilizar."
    },
    {
      "id": "G2",
      "titulo": "[G2] O software contribuiu para minha compreensão sobre análise léxica, sintática e semântica."
    }
  ],
  "adjetivo": {
    "id": "ADJ",
    "titulo": "[ADJ] De modo geral, como você classificaria a facilidade de uso desta ferramenta?",
    "opcoes": [
      "Pior imaginável",
      "Horrível",
      "Ruim",
      "Razoável",
      "Boa",
      "Excelente",
      "Melhor imaginável"
    ]
  },
  "abertas": [
    {
      "id": "A1",
      "titulo": "[A1] O que foi confuso ou o que você melhoraria? (opcional)"
    }
  ]
};

function criarFormulario() {
  const I = INSTRUMENTO;
  const form = FormApp.create(I.titulo);
  form.setDescription(
    'Avaliação anônima de um software educacional que mostra a análise léxica e sintática de um ' +
    'subconjunto de Python (tokens, árvore sintática abstrata e mensagens de erro).\n\n' +
    'Antes de responder, use a ferramenta por 10 a 15 minutos seguindo o roteiro recebido. ' +
    'São 8 perguntas (cerca de 3 minutos).\n' +
    'Não pedimos nome, e-mail, matrícula ou qualquer dado que identifique você. ' +
    'A participação é voluntária e você pode desistir a qualquer momento, sem prejuízo. ' +
    'As respostas serão usadas apenas de forma agregada, no trabalho da disciplina de Compiladores ' +
    'e em um possível artigo científico.'
  );
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false); // exigiria login e quebraria o anonimato
  form.setAllowResponseEdits(false);
  form.setShowLinkToRespondAgain(false);
  form.setProgressBar(true);
  form.setConfirmationMessage('Obrigado pela participação! Suas respostas foram registradas de forma anônima.');

  // ---- Consentimento (quem recusa vai direto ao fim)
  const tcle = form.addMultipleChoiceItem().setTitle(I.consentimento.titulo).setRequired(true);
  const pagina = form.addPageBreakItem().setTitle('Perguntas');
  tcle.setChoices([
    tcle.createChoice(I.consentimento.aceite, pagina),
    tcle.createChoice(I.consentimento.recusa, FormApp.PageNavigationType.SUBMIT),
  ]);

  // ---- 8 perguntas
  I.perfil.forEach(function (p) {
    form.addMultipleChoiceItem().setTitle(p.titulo).setChoiceValues(p.opcoes).setRequired(true);
  });
  I.objetivas.forEach(function (q) {
    form.addMultipleChoiceItem().setTitle(q.titulo)
      .setHelpText('Responda usando a ferramenta. Não há penalidade por errar.')
      .setChoiceValues(q.opcoes).setRequired(true);
  });
  I.novidade.forEach(function (n) { escala(form, n.titulo, I.escala_concordancia, true); });
  I.gerais.forEach(function (g) { escala(form, g.titulo, I.escala_concordancia, true); });
  form.addMultipleChoiceItem().setTitle(I.adjetivo.titulo).setChoiceValues(I.adjetivo.opcoes).setRequired(true);
  I.abertas.forEach(function (a) {
    form.addParagraphTextItem().setTitle(a.titulo)
      .setHelpText('Não escreva seu nome nem informações que permitam identificar você.');
  });

  Logger.log('Link de EDIÇÃO: ' + form.getEditUrl());
  Logger.log('Link para RESPONDER (envie aos colegas): ' + form.getPublishedUrl());
}

function escala(form, titulo, e, obrigatoria) {
  form.addScaleItem().setTitle(titulo).setBounds(e.min, e.max)
    .setLabels(e.rotulo_min, e.rotulo_max).setRequired(obrigatoria);
}

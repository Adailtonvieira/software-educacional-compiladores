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
  "versao": "1.0",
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
      "titulo": "[P1] Curso",
      "opcoes": [
        "Ciência da Computação",
        "Inteligência Artificial",
        "Outro"
      ]
    },
    {
      "id": "P2",
      "titulo": "[P2] Situação na disciplina de Compiladores",
      "opcoes": [
        "Estou cursando",
        "Já cursei",
        "Ainda não cursei"
      ]
    },
    {
      "id": "P3",
      "titulo": "[P3] Familiaridade com Python",
      "opcoes": [
        "Nenhuma",
        "Básica",
        "Intermediária",
        "Avançada"
      ]
    },
    {
      "id": "P4",
      "titulo": "[P4] Dispositivo usado na avaliação",
      "opcoes": [
        "Computador ou notebook",
        "Celular",
        "Tablet"
      ]
    },
    {
      "id": "P5",
      "titulo": "[P5] Forma da sessão",
      "opcoes": [
        "Presencial, com observador",
        "Remota, sozinho(a)"
      ]
    }
  ],
  "tarefas": {
    "opcoes": [
      "Concluí sem ajuda",
      "Concluí com ajuda",
      "Não concluí",
      "Não tentei"
    ],
    "itens": [
      {
        "id": "T1",
        "titulo": "[T1] Analisar um exemplo válido e localizar a árvore sintática (AST) gerada."
      },
      {
        "id": "T2",
        "titulo": "[T2] Corrigir o código com erro sintático usando a mensagem (esperado / encontrado / dica)."
      },
      {
        "id": "T3",
        "titulo": "[T3] Selecionar um nó da AST e encontrar o token e o trecho de código correspondentes."
      },
      {
        "id": "T4",
        "titulo": "[T4] Usar a AST para explicar por que 1 + 2 * 3 resulta em 7."
      },
      {
        "id": "T5",
        "titulo": "[T5] Distinguir um erro léxico de um erro sintático."
      },
      {
        "id": "T6",
        "titulo": "[T6] Repetir a tarefa T1 usando apenas o teclado."
      }
    ],
    "aberta": {
      "id": "T4X",
      "titulo": "[T4X] (Opcional) Explique com suas palavras, olhando a AST, por que 1 + 2 * 3 resulta em 7."
    }
  },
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
    },
    {
      "id": "O2",
      "titulo": "[O2] Analise o código  x = 3 $ 2 . O que a ferramenta mostra?",
      "opcoes": [
        "Um erro léxico, e a análise sintática não é executada",
        "Um erro sintático, com a AST parcial",
        "Nenhum erro: $ é um operador válido",
        "Não sei"
      ],
      "correta": "Um erro léxico, e a análise sintática não é executada"
    },
    {
      "id": "O3",
      "titulo": "[O3] Analise  if x > 1  (sem os dois-pontos). O que o campo \"esperado\" da mensagem de erro indica?",
      "opcoes": [
        "Que era esperado o símbolo  :",
        "Que era esperado um número",
        "Que era esperada uma indentação",
        "Não sei"
      ],
      "correta": "Que era esperado o símbolo  :"
    }
  ],
  "sus": [
    {
      "id": "SUS1",
      "titulo": "[SUS1] Eu acho que gostaria de usar esse sistema frequentemente."
    },
    {
      "id": "SUS2",
      "titulo": "[SUS2] Eu achei esse sistema desnecessariamente complexo."
    },
    {
      "id": "SUS3",
      "titulo": "[SUS3] Eu achei esse sistema fácil de usar."
    },
    {
      "id": "SUS4",
      "titulo": "[SUS4] Eu achei que precisaria de ajuda de uma pessoa técnica para ser capaz de usar esse sistema."
    },
    {
      "id": "SUS5",
      "titulo": "[SUS5] Eu achei que as várias funções desse sistema foram bem integradas."
    },
    {
      "id": "SUS6",
      "titulo": "[SUS6] Eu acho que o sistema apresenta muita inconsistência."
    },
    {
      "id": "SUS7",
      "titulo": "[SUS7] Eu imagino que a maioria das pessoas pode aprender a usar esse sistema rapidamente."
    },
    {
      "id": "SUS8",
      "titulo": "[SUS8] Eu achei esse sistema muito pesado para usar."
    },
    {
      "id": "SUS9",
      "titulo": "[SUS9] Eu me senti muito seguro usando o sistema."
    },
    {
      "id": "SUS10",
      "titulo": "[SUS10] Eu precisei aprender muitas coisas antes que pudesse utilizar esse sistema."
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
  "novidade": [
    {
      "id": "N1",
      "titulo": "[N1] A ligação entre o nó selecionado na árvore, o token destacado na tabela e o trecho destacado no código ajudou você a entender como o código-fonte se transforma na árvore sintática (AST).",
      "nao_se_aplica": false
    },
    {
      "id": "D1",
      "titulo": "[D1] Destacar o token e o trecho do código ao selecionar um nó facilitou relacionar o texto com a árvore.",
      "nao_se_aplica": false
    },
    {
      "id": "D2",
      "titulo": "[D2] Os campos \"esperado\", \"encontrado\" e \"dica\" me ajudaram a corrigir o erro sintático.",
      "nao_se_aplica": false
    },
    {
      "id": "D3",
      "titulo": "[D3] Ficou claro quando um erro era léxico e quando era sintático, e por que o parser não foi executado.",
      "nao_se_aplica": false
    },
    {
      "id": "D4",
      "titulo": "[D4] Analisar um subconjunto de Python, que já conheço, facilitou focar nas etapas da compilação.",
      "nao_se_aplica": false
    },
    {
      "id": "D5",
      "titulo": "[D5] Consegui usar a ferramenta apenas com o teclado.",
      "nao_se_aplica": true
    },
    {
      "id": "D6",
      "titulo": "[D6] Os exemplos prontos foram suficientes para explorar a ferramenta sem consultar outro material.",
      "nao_se_aplica": false
    },
    {
      "id": "D7",
      "titulo": "[D7] O modo passo a passo (construção da árvore nó a nó) ajudou a entender a ordem da análise.",
      "nao_se_aplica": true
    },
    {
      "id": "IA1",
      "titulo": "[IA1] As explicações do assistente de IA (opcional) estavam corretas e foram úteis.",
      "nao_se_aplica": true
    }
  ],
  "comparativa": {
    "id": "N2",
    "titulo": "[N2] Comparado a estudar a AST apenas pelo livro, slides ou quadro, ver o nó, o token e o código ligados na tela foi:",
    "opcoes": [
      "Muito menos útil",
      "Menos útil",
      "Igualmente útil",
      "Mais útil",
      "Muito mais útil"
    ]
  },
  "gerais": [
    {
      "id": "G1",
      "titulo": "[G1] A interface foi fácil de entender e utilizar."
    },
    {
      "id": "G2",
      "titulo": "[G2] Consegui inserir um código-fonte e executar a análise sem ajuda."
    },
    {
      "id": "G3",
      "titulo": "[G3] As mensagens de erro foram claras e úteis."
    },
    {
      "id": "G4",
      "titulo": "[G4] A tabela de tokens ajudou a compreender a análise léxica."
    },
    {
      "id": "G5",
      "titulo": "[G5] A visualização da AST ajudou a compreender a estrutura do programa."
    },
    {
      "id": "G7",
      "titulo": "[G7] As explicações sobre as etapas da compilação foram úteis."
    },
    {
      "id": "G8",
      "titulo": "[G8] O software contribuiu para minha compreensão sobre compiladores."
    }
  ],
  "abertas": [
    {
      "id": "A1",
      "titulo": "[A1] Você encontrou algum problema técnico ou de usabilidade? Qual?"
    },
    {
      "id": "A2",
      "titulo": "[A2] Quais melhorias você sugere?"
    },
    {
      "id": "A3",
      "titulo": "[A3] Algo na AST ou nas mensagens de erro foi confuso? O quê?"
    },
    {
      "id": "A4",
      "titulo": "[A4] O que mais ajudou você a entender a análise sintática?"
    }
  ]
};

function criarFormulario() {
  const I = INSTRUMENTO;
  const form = FormApp.create(I.titulo);
  form.setDescription(
    'Avaliação anônima de um software educacional que mostra a análise léxica e sintática de um ' +
    'subconjunto de Python (tokens, árvore sintática abstrata e mensagens de erro).\n\n' +
    'Duração estimada: 30 a 40 minutos, incluindo as tarefas na ferramenta.\n' +
    'Não pedimos nome, e-mail, matrícula ou qualquer dado que identifique você. ' +
    'A participação é voluntária: você pode desistir a qualquer momento, sem prejuízo. ' +
    'As respostas serão usadas apenas, de forma agregada, no trabalho da disciplina de Compiladores ' +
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
  const paginaPerfil = form.addPageBreakItem().setTitle('Perfil (sem dados pessoais)');
  tcle.setChoices([
    tcle.createChoice(I.consentimento.aceite, paginaPerfil),
    tcle.createChoice(I.consentimento.recusa, FormApp.PageNavigationType.SUBMIT),
  ]);

  // ---- Perfil
  I.perfil.forEach(function (p) {
    form.addMultipleChoiceItem().setTitle(p.titulo).setChoiceValues(p.opcoes).setRequired(true);
  });

  // ---- Tarefas
  form.addPageBreakItem().setTitle('Tarefas na ferramenta').setHelpText(
    'Abra a ferramenta (http://localhost:8080 ou o endereço informado) e faça as tarefas abaixo, na ordem. ' +
    'Use os exemplos do menu quando precisar. Depois, diga como foi cada uma.'
  );
  I.tarefas.itens.forEach(function (t) {
    form.addMultipleChoiceItem().setTitle(t.titulo).setChoiceValues(I.tarefas.opcoes).setRequired(true);
  });
  form.addParagraphTextItem().setTitle(I.tarefas.aberta.titulo);

  // ---- Objetivas
  form.addPageBreakItem().setTitle('Questões objetivas').setHelpText(
    'Responda usando a ferramenta. Não há penalidade por errar; marque "Não sei" se for o caso.'
  );
  I.objetivas.forEach(function (q) {
    form.addMultipleChoiceItem().setTitle(q.titulo).setChoiceValues(q.opcoes).setRequired(true);
  });

  // ---- SUS
  form.addPageBreakItem().setTitle('Usabilidade (System Usability Scale)').setHelpText(
    'Marque de 1 (discordo totalmente) a 5 (concordo totalmente). Responda a todas: ' +
    'se não souber, marque 3. Versão brasileira de Lourenço, Carmona e Lopes (2022).'
  );
  I.sus.forEach(function (s) { escala(form, s.titulo, I.escala_concordancia, true); });
  form.addMultipleChoiceItem().setTitle(I.adjetivo.titulo).setChoiceValues(I.adjetivo.opcoes).setRequired(true);

  // ---- Novidade
  form.addPageBreakItem().setTitle('A proposta da ferramenta').setHelpText(
    'Estas perguntas avaliam o diferencial do software: a ligação entre árvore, token e código, ' +
    'as mensagens de erro com esperado/encontrado/dica e o modo passo a passo.'
  );
  I.novidade.forEach(function (n) {
    if (n.nao_se_aplica) {
      form.addMultipleChoiceItem().setTitle(n.titulo)
        .setHelpText('1 = discordo totalmente; 5 = concordo totalmente. Marque "Não se aplica" se não usou o recurso.')
        .setChoiceValues(['1', '2', '3', '4', '5', 'Não se aplica']).setRequired(true);
    } else {
      escala(form, n.titulo, I.escala_concordancia, true);
    }
  });
  form.addMultipleChoiceItem().setTitle(I.comparativa.titulo).setChoiceValues(I.comparativa.opcoes).setRequired(true);

  // ---- Gerais
  form.addPageBreakItem().setTitle('Objetivos educacionais');
  I.gerais.forEach(function (g) { escala(form, g.titulo, I.escala_concordancia, true); });

  // ---- Abertas
  form.addPageBreakItem().setTitle('Comentários (opcionais)').setHelpText(
    'Não escreva seu nome nem informações que permitam identificar você.'
  );
  I.abertas.forEach(function (a) { form.addParagraphTextItem().setTitle(a.titulo); });

  Logger.log('Link de EDIÇÃO: ' + form.getEditUrl());
  Logger.log('Link para RESPONDER (envie aos colegas): ' + form.getPublishedUrl());
}

function escala(form, titulo, e, obrigatoria) {
  form.addScaleItem().setTitle(titulo).setBounds(e.min, e.max)
    .setLabels(e.rotulo_min, e.rotulo_max).setRequired(obrigatoria);
}

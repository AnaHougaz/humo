# (chave, pergunta, extremos da escala, ruim_alto, ícone provisório)
# ruim_alto=True: o 5 é o pior (ex.: tristeza), então o rosto triste fica à direita.
CAMPOS = [
    ("humor", "Como você se sentiu hoje?", "muito mal ↔ muito bem", False, "WB_SUNNY"),
    ("tristeza", "Sentiu tristeza ou vazio?", "nada ↔ o dia todo", True, "WATER_DROP"),
    ("prazer", "Conseguiu sentir prazer nas atividades?", "nenhum ↔ muito", False, "LOCAL_FLORIST"),
    ("ansiedade", "Sentiu preocupação ou medo excessivo?", "nada ↔ muito", True, "AIR"),
    ("irritabilidade", "Ficou irritado com facilidade?", "nada ↔ muito", True, "THUNDERSTORM"),
    ("energia", "Como estava sua disposição?", "esgotado ↔ muito alta", False, "WB_TWILIGHT"),
    ("necessidade_sono", "Sentiu necessidade de dormir normalmente?", "nenhuma ↔ normal ou muita", False, "NIGHTLIGHT"),
    ("concentracao", "Conseguiu manter a atenção?", "nada ↔ totalmente", False, "LANDSCAPE"),
    ("pensamentos", "Seus pensamentos estavam acelerados?", "nada ↔ muito", True, "CLOUD"),
    ("atividade", "Sentiu necessidade de fazer muitas coisas?", "nada ↔ muito", True, "FOREST"),
    ("impulsividade", "Fez algo sem pensar nas consequências?", "nada ↔ muito", True, "WAVES"),
    ("socializacao", "Teve vontade de interagir com outras pessoas?", "nenhuma ↔ muita", False, "EMOJI_NATURE"),
    ("apetite", "Como foi seu apetite?", "muito baixo ↔ muito aumentado", False, "ECO"),
    ("autocuidado", "Conseguiu cuidar de si mesmo?", "nada ↔ totalmente", False, "SPA"),
    ("dor_fisica", "Dores físicas (corpo, cabeça, tensão)?", "nenhuma ↔ muito fortes", True, "HEALING"),
    ("dor_emocional", "Dor emocional hoje?", "nenhuma ↔ muito forte", True, "FAVORITE_BORDER"),
]
ATIVIDADES = ["Exercício físico", "Trabalho/estudo", "Estive com pessoas", "Lazer/hobby",
              "Saí de casa", "Meditação/relaxamento", "Contato com natureza"]
SEGURANCA = ["Não tive pensamentos desse tipo",
             "Tive pensamentos de querer morrer",
             "Tive pensamentos de me machucar",
             "Tenho intenção ou plano de me machucar"]
# ícones provisórios das telas que não são escala
EXTRAS = {"sono_horas": "BEDTIME", "atividades": "HIKING", "seguranca": "HEALTH_AND_SAFETY",
          "observacao": "EDIT_NOTE", "inicio": "SPA", "fim": "SPA"}


PERGUNTA_ATIVIDADES = "O que você fez hoje?"
PERGUNTA_SEGURANCA = "Algum desses pensamentos passou hoje?"

TAM_PERGUNTA = 26   # título em negrito
TAM_OPCAO = 20      # texto das opções de resposta
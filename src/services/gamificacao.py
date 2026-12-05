"""Sequência de dias e conquistas (estilo Duolingo). Tudo é calculado a partir das datas já registradas:
não precisa de tabela nova no banco."""
from datetime import date, timedelta

LETRAS = ["S", "T", "Q", "Q", "S", "S", "D"]  # segunda ... domingo

# (chave, nome, descrição, ícone, tipo, meta)
# tipo "seq"   = dias SEGUIDOS (vale a melhor sequência já feita)
# tipo "total" = dias registrados no total
CONQUISTAS = [
    ("semente", "Semente", "Fez o primeiro registro.", "ECO", "total", 1),
    ("aprendiz", "Aprendiz", "Registrou 3 dias seguidos.", "SCHOOL", "seq", 3),
    ("abelha", "Abelha operária", "Registrou 7 dias seguidos.", "EMOJI_NATURE", "seq", 7),
    ("formiga", "Formiguinha firme", "Registrou 14 dias seguidos.", "NATURE", "seq", 14),
    ("jardim", "Jardim florido", "Registrou 30 dias seguidos.", "LOCAL_FLORIST", "seq", 30),
    ("arvore", "Árvore forte", "Registrou 60 dias seguidos.", "PARK", "seq", 60),
    ("floresta", "Floresta", "Registrou 100 dias seguidos.", "FOREST", "seq", 100),
    ("persistente", "Persistente", "Registrou 50 dias no total, mesmo com pausas.", "EMOJI_EVENTS", "total", 50),
]

def sequencias(datas, hoje=None):
    """datas: iterável de 'AAAA-MM-DD' -> (atual, melhor, registrou_hoje).
    A sequência atual continua viva se você registrou hoje OU ontem (ainda dá tempo de registrar hoje)."""
    hoje = hoje or date.today()
    ds = sorted({date.fromisoformat(d) for d in datas if d <= hoje.isoformat()})
    melhor = cur = 0
    prev = None
    for d in ds:
        cur = cur + 1 if prev and (d - prev).days == 1 else 1
        melhor = max(melhor, cur)
        prev = d
    s = set(ds)
    d = hoje if hoje in s else hoje - timedelta(days=1)
    atual = 0
    while d in s:
        atual += 1
        d -= timedelta(days=1)
    return atual, melhor, hoje in s

def semana(datas, hoje=None):
    """Últimos 7 dias (terminando hoje) -> [(date, registrou)]."""
    hoje = hoje or date.today()
    s = set(datas)
    dias = [hoje - timedelta(days=i) for i in range(6, -1, -1)]
    return [(d, d.isoformat() in s) for d in dias]

def conquistas(datas, hoje=None):
    atual, melhor, _ = sequencias(datas, hoje)
    total = len(set(datas))
    out = []
    for chave, nome, descr, icone, tipo, meta in CONQUISTAS:
        ok = (melhor if tipo == "seq" else total) >= meta
        ref = atual if tipo == "seq" else total
        out.append(dict(chave=chave, nome=nome, descr=descr, icone=icone, tipo=tipo, meta=meta, ok=ok,
                        prog=1.0 if ok else min(ref / meta, 0.99), falta=0 if ok else max(meta - ref, 0)))
    return out

def mensagem(atual, melhor, registrou_hoje):
    """Texto motivador, sem culpa."""
    if atual == 0:
        if melhor == 0:
            return "Comece hoje: um dia de registro já é um começo."
        return "Recomeçar também conta. Registre hoje e comece uma nova sequência."
    if not registrou_hoje:
        return f"Registre hoje para manter seus {atual} dia(s) seguidos."
    if atual > 1 and atual >= melhor:
        return "Essa é a sua melhor sequência até agora. Volte amanhã!"
    return "Registro de hoje feito. Volte amanhã!"
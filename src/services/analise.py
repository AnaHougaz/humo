from datetime import date, timedelta
from statistics import mean, correlation, StatisticsError
from src.config import CAMPOS, ATIVIDADES

ROT = {c[0]: c[1] for c in CAMPOS}
ROT["sono_horas"] = "Horas de sono"

def le(k, x): return lambda r: r.get(k) is not None and r[k] <= x
def ge(k, x): return lambda r: r.get(k) is not None and r[k] >= x
def todos(*ps): return lambda r: all(p(r) for p in ps)
def algum(*ps): return lambda r: any(p(r) for p in ps)

def episodios(rows, pred):
    """Sequências de dias CONSECUTIVOS em que pred é verdadeira -> [(inicio, fim, dias)]"""
    eps, cur = [], []
    for r in rows:
        ok = pred(r)
        quebra = cur and (not ok or (date.fromisoformat(r["data"]) - date.fromisoformat(cur[-1])).days > 1)
        if quebra:
            eps.append(cur); cur = []
        if ok:
            cur.append(r["data"])
    if cur:
        eps.append(cur)
    return [(e[0], e[-1], len(e)) for e in eps]

MONITORADOS = [
    ("Humor baixo", "humor", le("humor", 2)),
    ("Tristeza intensa", "tristeza", ge("tristeza", 4)),
    ("Ansiedade alta", "ansiedade", ge("ansiedade", 4)),
    ("Irritabilidade alta", "irritabilidade", ge("irritabilidade", 4)),
    ("Pensamentos acelerados", "pensamentos", ge("pensamentos", 4)),
    ("Impulsividade alta", "impulsividade", ge("impulsividade", 4)),
    ("Dor emocional forte", "dor_emocional", ge("dor_emocional", 4)),
    ("Dor física forte", "dor_fisica", ge("dor_fisica", 4)),
    ("Sono curto (≤5h)", "sono_horas", le("sono_horas", 5)),
]

def resumo(rows):
    """Frequência, intensidade, duração e recorrência de cada sintoma."""
    out = []
    for nome, campo, pred in MONITORADOS:
        dias = [r for r in rows if pred(r)]
        eps = episodios(rows, pred)
        out.append(dict(nome=nome, dias=len(dias), total=len(rows),
                        media=round(mean(r[campo] for r in dias), 1) if dias else None,
                        episodios=len(eps), maior=max((e[2] for e in eps), default=0),
                        recorrente=len(eps) > 1, eps=eps))
    return out

def observacoes(rows):
    """Padrões para LEVAR à consulta. Não são diagnóstico."""
    maior = lambda p: max((e[2] for e in episodios(rows, p)), default=0)
    obs = []
    n = maior(todos(le("sono_horas", 5), le("necessidade_sono", 2), ge("energia", 4)))
    if n >= 4:
        obs.append(f"Por {n} dias seguidos você dormiu pouco, sem sentir necessidade de dormir e com energia alta. Vale contar ao seu profissional.")
    n = maior(algum(le("humor", 2), ge("tristeza", 4), le("prazer", 2)))
    if n >= 14:
        obs.append(f"Humor baixo, tristeza ou perda de prazer por {n} dias seguidos (2 semanas ou mais). Vale conversar com seu profissional.")
    if len(rows) >= 14:
        pct = sum(1 for r in rows if ge("ansiedade", 4)(r)) / len(rows)
        if pct >= 0.5:
            obs.append(f"Ansiedade alta em {round(pct * 100)}% dos dias registrados.")
    cut = (date.today() - timedelta(days=14)).isoformat()
    risco = sum(1 for r in rows if r["data"] >= cut and (r.get("seguranca") or 0) > 0)
    if risco:
        obs.append(f"Você registrou pensamentos de risco em {risco} dia(s) nas últimas 2 semanas. Fale com seu profissional. CVV: 188 · SAMU: 192.")
    return obs

def mudancas(rows):
    hoje = date.today()
    a, b, h = [(hoje + timedelta(days=d)).isoformat() for d in (-7, -14, 1)]
    def media(c, ini, fim):
        vs = [r[c] for r in rows if r.get(c) is not None and ini <= r["data"] < fim]
        return mean(vs) if vs else None
    out = []
    for c in ["sono_horas"] + [k for k, *_ in CAMPOS]:
        atual, ant = media(c, a, h), media(c, b, a)
        if atual is None or ant is None:
            continue
        if abs(atual - ant) >= (1.0 if c == "sono_horas" else 0.8):
            out.append(f"{ROT[c]}: {ant:.1f} → {atual:.1f}")
    return out

PARES = [("sono_horas", "humor"), ("sono_horas", "ansiedade"), ("sono_horas", "energia"),
         ("dor_fisica", "humor"), ("dor_emocional", "sono_horas"), ("socializacao", "humor")]

def associacoes(rows):
    out = []
    for x, y in PARES:
        pts = [(r[x], r[y]) for r in rows if r.get(x) is not None and r.get(y) is not None]
        if len(pts) < 10:
            continue
        try:
            c = correlation([p[0] for p in pts], [p[1] for p in pts])
        except StatisticsError:
            continue
        if abs(c) >= 0.4:
            sent = "tendem a subir juntos" if c > 0 else "tendem a andar em sentidos opostos"
            out.append(f"{ROT[x]} e {ROT[y]} {sent} (r={c:.2f})")
    for a in ATIVIDADES:
        tem = lambda r: a in (r.get("atividades") or "").split(",")
        com = [r["humor"] for r in rows if tem(r) and r.get("humor") is not None]
        sem = [r["humor"] for r in rows if not tem(r) and r.get("humor") is not None]
        if len(com) >= 3 and len(sem) >= 3 and abs(mean(com) - mean(sem)) >= 0.7:
            out.append(f"Humor médio {mean(com):.1f} nos dias com “{a}” vs {mean(sem):.1f} sem")
    return out

BONS = [
    ("Humor bom", ge("humor", 4)),
    ("Ansiedade baixa", le("ansiedade", 2)),
    ("Sono de 7 a 9h", lambda r: r.get("sono_horas") is not None and 7 <= r["sono_horas"] <= 9),
    ("Energia boa", ge("energia", 4)),
    ("Pouca dor emocional", le("dor_emocional", 2)),
    ("Pouca dor física", le("dor_fisica", 2)),
    ("Autocuidado em dia", ge("autocuidado", 4)),
]

def sequencias_boas(rows):
    """Dias seguidos (até hoje ou ontem) com cada indicador bom -> [(nome, dias)], maior primeiro."""
    mapa = {r["data"]: r for r in rows}
    out = []
    for nome, pred in BONS:
        d = date.today()
        if d.isoformat() not in mapa:
            d -= timedelta(days=1)
        n = 0
        while d.isoformat() in mapa and pred(mapa[d.isoformat()]):
            n += 1
            d -= timedelta(days=1)
        if n:
            out.append((nome, n))
    return sorted(out, key=lambda x: -x[1])


CURTO = {"humor": "Humor", "tristeza": "Tristeza", "prazer": "Prazer", "ansiedade": "Ansiedade",
         "irritabilidade": "Irritabilidade", "energia": "Energia", "necessidade_sono": "Necessidade de sono",
         "concentracao": "Concentração", "pensamentos": "Pensamentos acelerados",
         "atividade": "Vontade de fazer muitas coisas", "impulsividade": "Impulsividade",
         "socializacao": "Vontade de socializar", "apetite": "Apetite", "autocuidado": "Autocuidado",
         "dor_fisica": "Dor física", "dor_emocional": "Dor emocional"}

DESCR = {
    "Humor baixo": "Dias em que o humor ficou em 1 ou 2 (de 5).",
    "Tristeza intensa": "Dias com tristeza ou vazio em 4 ou 5.",
    "Ansiedade alta": "Dias com preocupação ou medo em 4 ou 5.",
    "Irritabilidade alta": "Dias com irritação fácil em 4 ou 5.",
    "Pensamentos acelerados": "Dias com pensamentos acelerados em 4 ou 5.",
    "Impulsividade alta": "Dias em que agiu sem pensar nas consequências (4 ou 5).",
    "Dor emocional forte": "Dias com dor emocional em 4 ou 5.",
    "Dor física forte": "Dias com dor física em 4 ou 5.",
    "Sono curto (≤5h)": "Dias em que dormiu 5 horas ou menos.",
}

def frequencia(pct):
    return ("raro" if pct < 10 else "às vezes" if pct < 30
            else "frequente" if pct < 60 else "quase todos os dias")

def padroes(rows):
    """resumo() + explicação e classificação de frequência."""
    out = []
    for p in resumo(rows):
        p["descr"] = DESCR.get(p["nome"], "")
        p["pct"] = round(100 * p["dias"] / p["total"]) if p["total"] else 0
        p["freq"] = frequencia(p["pct"])
        out.append(p)
    return out

def medias(rows):
    out = []
    for k, *_ in CAMPOS:
        vs = [r[k] for r in rows if r.get(k) is not None]
        if vs:
            out.append((k, CURTO[k], mean(vs)))
    return out
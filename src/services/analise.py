from datetime import date, timedelta
from statistics import mean, correlation, StatisticsError
from src.config import CAMPOS, ATIVIDADES, EXTRAS
from math import atanh, sqrt
from statistics import mean, correlation, StatisticsError, NormalDist

# Nomes curtos (widgets, mudanças, associações)
CURTO = {"humor": "Humor", "tristeza": "Tristeza", "prazer": "Prazer", "ansiedade": "Ansiedade",
         "irritabilidade": "Irritabilidade", "energia": "Energia", "necessidade_sono": "Necessidade de sono",
         "concentracao": "Concentração", "pensamentos": "Pensamentos acelerados",
         "atividade": "Vontade de fazer muitas coisas", "impulsividade": "Impulsividade",
         "socializacao": "Vontade de socializar", "apetite": "Apetite", "autocuidado": "Autocuidado",
         "dor_fisica": "Dor física", "dor_emocional": "Dor emocional", "sono_horas": "Sono"}

ROT = dict(CURTO)
ROT["sono_horas"] = "Horas de sono"

# Tudo que a interface precisa saber sobre cada indicador (vem do config)
META = {c[0]: dict(pergunta=c[1], extremos=c[2], ruim_alto=c[3], icone=c[4]) for c in CAMPOS}
META["sono_horas"] = dict(pergunta="Quantas horas você dormiu?", extremos="pouco ↔ 10 h ou mais",
                          ruim_alto=False, icone=EXTRAS.get("sono_horas", "BEDTIME"))

# Como os widgets são agrupados na tela
GRUPOS = [
    ("Sono", ["sono_horas", "necessidade_sono"]),
    ("Humor e emoções", ["humor", "tristeza", "prazer", "ansiedade", "irritabilidade", "dor_emocional"]),
    ("Energia e mente", ["energia", "concentracao", "pensamentos", "atividade", "impulsividade"]),
    ("Corpo e rotina", ["apetite", "autocuidado", "dor_fisica", "socializacao"]),
]

def le(k, x): return lambda r: r.get(k) is not None and r[k] <= x
def ge(k, x): return lambda r: r.get(k) is not None and r[k] >= x
def todos(*ps): return lambda r: all(p(r) for p in ps)
def algum(*ps): return lambda r: any(p(r) for p in ps)

def fmt(x):
    """1 casa decimal com vírgula."""
    return f"{x:.1f}".replace(".", ",")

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


# ----------------------------------------------------------------- widgets por indicador

def media_campo(rows, k):
    vs = [r[k] for r in rows if r.get(k) is not None]
    return mean(vs) if vs else None

def delta(rows, ant, k):
    """Média atual − média do período anterior (None se faltar dado)."""
    m, a = media_campo(rows, k), media_campo(ant, k)
    return None if m is None or a is None else m - a

def seta(d, lim=0.3):
    return "" if d is None else "▲" if d >= lim else "▼" if d <= -lim else "="

def critico(k):
    """Dia 'em destaque' do indicador: sono curto, valor alto (se 5 é o pior) ou valor baixo (se 5 é o melhor)."""
    if k == "sono_horas":
        return le(k, 5)
    return ge(k, 4) if META[k]["ruim_alto"] else le(k, 2)

def rotulo_critico(k):
    if k == "sono_horas":
        return "dias com 5 h de sono ou menos"
    return "dias com valor 4 ou 5" if META[k]["ruim_alto"] else "dias com valor 1 ou 2"

def extremos(k):
    e1, _, e2 = META[k]["extremos"].partition("↔")
    return e1.strip(), e2.strip()

def leitura(k, m, n):
    """Mini texto que traduz a média em palavras (descritivo, sem julgar)."""
    if m is None:
        return ""
    if k == "sono_horas":
        faixa = ("abaixo de 6 h" if m < 6 else "um pouco abaixo de 7 h" if m < 7
                 else "dentro da faixa de 7 a 9 h" if m <= 9 else "acima de 9 h")
        return f"Média de {fmt(m)} h por noite em {n} dia(s) registrados, {faixa} (referência comum para adultos)."
    e1, e2 = extremos(k)
    perto = (f"mais perto de “{e1}”" if m < 2.5 else f"mais perto de “{e2}”" if m > 3.5
             else "no meio da escala")
    return f"Média {fmt(m)} de 5 em {n} dia(s) registrados, {perto}."

def detalhe(rows, ant, k, dias):
    """Tudo que o painel de detalhe de um indicador mostra. `dias` = lista de date do período."""
    sono = k == "sono_horas"
    mapa = {r["data"]: r[k] for r in rows if r.get(k) is not None}
    vs = list(mapa.values())
    media = mean(vs) if vs else None
    ant_m = media_campo(ant, k)
    pred = critico(k)
    eps = episodios(rows, pred)
    d = dict(
        k=k, media=media, anterior=ant_m, n=len(vs),
        delta=None if media is None or ant_m is None else media - ant_m,
        serie=[(x.isoformat(), mapa.get(x.isoformat())) for x in dias],
        dist=None if sono else [sum(1 for v in vs if round(v) == i) for i in range(1, 6)],
        dias_criticos=sum(1 for r in rows if pred(r)),
        maior_seq=max((e[2] for e in eps), default=0), episodios=len(eps),
        leitura=leitura(k, media, len(vs)),
        associacoes=[a for a in associacoes(rows) if ROT[k] in a],
    )
    if vs:
        d["maior"] = max(mapa.items(), key=lambda kv: kv[1])
        d["menor"] = min(mapa.items(), key=lambda kv: kv[1])
    if sono:
        d["faixas"] = dict(curto=sum(1 for v in vs if v <= 5), ideal=sum(1 for v in vs if 7 <= v <= 9),
                           longo=sum(1 for v in vs if v > 9))
    return d
    # ----------------------------------------------------------------- aba Padrões (visual + estatística)

MIN_DIAS = 3  # mínimo de dias registrados em cada semana para comparar
# lag 1: x de hoje -> y de amanhã. Se o sono de um dia já é a noite ANTERIOR a esse dia, remova estes pares.
PARES_LAG = [("sono_horas", "humor"), ("sono_horas", "energia"), ("sono_horas", "ansiedade")]


def _vals(rows, c, ini, fim):
    return [r[c] for r in rows if r.get(c) is not None and ini <= r["data"] < fim]


def mudancas_detalhe(rows):
    """Semana atual (7 dias, hoje incluído) vs 7 dias anteriores, com dados para o visual."""
    hoje = date.today()
    a, b, h = [(hoje + timedelta(days=d)).isoformat() for d in (-6, -13, 1)]
    datas = [(hoje + timedelta(days=d)).isoformat() for d in range(-13, 1)]
    por_dia = {r["data"]: r for r in rows}
    out = []
    for c in ["sono_horas"] + [k for k, *_ in CAMPOS]:
        atual, ant = _vals(rows, c, a, h), _vals(rows, c, b, a)
        if len(atual) < MIN_DIAS or len(ant) < MIN_DIAS:
            continue
        ma, mb = mean(atual), mean(ant)
        d = ma - mb
        if abs(d) < (1.0 if c == "sono_horas" else 0.8):
            continue
        out.append(dict(k=c, nome=ROT[c], ant=mb, atual=ma, delta=d,
                        pior=(d > 0) == META[c]["ruim_alto"],   # foi para o lado que costuma pesar mais
                        n_ant=len(ant), n_atual=len(atual),
                        serie=[(por_dia.get(x) or {}).get(c) for x in datas]))
    return sorted(out, key=lambda m: -abs(m["delta"]) / (4 if m["k"] == "sono_horas" else 1))


def _pares(rows, x, y, lag=0):
    por_dia = {r["data"]: r for r in rows}
    pts = []
    for d, r in por_dia.items():
        r2 = por_dia.get((date.fromisoformat(d) + timedelta(days=lag)).isoformat())
        if r2 and r.get(x) is not None and r2.get(y) is not None:
            pts.append((r[x], r2[y]))
    return pts


def _pvalor(rho, n):
    """p-valor aproximado (transformação de Fisher, ajustada para Spearman)."""
    if n < 5 or abs(rho) >= 1:
        return None
    z = atanh(rho) * sqrt((n - 3) / 1.06)
    return 2 * (1 - NormalDist().cdf(abs(z)))


def forca(r):
    a = abs(r)
    return "forte" if a >= 0.7 else "moderada" if a >= 0.5 else "leve"


def frase_assoc(a):
    mais = "maior" if a["r"] > 0 else "menor"
    x, y = ROT[a["x"]].lower(), ROT[a["y"]].lower()
    if a["lag"]:
        return f"Dias com mais {x} costumam ser seguidos por {y} {mais} no dia seguinte."
    return f"Dias com mais {x} tendem a ter {y} {mais}."


def associacoes_detalhe(rows):
    out = []
    for lag, pares in ((0, PARES), (1, PARES_LAG)):
        for x, y in pares:
            pts = _pares(rows, x, y, lag)
            if len(pts) < 10:
                continue
            try:
                rho = correlation([p[0] for p in pts], [p[1] for p in pts], method="ranked")
            except StatisticsError:      # todos os valores iguais
                continue
            p = _pvalor(rho, len(pts))
            if abs(rho) >= 0.4 and p is not None and p < 0.05:
                out.append(dict(tipo="corr", x=x, y=y, lag=lag, r=rho, n=len(pts), p=p, peso=abs(rho)))
    for atv in ATIVIDADES:
        tem = lambda r: atv in (r.get("atividades") or "").split(",")
        com = [r["humor"] for r in rows if tem(r) and r.get("humor") is not None]
        sem = [r["humor"] for r in rows if not tem(r) and r.get("humor") is not None]
        if len(com) >= 3 and len(sem) >= 3 and abs(mean(com) - mean(sem)) >= 0.7:
            out.append(dict(tipo="atividade", nome=atv, com=mean(com), sem=mean(sem),
                            n_com=len(com), n_sem=len(sem), peso=abs(mean(com) - mean(sem)) / 4))
    return sorted(out, key=lambda a: (a["tipo"] != "corr", -a["peso"]))


# ----------------------------------------------------------------- dados sempre visíveis (gráficos)

def comparativo_semanas(rows):
    """TODOS os indicadores: média dos últimos 7 dias vs 7 anteriores (None se não houver dado)."""
    hoje = date.today()
    a, b, h = [(hoje + timedelta(days=d)).isoformat() for d in (-6, -13, 1)]
    out = []
    for c in ["sono_horas"] + [k for k, *_ in CAMPOS]:
        atual, ant = _vals(rows, c, a, h), _vals(rows, c, b, a)
        ma = mean(atual) if atual else None
        mb = mean(ant) if ant else None
        d = None if ma is None or mb is None else ma - mb
        lim = 1.0 if c == "sono_horas" else 0.8
        mudou = d is not None and len(atual) >= MIN_DIAS and len(ant) >= MIN_DIAS and abs(d) >= lim
        out.append(dict(k=c, nome=ROT[c], ant=mb, atual=ma, n_ant=len(ant), n_atual=len(atual),
                        delta=d, mudou=mudou))
    return out


def associacoes_todas(rows):
    """TODOS os pares analisados; r = None quando faltam dados (a barra aparece vazia)."""
    out = []
    for lag, pares in ((0, PARES), (1, PARES_LAG)):
        for x, y in pares:
            pts = _pares(rows, x, y, lag)
            r = p = None
            if len(pts) >= 10:
                try:
                    r = correlation([q[0] for q in pts], [q[1] for q in pts], method="ranked")
                    p = _pvalor(r, len(pts))
                except StatisticsError:
                    r = None
            out.append(dict(x=x, y=y, lag=lag, r=r, n=len(pts), p=p,
                            sig=r is not None and abs(r) >= 0.4 and p is not None and p < 0.05))
    return out


def atividades_humor(rows):
    """Humor médio com e sem cada atividade (None se não houver dia)."""
    out = []
    for atv in ATIVIDADES:
        tem = lambda r: atv in (r.get("atividades") or "").split(",")
        com = [r["humor"] for r in rows if tem(r) and r.get("humor") is not None]
        sem = [r["humor"] for r in rows if not tem(r) and r.get("humor") is not None]
        out.append(dict(nome=atv, com=mean(com) if com else None, sem=mean(sem) if sem else None,
                        n_com=len(com), n_sem=len(sem)))
    return out
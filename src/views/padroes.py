import flet as ft
import flet_charts as fch
from datetime import date, timedelta
from src import database as db
from src.config import ATIVIDADES
from src.services import analise as an
from src.views import graficos as gr
from src.ui import titulo, cartao, seletor

C = ft.Colors
TRILHA = "#EEEEEE"
BORDA = "#E0E0E0"
CENTRO = ft.CrossAxisAlignment.CENTER
STRETCH = ft.CrossAxisAlignment.STRETCH

# indicador -> cor na pizza
EMOCOES = [
    ("humor", "#FBC02D"),
    ("tristeza", "#1E88E5"),
    ("prazer", "#43A047"),
    ("ansiedade", "#FB8C00"),
    ("irritabilidade", "#E53935"),
    ("dor_emocional", "#8E24AA"),
]
COR_HORAS, COR_NECESSIDADE = "#3949AB", "#00ACC1"

# 1 a 5: humor (alto = bom) e ansiedade (alto = pior)
COR_HUMOR = {1: "#E53935", 2: "#FB8C00", 3: "#FBC02D", 4: "#9CCC65", 5: "#43A047"}
COR_ANSIEDADE = {i: COR_HUMOR[6 - i] for i in range(1, 6)}

DIAS_SEMANA = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]

# ---- atividades: nomes vêm do config; ícones são adivinhados pelo nome (ajuste aqui se quiser)
NOMES = list(ATIVIDADES)  # se ATIVIDADES for dict, usa as chaves
ICONES_ATIVIDADE = {}     # exemplo: {"Caminhada": "DIRECTIONS_WALK"}
if isinstance(ATIVIDADES, dict):
    ICONES_ATIVIDADE.update({k: v for k, v in ATIVIDADES.items() if isinstance(v, str)})
_PALAVRAS = [
    ("exerc", "FITNESS_CENTER"), ("academ", "FITNESS_CENTER"), ("caminh", "DIRECTIONS_WALK"),
    ("corrida", "DIRECTIONS_RUN"), ("trabalh", "WORK_OUTLINE"), ("estud", "SCHOOL"),
    ("leitur", "MENU_BOOK"), ("livro", "MENU_BOOK"), ("amig", "PEOPLE"), ("famil", "FAMILY_RESTROOM"),
    ("medit", "SELF_IMPROVEMENT"), ("music", "MUSIC_NOTE"), ("músic", "MUSIC_NOTE"),
    ("jog", "SPORTS_ESPORTS"), ("cozin", "RESTAURANT"), ("descans", "HOTEL"), ("sesta", "HOTEL"),
    ("parque", "PARK"), ("natureza", "PARK"), ("ar livre", "PARK"), ("filme", "TV"), ("séri", "TV"),
    ("terapia", "PSYCHOLOGY"), ("festa", "CELEBRATION"), ("viag", "FLIGHT"), ("café", "LOCAL_CAFE"),
]


def icone_atividade(nome):
    if nome in ICONES_ATIVIDADE:
        return getattr(ft.Icons, str(ICONES_ATIVIDADE[nome]).upper(), ft.Icons.CIRCLE_OUTLINED)
    n = nome.lower()
    for trecho, ic in _PALAVRAS:
        if trecho in n:
            return getattr(ft.Icons, ic, ft.Icons.CIRCLE_OUTLINED)
    return ft.Icons.CIRCLE_OUTLINED


def atividades_do_registro(r):
    return [a for a in (r.get("atividades") or "").split(",") if a]


# ------------------------------------------------------------------ utilidades

def _abrir(page, dlg):
    page.show_dialog(dlg) if hasattr(page, "show_dialog") else page.open(dlg)


def _fechar(page, dlg):
    page.pop_dialog() if hasattr(page, "pop_dialog") else page.close(dlg)


def cabecalho(page, texto, subtitulo, info_titulo, info_textos):
    def info(e):
        dlg = ft.AlertDialog(
            title=ft.Text(info_titulo),
            content=ft.Column([ft.Text(t) for t in info_textos], scroll=ft.ScrollMode.AUTO,
                              height=260, spacing=10),
            actions=[ft.TextButton("Fechar", on_click=lambda e: _fechar(page, dlg))])
        _abrir(page, dlg)
    return ft.Row([
        ft.Column([ft.Text(texto, size=20), ft.Text(subtitulo, size=12, color=C.BLACK_54)],
                  spacing=0, expand=True),
        ft.IconButton(ft.Icons.INFO_OUTLINE, on_click=info)],
        vertical_alignment=CENTRO)


def _num(v):
    return "—" if v is None else f"{v:g}".replace(".", ",")


def _med(v):
    return "—" if v is None else an.fmt(v)


def _cor(escala, v):
    return escala[max(1, min(5, round(v)))]


def legenda_item(cor, nome, valor):
    return ft.Row([ft.Container(width=12, height=12, bgcolor=cor, border_radius=3),
                   ft.Text(nome, size=14, expand=True),
                   ft.Text(valor, size=14)], spacing=8)


def barra(frac, cor, h=8):
    """Barra 0..1. Sem valor = só a trilha."""
    if not frac or frac <= 0:
        return ft.Container(height=h, bgcolor=TRILHA, border_radius=3)
    p = max(1, min(99, round(frac * 100)))
    return ft.Row([ft.Container(expand=p, height=h, bgcolor=cor, border_radius=3),
                   ft.Container(expand=100 - p, height=h, bgcolor=TRILHA, border_radius=3)], spacing=0)


def barras_dia(datas, mapa, escala, altura=90):
    """Uma barra por dia, altura = valor (1 a 5), cor pela escala. Dia sem registro = tracinho cinza."""
    cols = []
    for d in datas:
        v = mapa.get(d.isoformat())
        h = 4 if v is None else max(8, round(altura * v / 5))
        cor = TRILHA if v is None else _cor(escala, v)
        tip = d.strftime("%d/%m") + ": " + ("sem registro" if v is None else _num(v))
        cols.append(ft.Container(expand=True, height=h, bgcolor=cor, border_radius=2, tooltip=tip))
    return ft.Row(cols, spacing=1 if len(datas) > 40 else 2,
                  vertical_alignment=ft.CrossAxisAlignment.END, height=altura)


# ------------------------------------------------------------------ widget: sentimento do dia (pizza)

def pizza(r):
    secoes = []
    for k, cor in EMOCOES:
        v = r.get(k) if r else None
        if v:
            secoes.append(fch.PieChartSection(
                v, title=_num(v), color=cor, radius=58,
                title_style=ft.TextStyle(size=13, color=C.WHITE, weight=ft.FontWeight.BOLD)))
    if not secoes:
        secoes = [fch.PieChartSection(1, color=TRILHA, radius=58)]
    return ft.Container(fch.PieChart(sections=secoes, sections_space=2, center_space_radius=22),
                        width=150, height=150)


def widget_sentimento(page, r, rotulo_dia):
    legenda = [legenda_item(cor, an.CURTO[k], _num(r.get(k) if r else None)) for k, cor in EMOCOES]
    return ft.Column([
        cabecalho(page, "Sentimento do dia", rotulo_dia, "Como ler a pizza", [
            "Cada cor é um indicador do dia, de 1 a 5. A fatia maior é o indicador com valor mais alto "
            "naquele dia, em relação aos outros.",
            "Atenção: para humor e prazer, valor alto é bom; para tristeza, ansiedade, irritabilidade "
            "e dor emocional, valor alto é pior. O número dentro de cada fatia é o valor registrado.",
            "São observações para levar à consulta, não diagnóstico."]),
        cartao(ft.Row([pizza(r), ft.Column(legenda, spacing=8, expand=True)],
                      spacing=14, vertical_alignment=CENTRO))], spacing=6)


# ------------------------------------------------------------------ widget: sono (arcos)

def arco(frac, cor, raio_centro, espessura):
    """Meia-lua: preenche da esquerda para a direita; a metade de baixo fica transparente."""
    f = 0 if frac is None else max(0.0, min(1.0, frac))
    secoes = []
    if f > 0:
        secoes.append(fch.PieChartSection(f, color=cor, radius=espessura))
    if f < 1:
        secoes.append(fch.PieChartSection(1 - f, color=TRILHA, radius=espessura))
    secoes.append(fch.PieChartSection(1, color=C.TRANSPARENT, radius=espessura))
    return fch.PieChart(sections=secoes, sections_space=0, center_space_radius=raio_centro,
                        start_degree_offset=180, width=200, height=200)


def arcos_sono(r):
    horas = r.get("sono_horas") if r else None
    nec = r.get("necessidade_sono") if r else None
    grafico = ft.Stack([
        ft.Container(arco(None if horas is None else horas / 10, COR_HORAS, 78, 16), left=0, top=0),
        ft.Container(arco(None if nec is None else nec / 5, COR_NECESSIDADE, 54, 16), left=0, top=0),
    ], width=200, height=200)
    return ft.Container(grafico, width=200, height=108, clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        alignment=ft.Alignment.TOP_CENTER)


def widget_sono(page, r, rotulo_dia):
    horas = r.get("sono_horas") if r else None
    nec = r.get("necessidade_sono") if r else None
    return ft.Column([
        cabecalho(page, "Sono", rotulo_dia, "Como ler os arcos", [
            "Arco de fora: quantas horas você dormiu, de 0 a 10 h (cheio = 10 h ou mais).",
            "Arco de dentro: o quanto você sentiu necessidade de dormir, de 1 a 5.",
            "Dormir pouco e sentir pouca necessidade de sono ao mesmo tempo é uma combinação que vale "
            "contar ao seu profissional. Não é diagnóstico."]),
        cartao(ft.Column([
            ft.Row([arcos_sono(r)], alignment=ft.MainAxisAlignment.CENTER),
            legenda_item(COR_HORAS, "Horas de sono", "—" if horas is None else f"{_num(horas)} h"),
            legenda_item(COR_NECESSIDADE, "Necessidade de sono", "—" if nec is None else f"{_num(nec)} de 5"),
        ], spacing=8, horizontal_alignment=STRETCH))], spacing=6)


# ------------------------------------------------------------------ widget: atividades (média)

def widget_atividades(page, rows, n):
    total = len(rows)
    cont = {a: 0 for a in NOMES}
    for r in rows:
        feitas = set(atividades_do_registro(r))
        for a in NOMES:
            if a in feitas:
                cont[a] += 1
    linhas = []
    for a in sorted(NOMES, key=lambda x: -cont[x]):
        frac = cont[a] / total if total else 0
        linhas.append(ft.Row([
            ft.Icon(icone_atividade(a), size=20),
            ft.Text(a, size=14, expand=True, max_lines=2),
            ft.Container(barra(frac, C.BLACK), width=80),
            ft.Text(f"{_num(round(frac * 7, 1))}×/sem", size=12, width=62, text_align=ft.TextAlign.RIGHT)],
            spacing=8, vertical_alignment=CENTRO))
    if not linhas:
        linhas = [ft.Text("Nenhuma atividade cadastrada.", color=C.BLACK_54)]
    return ft.Column([
        cabecalho(page, "Atividades", f"média dos últimos {n} dias · {total} dia(s) registrados",
                  "Como ler as atividades", [
            "Cada linha é uma atividade. A barra mostra em qual % dos dias registrados você a fez, e o "
            "número à direita é quantas vezes por semana isso dá, em média.",
            "A lista começa pelas que você mais fez no período escolhido."]),
        cartao(ft.Column(linhas, spacing=10, horizontal_alignment=STRETCH))], spacing=6)


# ------------------------------------------------------------------ widget: humor diário (barras coloridas)

def widget_humor(page, rows, ant, datas):
    mapa = {r["data"]: r["humor"] for r in rows if r.get("humor") is not None}
    m = an.media_campo(rows, "humor")
    d = an.delta(rows, ant, "humor")
    sub = "média do período: " + _med(m)
    if d is not None:
        sub += " " + an.seta(d)
    escala = ft.Row([ft.Text("baixo", size=11, color=C.BLACK_54),
                     *[ft.Container(width=14, height=10, bgcolor=COR_HUMOR[i], border_radius=2) for i in range(1, 6)],
                     ft.Text("alto", size=11, color=C.BLACK_54)], spacing=4, vertical_alignment=CENTRO)
    eixo = ft.Row([ft.Text(datas[0].strftime("%d/%m"), size=11, color=C.BLACK_54),
                   ft.Text(datas[-1].strftime("%d/%m"), size=11, color=C.BLACK_54)],
                  alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    return ft.Column([
        cabecalho(page, "Humor diário", sub, "Como ler o humor diário", [
            "Cada barra é um dia: quanto mais alta, melhor o humor (de 1 a 5). A cor acompanha o valor, "
            "do vermelho (1) ao verde (5).",
            "Um tracinho cinza é um dia sem registro. Passe o mouse (ou segure) sobre a barra para ver "
            "a data e o valor.",
            "A seta compara a média com o período anterior do mesmo tamanho."]),
        cartao(ft.Column([barras_dia(datas, mapa, COR_HUMOR), eixo, escala],
                         spacing=6, horizontal_alignment=STRETCH))], spacing=6)


# ------------------------------------------------------------------ widget: ansiedade (clicável)

def selo_ansiedade(v):
    if v is None:
        return ft.Container(ft.Text("—", size=12), padding=ft.Padding.symmetric(vertical=2, horizontal=8),
                            bgcolor=TRILHA, border_radius=10)
    return ft.Container(ft.Text(f"{_num(v)} de 5", size=12, color=C.WHITE, weight=ft.FontWeight.BOLD),
                        padding=ft.Padding.symmetric(vertical=2, horizontal=8),
                        bgcolor=_cor(COR_ANSIEDADE, v), border_radius=10)


def trio_atividades(tres, hoje):
    """Atividades (e ansiedade) de ontem, hoje e amanhã."""
    por_data = {r["data"]: r for r in tres}
    cols = []
    for rot, d in (("Ontem", hoje - timedelta(days=1)), ("Hoje", hoje), ("Amanhã", hoje + timedelta(days=1))):
        r = por_data.get(d.isoformat())
        ativ = atividades_do_registro(r) if r else []
        if ativ:
            itens = [ft.Row([ft.Icon(icone_atividade(a), size=16), ft.Text(a, size=12, expand=True)], spacing=6)
                     for a in ativ]
        else:
            vazio = "Ainda não registrado" if d > hoje else ("Sem atividades" if r else "Sem registro")
            itens = [ft.Text(vazio, size=12, color=C.BLACK_54)]
        cols.append(ft.Container(
            ft.Column([ft.Text(rot, size=14, weight=ft.FontWeight.BOLD),
                       ft.Text(d.strftime("%d/%m"), size=11, color=C.BLACK_54),
                       selo_ansiedade(r.get("ansiedade") if r else None), *itens],
                      spacing=6, horizontal_alignment=ft.CrossAxisAlignment.START),
            expand=True, padding=8, border=ft.Border.all(1, BORDA), border_radius=10))
    return ft.Row(cols, spacing=6, vertical_alignment=ft.CrossAxisAlignment.START)


def bloco_semana(sem, hoje):
    """Últimos 7 dias: uma barra por dia, altura e cor pela nota de ansiedade (1 a 5)."""
    mapa = {r["data"]: r["ansiedade"] for r in sem if r.get("ansiedade") is not None}
    dias = [hoje - timedelta(days=6 - i) for i in range(7)]
    altura = 80
    cols = []
    for d in dias:
        v = mapa.get(d.isoformat())
        h = 4 if v is None else max(8, round(altura * v / 5))
        cor = TRILHA if v is None else _cor(COR_ANSIEDADE, v)
        eh_hoje = d == hoje
        cols.append(ft.Column([
            ft.Text("—" if v is None else _num(v), size=12, weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER),
            ft.Container(height=h, bgcolor=cor, border_radius=3,
                         tooltip=d.strftime("%d/%m") + ": " + ("sem registro" if v is None else _num(v))),
            ft.Text(DIAS_SEMANA[d.weekday()], size=11, text_align=ft.TextAlign.CENTER,
                    color=C.BLACK if eh_hoje else C.BLACK_54,
                    weight=ft.FontWeight.BOLD if eh_hoje else ft.FontWeight.NORMAL),
        ], expand=True, height=altura + 40, spacing=4,
            alignment=ft.MainAxisAlignment.END, horizontal_alignment=STRETCH))
    n = len(mapa)
    m = an.media_campo(sem, "ansiedade")
    return ft.Column([
        ft.Text("Ocorrências na semana", size=15),
        ft.Text(f"{n} dia(s) com registro nos últimos 7 dias · média {_med(m)}",
                size=12, color=C.BLACK_54),
        ft.Row(cols, spacing=6, vertical_alignment=ft.CrossAxisAlignment.END),
    ], spacing=8)


def bloco_mes(mes):
    """Últimos 30 dias: dias com atividade (check verde) x sem atividade (X vermelho)."""
    com = sum(1 for r in mes if atividades_do_registro(r))
    sem = len(mes) - com

    def caixa(icone, cor, n, rotulo):
        return ft.Container(
            ft.Column([ft.Icon(icone, color=cor, size=28),
                       ft.Text(str(n), size=24, weight=ft.FontWeight.BOLD),
                       ft.Text(rotulo, size=12, color=C.BLACK_54, text_align=ft.TextAlign.CENTER)],
                      spacing=2, horizontal_alignment=CENTRO),
            expand=True, padding=10, border=ft.Border.all(1, BORDA), border_radius=10)

    return ft.Column([
        ft.Text("Último mês (30 dias)", size=15),
        ft.Text(f"atividades registradas · {len(mes)} dia(s) com registro", size=12, color=C.BLACK_54),
        ft.Row([caixa(ft.Icons.CHECK_CIRCLE, C.GREEN_600, com, "dias com atividade"),
                caixa(ft.Icons.CANCEL, C.RED_600, sem, "dias sem atividade")], spacing=8),
    ], spacing=8)


def widget_ansiedade(page, rows, ant, datas, tres, hoje, aberto, sem, mes):
    mapa = {r["data"]: r["ansiedade"] for r in rows if r.get("ansiedade") is not None}
    m = an.media_campo(rows, "ansiedade")
    d = an.delta(rows, ant, "ansiedade")
    if m is None:
        sub = "sem registros no período"
    elif d is None:
        sub = "média do período"
    else:
        s = an.seta(d)
        sub = "estável vs período anterior" if s == "=" else f"{s} {an.fmt(abs(d))} vs período anterior"

    mais = ft.Icon(ft.Icons.EXPAND_MORE, visible=not aberto[0])
    menos = ft.Icon(ft.Icons.EXPAND_LESS, visible=aberto[0])

    # camada que abre ao clicar: ocorrências na semana, último mês e atividades relacionadas
    detalhe = ft.Column([
        ft.Divider(height=8),
        bloco_semana(sem, hoje),
        ft.Divider(height=8),
        bloco_mes(mes),
        ft.Divider(height=8),
        ft.Text("Atividades relacionadas", size=15),
        ft.Text("O que você fez ontem, hoje e amanhã, com a ansiedade de cada dia.", size=12, color=C.BLACK_54),
        trio_atividades(tres, hoje)], spacing=8, visible=aberto[0])

    def alternar(e):
        aberto[0] = not aberto[0]
        detalhe.visible = aberto[0]
        mais.visible = not aberto[0]
        menos.visible = aberto[0]
        page.update()

    topo = ft.Container(ft.Row([
        ft.Icon(gr.icone("ansiedade"), size=28),
        ft.Column([ft.Text(_med(m) + " de 5" if m is not None else "—", size=22),
                   ft.Text(sub, size=12, color=C.BLACK_54)], spacing=0, expand=True),
        mais, menos], spacing=10, vertical_alignment=CENTRO), on_click=alternar)

    return ft.Column([
        cabecalho(page, "Ansiedade", "toque no cartão para ver ocorrências e atividades",
                  "Como ler a ansiedade", [
            "O número é a média da ansiedade no período escolhido (1 a 5). As barras mostram cada dia; "
            "quanto mais alta e mais vermelha, mais ansiedade.",
            "Ao tocar no cartão, aparecem as ocorrências na semana (os últimos 7 dias, com a nota de "
            "cada dia em cima da barra), o último mês (em quantos dos últimos 30 dias você registrou "
            "alguma atividade, em verde, e em quantos não, em vermelho) e as atividades registradas "
            "ontem, hoje e amanhã.",
            "São pistas para conversar na consulta. Não indicam causa nem são diagnóstico."]),
        cartao(ft.Column([
            topo,
            barras_dia(datas, mapa, COR_ANSIEDADE, altura=60),
            detalhe], spacing=8, horizontal_alignment=STRETCH))], spacing=6)


# ------------------------------------------------------------------ widget: sequência (chama) e conquistas

MAX_GELOS = 2          # quantos gelos dá para guardar
DIAS_POR_GELO = 7      # a cada 7 dias seguidos você ganha 1 gelo
COR_CHAMA = "#FB8C00"

# (dias de uso com registro, nome, emoji) — 22 conquistas, na ordem em que desbloqueiam
CONQUISTAS = [
    (1, "Aprendiz", "🌱"), (3, "Primeiro voo", "🐣"), (7, "Botão de flor", "🌼"),
    (10, "Abelha operária", "🐝"), (14, "Pólen", "🌻"), (21, "Primeiro favo", "🍯"),
    (30, "Joaninha amiga", "🐞"), (45, "Borboleta", "🦋"), (60, "Jardineira", "🌷"),
    (75, "Trevo da sorte", "🍀"), (90, "Arco-íris", "🌈"), (120, "Lua serena", "🌙"),
    (150, "Sol da manhã", "☀️"), (180, "Estrela", "🌟"), (210, "Coruja sábia", "🦉"),
    (240, "Ursinho do mel", "🐻"), (270, "Lavanda", "🪻"), (300, "Colmeia cheia", "🏡"),
    (330, "Flor rara", "🌸"), (365, "Um ano juntos", "🎂"), (500, "Troféu", "🏆"),
    (730, "Rainha da colmeia", "👑"),
]


def calcular_sequencia(dias, hoje):
    """dias: set de date com registro. Percorre o histórico dia a dia.
    - dia com registro: sequência +1 (a cada 7 seguidos ganha 1 gelo, até MAX_GELOS)
    - dia sem registro: gasta 1 gelo (sequência mantida) ou, sem gelo, zera
    - hoje sem registro ainda não quebra nada (dá tempo de registrar)"""
    res = {"atual": 0, "recorde": 0, "gelos": 0, "congelados": set()}
    if not dias:
        return res
    atual = recorde = gelos = 0
    congelados = set()
    d = min(dias)
    while d <= hoje:
        if d in dias:
            atual += 1
            if atual % DIAS_POR_GELO == 0 and gelos < MAX_GELOS:
                gelos += 1
        elif d == hoje:
            pass
        elif gelos > 0:
            gelos -= 1
            congelados.add(d)
        else:
            atual = 0
        recorde = max(recorde, atual)
        d += timedelta(days=1)
    res.update(atual=atual, recorde=recorde, gelos=gelos, congelados=congelados)
    return res


def widget_sequencia(page, dias, hoje):
    s = calcular_sequencia(dias, hoje)
    atual, gelos = s["atual"], s["gelos"]
    ja_hoje = hoje in dias

    if atual == 0:
        msg = "Registre hoje para começar uma sequência"
    elif ja_hoje:
        msg = "Hoje já está registrado. Volte amanhã!"
    else:
        msg = "Registre hoje para continuar a sequência"

    if gelos >= MAX_GELOS:
        gelo_txt = "Você já guardou o máximo de gelos"
    else:
        falta = DIAS_POR_GELO - (atual % DIAS_POR_GELO)
        gelo_txt = f"Faltam {falta} dia(s) seguidos para ganhar um gelo"

    semana = []
    for i in range(6, -1, -1):
        d = hoje - timedelta(days=i)
        if d in dias:
            marca = ft.Text("🔥", size=24)
        elif d in s["congelados"]:
            marca = ft.Text("🧊", size=24)
        else:
            marca = ft.Container(width=22, height=22, border_radius=11,
                                 border=ft.Border.all(2, BORDA))
        semana.append(ft.Column([
            ft.Container(marca, height=30, alignment=ft.Alignment.CENTER),
            ft.Text(DIAS_SEMANA[d.weekday()], size=11, text_align=ft.TextAlign.CENTER,
                    color=C.BLACK if d == hoje else C.BLACK_54,
                    weight=ft.FontWeight.BOLD if d == hoje else ft.FontWeight.NORMAL)],
            expand=True, spacing=2, horizontal_alignment=CENTRO))

    topo = ft.Row([
        ft.Text("🔥", size=44),
        ft.Column([ft.Text(f"{atual} dia(s) seguidos", size=22, weight=ft.FontWeight.BOLD),
                   ft.Text(msg, size=12, color=C.BLACK_54)], spacing=0, expand=True),
        ft.Container(ft.Row([ft.Text("🧊", size=18), ft.Text(f"×{gelos}", size=14, weight=ft.FontWeight.BOLD)],
                             spacing=2),
                     padding=ft.Padding.symmetric(vertical=4, horizontal=10),
                     border=ft.Border.all(1, BORDA), border_radius=12,
                     tooltip="Gelos guardados")],
        spacing=10, vertical_alignment=CENTRO)

    return ft.Column([
        cabecalho(page, "Sequência", f"recorde: {s['recorde']} dia(s)", "Como funciona a sequência", [
            "Cada dia em que você preenche o questionário acende uma chama 🔥 e soma 1 na sequência.",
            "Se você deixar um dia passar sem registrar, a sequência reinicia do zero.",
            f"A cada {DIAS_POR_GELO} dias seguidos você ganha um gelo 🧊 (guarda até {MAX_GELOS}). "
            "Quando um dia fica em branco, o gelo é usado sozinho e protege a chama: a sequência "
            "não reinicia, mas aquele dia não soma.",
            "O dia de hoje só conta como perdido se passar da meia-noite sem registro."]),
        cartao(ft.Column([topo, ft.Row(semana, spacing=2),
                          ft.Text(gelo_txt, size=12, color=C.BLACK_54)],
                         spacing=10, horizontal_alignment=STRETCH))], spacing=6)


def widget_conquistas(page, total):
    """total = quantidade de dias com registro desde que começou a usar o app."""
    desbloq = sum(1 for lim, _, _ in CONQUISTAS if total >= lim)
    prox = next(((lim, nome) for lim, nome, _ in CONQUISTAS if total < lim), None)

    itens = []
    for lim, nome, emoji in CONQUISTAS:
        ok = total >= lim
        itens.append(ft.Container(
            ft.Column([
                ft.Container(ft.Text(emoji if ok else "🔒", size=30), width=56, height=56,
                             alignment=ft.Alignment.CENTER, border_radius=28,
                             bgcolor="#FFF3E0" if ok else TRILHA),
                ft.Text(nome, size=11, text_align=ft.TextAlign.CENTER, max_lines=2,
                        weight=ft.FontWeight.BOLD if ok else ft.FontWeight.NORMAL),
                ft.Text(f"{lim} dia(s)", size=10, color=C.BLACK_54, text_align=ft.TextAlign.CENTER)],
                spacing=2, horizontal_alignment=CENTRO),
            width=84, opacity=1 if ok else 0.55,
            tooltip=f"{nome}: " + ("desbloqueada!" if ok else f"desbloqueia com {lim} dia(s) de uso")))

    if prox:
        lim, nome = prox
        progresso = ft.Column([
            ft.Text(f"Próxima: {nome} · {total} de {lim} dias", size=12, color=C.BLACK_54),
            barra(total / lim, COR_CHAMA)], spacing=4)
    else:
        progresso = ft.Text("Você desbloqueou todas as conquistas! 👑", size=12, color=C.BLACK_54)

    return ft.Column([
        cabecalho(page, "Conquistas", f"{desbloq} de {len(CONQUISTAS)} desbloqueadas · {total} dia(s) de uso",
                  "Como ganhar conquistas", [
            "As conquistas vêm com o tempo de uso: cada uma desbloqueia quando você soma um certo "
            "número de dias com registro no app (não precisam ser seguidos).",
            "As coloridas já são suas; as com cadeado ainda estão por vir. Toque (ou passe o mouse) "
            "para ver quantos dias faltam."]),
        cartao(ft.Column([
            progresso,
            ft.Row(itens, wrap=True, spacing=6, run_spacing=10, alignment=ft.MainAxisAlignment.CENTER)],
            spacing=12, horizontal_alignment=STRETCH))], spacing=6)


# ------------------------------------------------------------------ tela

def build(page):
    hoje = date.today()
    janela = ["30"]
    aberto = [False]
    corpo = ft.Column(spacing=16)

    base = sorted(db.registros_entre((hoje - timedelta(days=30)).isoformat(), hoje.isoformat()),
                  key=lambda x: x["data"])
    r = base[-1] if base else None
    if r is None:
        rotulo = "Sem registros ainda"
    elif r["data"] == hoje.isoformat():
        rotulo = "Hoje"
    else:
        rotulo = "Último registro: " + date.fromisoformat(r["data"]).strftime("%d/%m")

    # histórico completo, para sequência e conquistas
    historico = db.registros_entre("2000-01-01", hoje.isoformat())
    dias_com_registro = {date.fromisoformat(x["data"]) for x in historico}

    def montar():
        n = int(janela[0])
        ini = hoje - timedelta(days=n - 1)
        rows = db.registros_entre(ini.isoformat(), hoje.isoformat())
        ant = db.registros_entre((ini - timedelta(days=n)).isoformat(), (ini - timedelta(days=1)).isoformat())
        datas = [ini + timedelta(days=i) for i in range(n)]
        tres = db.registros_entre((hoje - timedelta(days=1)).isoformat(), (hoje + timedelta(days=1)).isoformat())
        sem = db.registros_entre((hoje - timedelta(days=6)).isoformat(), hoje.isoformat())
        mes = db.registros_entre((hoje - timedelta(days=29)).isoformat(), hoje.isoformat())
        corpo.controls = [
            widget_atividades(page, rows, n),
            widget_humor(page, rows, ant, datas),
            widget_ansiedade(page, rows, ant, datas, tres, hoje, aberto, sem, mes),
        ]

    def mudou():
        montar()
        page.update()

    montar()
    return ft.Column([
        titulo("Padrões"),
        widget_sequencia(page, dias_com_registro, hoje),
        widget_conquistas(page, len(dias_com_registro)),
        widget_sentimento(page, r, rotulo),
        widget_sono(page, r, rotulo),
        seletor([("7", "Semana"), ("30", "Mês"), ("90", "90 dias")], janela, mudou),
        corpo,
        ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True, spacing=16)
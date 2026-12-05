"""Componentes visuais compartilhados por Padrões e Resumo: arco de meia-lua, widget por indicador
e painel de detalhe com mini textos."""
import math
import flet as ft
import flet.canvas as cv
from src.services import analise as an
from src.ui import barra, chip, br

C = ft.Colors
TRILHA = "#E3E3E3"
VAZIO = "#F2F2F2"


def icone(k):
    return getattr(ft.Icons, an.META[k]["icone"], ft.Icons.CIRCLE)

def valor_txt(k, m):
    if m is None:
        return "—"
    return f"{an.fmt(m)} h" if k == "sono_horas" else an.fmt(m)

def fracao(k, m):
    """Quanto do arco é preenchido: 0 a 1 (sono usa 10 h como topo; escalas usam 5)."""
    if m is None:
        return 0
    return min(m / 10, 1) if k == "sono_horas" else min(m / 5, 1)

def lim_seta(k):
    return 0.5 if k == "sono_horas" else 0.3


# ------------------------------------------------------------------ arco

def arco(frac, largura=120, espessura=11, centro=None):
    """Meia-lua: trilha cinza + arco preto que cresce/diminui conforme `frac` (0 a 1)."""
    frac = max(0.0, min(1.0, frac or 0))
    e = espessura
    lado = largura - e
    estilo = dict(stroke_width=e, style=ft.PaintingStyle.STROKE, stroke_cap=ft.StrokeCap.ROUND)
    formas = [cv.Arc(x=e / 2, y=e / 2, width=lado, height=lado, start_angle=math.pi, sweep_angle=math.pi,
                     use_center=False, paint=ft.Paint(color=TRILHA, **estilo))]
    if frac > 0:
        formas.append(cv.Arc(x=e / 2, y=e / 2, width=lado, height=lado, start_angle=math.pi,
                             sweep_angle=math.pi * frac, use_center=False, paint=ft.Paint(color=C.BLACK, **estilo)))
    altura = largura / 2 + e / 2
    return ft.Stack([
        cv.Canvas(formas, width=largura, height=altura),
        ft.Container(content=centro, width=largura, height=altura, alignment=ft.Alignment(0, 1)),
    ], width=largura, height=altura)


# ------------------------------------------------------------------ widget

def indicador(k, media, delta, ao_clicar):
    meta = an.META[k]
    sono = k == "sono_horas"
    dica = "meta de 7 a 9 h" if sono else ("mais alto = mais intenso" if meta["ruim_alto"] else "mais alto = melhor")
    cab = ft.Row([
        ft.Icon(icone(k), size=20),
        ft.Text(an.CURTO[k], size=15, expand=True, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
        ft.Text(an.seta(delta, lim_seta(k)), size=14, color=C.BLACK_54),
    ], spacing=6)
    centro = ft.Text(valor_txt(k, media), size=26, weight=ft.FontWeight.BOLD)
    return ft.Container(
        content=ft.Column([
            cab,
            ft.Row([arco(fracao(k, media), 120, 11, centro)], alignment=ft.MainAxisAlignment.CENTER),
            ft.Text(dica, size=11, color=C.BLACK_54, text_align=ft.TextAlign.CENTER),
        ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        padding=12, border=ft.Border.all(2, C.BLACK), border_radius=14, expand=True,
        on_click=ao_clicar, ink=True)

def grade(itens, por_linha=2):
    linhas = []
    for i in range(0, len(itens), por_linha):
        par = list(itens[i:i + por_linha])
        par += [ft.Container(expand=True) for _ in range(por_linha - len(par))]
        linhas.append(ft.Row(par, spacing=10))
    return ft.Column(linhas, spacing=10)

def secoes_indicadores(page, rows, ant, dias):
    """Widgets agrupados por categoria. `ant` = registros do período anterior (para a seta),
    `dias` = lista de date do período."""
    out = []
    for nome, ks in an.GRUPOS:
        cards = [indicador(k, an.media_campo(rows, k), an.delta(rows, ant, k),
                           lambda e, k=k: abrir_detalhe(page, k, rows, ant, dias)) for k in ks]
        out += [ft.Text(nome, size=20), grade(cards)]
    return out


# ------------------------------------------------------------------ detalhe

def _t(texto):
    return ft.Text(texto, size=16, weight=ft.FontWeight.BOLD)

def _nota(texto):
    return ft.Text(texto, size=12, color=C.BLACK_54)

def _info(icon, texto):
    return ft.Row([ft.Icon(icon, size=16), ft.Text(texto, size=13, expand=True)],
                  vertical_alignment=ft.CrossAxisAlignment.START, spacing=8)

def barras_dia(serie, maximo, sono, altura=64):
    """Uma barra por dia. Cinza claro = sem registro."""
    cel = []
    for data, v in serie:
        if v is None:
            cel.append(ft.Container(expand=True, height=4, bgcolor=TRILHA, border_radius=2,
                                    tooltip=f"{br(data)}: sem registro"))
        else:
            rot = f"{v:g} h" if sono else f"{v:g}"
            cel.append(ft.Container(expand=True, height=max(4, altura * min(v / maximo, 1)), bgcolor=C.BLACK,
                                    border_radius=2, tooltip=f"{br(data)}: {rot}"))
    return ft.Row(cel, spacing=1, vertical_alignment=ft.CrossAxisAlignment.END, height=altura)

def distribuicao(dist):
    """Quantos dias em cada valor de 1 a 5."""
    topo = max(dist) or 1
    cols = [ft.Column([ft.Text(str(c), size=12),
                       ft.Container(width=26, height=max(3, 48 * c / topo), border_radius=4,
                                    bgcolor=C.BLACK if c else TRILHA),
                       ft.Text(str(i), size=13, weight=ft.FontWeight.BOLD)],
                      spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)
            for i, c in enumerate(dist, 1)]
    return ft.Row(cols, vertical_alignment=ft.CrossAxisAlignment.END)

def faixa(rotulo, n, total):
    return ft.Row([ft.Text(rotulo, size=13, width=92), barra(n / total if total else 0, 8),
                   ft.Text(str(n), size=13, width=26, text_align=ft.TextAlign.RIGHT)])

def corpo_detalhe(d):
    k = d["k"]
    meta = an.META[k]
    sono = k == "sono_horas"
    corpo = [
        ft.Text(meta["pergunta"], size=14, color=C.BLACK_54),
        ft.Row([arco(fracao(k, d["media"]), 220, 16,
                     ft.Text(valor_txt(k, d["media"]), size=34, weight=ft.FontWeight.BOLD))],
               alignment=ft.MainAxisAlignment.CENTER),
    ]
    if d["media"] is None:
        return corpo + [ft.Text("Sem registros neste período.", color=C.BLACK_54)]
    corpo.append(ft.Text(d["leitura"], size=14))

    # comparação com o período anterior
    if d["delta"] is None:
        corpo.append(_nota("Sem período anterior para comparar."))
    else:
        corpo.append(_info(ft.Icons.COMPARE_ARROWS,
                           f"Período anterior {an.fmt(d['anterior'])} → agora {an.fmt(d['media'])} "
                           f"{an.seta(d['delta'], lim_seta(k))}  (▲ subiu · ▼ caiu · = estável)"))

    # dia a dia
    corpo += [_t("Dia a dia"), barras_dia(d["serie"], 10 if sono else 5, sono),
              _nota("Cada barra é um dia. Cinza claro = sem registro. Passe o dedo para ver o valor.")]

    # distribuição (escalas) ou faixas (sono)
    if sono:
        f, tot = d["faixas"], d["n"]
        corpo += [_t("Como foram suas noites"),
                  faixa("5 h ou menos", f["curto"], tot), faixa("7 a 9 h", f["ideal"], tot),
                  faixa("mais de 9 h", f["longo"], tot)]
    else:
        e1, e2 = an.extremos(k)
        mais = max(range(5), key=lambda i: d["dist"][i]) + 1
        corpo += [_t("Quantos dias em cada valor"), distribuicao(d["dist"]),
                  _nota(f"1 = {e1} · 5 = {e2}"),
                  ft.Text(f"O valor mais comum foi {mais} ({d['dist'][mais - 1]} dia(s)).", size=13)]

    # o que pesou na média
    maior, menor = d["maior"], d["menor"]
    un = " h" if sono else ""
    corpo.append(_t("O que pesou na média"))
    corpo.append(_info(ft.Icons.ARROW_UPWARD, f"Valor mais alto: {maior[1]:g}{un} em {br(maior[0])}"))
    corpo.append(_info(ft.Icons.ARROW_DOWNWARD, f"Valor mais baixo: {menor[1]:g}{un} em {br(menor[0])}"))
    if d["dias_criticos"]:
        extra = f" · maior sequência {d['maior_seq']} dia(s)" if d["maior_seq"] > 1 else ""
        extra += f" · voltou {d['episodios']} vezes" if d["episodios"] > 1 else ""
        corpo.append(_info(ft.Icons.EVENT_REPEAT, f"{d['dias_criticos']} {an.rotulo_critico(k)}{extra}"))
    else:
        corpo.append(_info(ft.Icons.CHECK_CIRCLE_OUTLINE, f"Nenhum dos {d['n']} dias ficou em {an.rotulo_critico(k)}."))

    if d["associacoes"]:
        corpo.append(_t("Possíveis associações · não indicam causa"))
        corpo.append(ft.Column([chip(a) for a in d["associacoes"]], spacing=6))
    corpo.append(_nota("Autorrelato, não é diagnóstico. Leve para a consulta."))
    return corpo

def abrir_detalhe(page, k, rows, ant, dias):
    d = an.detalhe(rows, ant, k, dias)
    larg = min((page.width or 360) - 80, 420)
    alt = min((page.height or 720) - 220, 560)
    dlg = ft.AlertDialog(
        title=ft.Row([ft.Icon(icone(k), size=26), ft.Text(an.CURTO[k], size=22)], spacing=10),
        content=ft.Column(corpo_detalhe(d), scroll=ft.ScrollMode.AUTO, spacing=14, width=larg, height=alt),
        actions=[ft.TextButton("Fechar", on_click=lambda e: page.close(dlg))])
    page.open(dlg)
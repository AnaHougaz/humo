from datetime import date
from pathlib import Path
import flet as ft

PRETO, BRANCO = "#000000", "#FFFFFF"
PALETA = ["#EDEDED", "#BDBDBD", "#8A8A8A", "#4D4D4D", "#000000"]  # claro = melhor → preto = pior
FACES = ["SENTIMENT_VERY_DISSATISFIED", "SENTIMENT_DISSATISFIED", "SENTIMENT_NEUTRAL",
         "SENTIMENT_SATISFIED", "SENTIMENT_VERY_SATISFIED"]
PASTA_ICONES = Path(__file__).resolve().parent.parent / "assets" / "icons"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]

def br(iso):
    """2026-12-04 -> 04/12/2026"""
    try:
        return date.fromisoformat(str(iso)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return str(iso)

def br_curto(iso):
    return br(iso)[:5]

def pontos(v):
    if v is None:
        return "—"
    n = max(0, min(5, round(v)))
    return "●" * n + "○" * (5 - n)

def cor(v, ruim_alto=False):
    if v is None:
        return ft.Colors.GREY_200
    i = max(0, min(4, round(v) - 1))
    return PALETA[i] if ruim_alto else PALETA[::-1][i]

def icone(chave, provisorio, tam=72):
    """Usa assets/icons/<chave>.png|svg|webp se existir; senão um ícone provisório."""
    for ext in ("png", "svg", "webp"):
        if (PASTA_ICONES / f"{chave}.{ext}").exists():
            return ft.Image(src=f"icons/{chave}.{ext}", width=tam, height=tam, fit=ft.BoxFit.CONTAIN)
    return ft.Icon(getattr(ft.Icons, provisorio, ft.Icons.SPA), size=tam * 0.7, color=ft.Colors.BLACK_54)

def titulo(t, negrito=False):
    return ft.Text(t, size=30, weight=ft.FontWeight.W_700 if negrito else ft.FontWeight.W_400)

def cartao(*ctrls):
    return ft.Container(ft.Column(list(ctrls), spacing=4), padding=14,
                        border=ft.Border.all(1, ft.Colors.BLACK_12), border_radius=12)

def seletor(opcoes, atual, ao_mudar, tam=16):
    """Botões minimalistas. opcoes=[(valor, rótulo)]; atual=[valor] (lista, para ser alterada)."""
    row = ft.Row(spacing=8, wrap=True)

    def desenhar():
        row.controls = []
        for v, rot in opcoes:
            on = v == atual[0]

            def clique(e, v=v):
                atual[0] = v
                desenhar()
                ao_mudar()

            row.controls.append(ft.Container(
                ft.Text(rot, size=tam, color=BRANCO if on else PRETO),
                padding=ft.Padding.symmetric(vertical=10, horizontal=18), border_radius=20,
                bgcolor=PRETO if on else None, border=ft.Border.all(1, PRETO), on_click=clique))

    desenhar()
    return row

    def desenhar():
        row.controls = []
        for v, rot in opcoes:
            on = v == atual[0]

            def clique(e, v=v):
                atual[0] = v
                desenhar()
                ao_mudar()

            row.controls.append(ft.Container(
                ft.Text(rot, size=16, color=BRANCO if on else PRETO),
                padding=ft.Padding.symmetric(vertical=8, horizontal=18), border_radius=20,
                bgcolor=PRETO if on else None, border=ft.Border.all(1, PRETO), on_click=clique))

    desenhar()
    return row

from src.config import CAMPOS
from src.services.analise import CURTO

def numero(valor, rotulo):
    return ft.Column([ft.Text(str(valor), size=34),
                      ft.Text(rotulo, size=12, color=ft.Colors.BLACK_54, text_align=ft.TextAlign.CENTER)],
                     horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0, expand=True)

def barra(frac, altura=6):
    return ft.ProgressBar(value=max(0, min(1, frac)), color=PRETO, bgcolor=ft.Colors.BLACK_12,
                          height=altura, expand=True)

def chip(texto):
    return ft.Container(ft.Text(texto, size=13), padding=ft.Padding.symmetric(vertical=4, horizontal=10),
                        border=ft.Border.all(1, ft.Colors.BLACK_26), border_radius=14)

def mapa_calor(dias):
    """Uma linha por indicador, uma coluna por dia. Retorna lista de controles."""
    linhas = []
    for c in CAMPOS:
        cel = [ft.Container(expand=True, height=18, border_radius=3, bgcolor=cor(r.get(c[0]), c[3]),
                            tooltip=f"{br(r['data'])}: {r.get(c[0], '—')}") for r in dias]
        linhas.append(ft.Row([ft.Text(CURTO[c[0]], size=12, width=110, no_wrap=True,
                                      overflow=ft.TextOverflow.ELLIPSIS),
                              ft.Row(cel, spacing=2, expand=True)], spacing=0))
    return [ft.Column(linhas, spacing=3),
            ft.Text("Claro = melhor · escuro = pior · cinza = sem registro", size=12, color=ft.Colors.BLACK_54)]


PASTA_ELEMENTOS = Path(__file__).resolve().parent.parent / "assets" / "elementos"
QTD_ELEMENTOS = 10
MOSTRAR_GUIA = True  # True: mostra o nome do arquivo no espaço vazio. Mude para False quando terminar.

def elemento(indice, altura=170):
    """Espaço reservado para o desenho. Usa assets/elementos/elemento_NN.png|webp|svg."""
    nome = f"elemento_{indice % QTD_ELEMENTOS + 1:02d}"
    for ext in ("png", "webp", "svg"):
        if (PASTA_ELEMENTOS / f"{nome}.{ext}").exists():
            return ft.Container(
                ft.Image(src=f"elementos/{nome}.{ext}", height=altura, fit=ft.BoxFit.CONTAIN),
                height=altura, alignment=ft.Alignment.CENTER)
    guia = ft.Text(f"{nome}.png", size=12, color=ft.Colors.BLACK_26) if MOSTRAR_GUIA else None
    return ft.Container(guia, height=altura, alignment=ft.Alignment.CENTER,
                        border=ft.Border.all(1, ft.Colors.BLACK_12) if MOSTRAR_GUIA else None,
                        border_radius=12)
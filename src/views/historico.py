import calendar
from datetime import date, timedelta
import flet as ft
from src import database as db
from src.config import CAMPOS
from src.services import analise as an
from src.ui import titulo, cor, seletor, br, br_curto, MESES, numero, barra, chip, mapa_calor
from src.views import linha_tempo as lt

C = ft.Colors
SEM = ["D", "S", "T", "Q", "Q", "S", "S"]

def vista_dia(d):
    r = db.registro_do_dia(d.isoformat())
    cab = ft.Text(br(d.isoformat()), size=20)
    if not r:
        return [cab, ft.Text("Sem registro neste dia.", color=C.BLACK_54)]
    sono = r.get("sono_horas")
    ativ = [a for a in (r.get("atividades") or "").split(",") if a]
    itens = [cab, ft.Row([numero("—" if sono is None else f"{sono:g}".replace(".", ",") + "h", "sono"),
                          numero(len(ativ), "atividades")])]
    for c in CAMPOS:
        v = r.get(c[0])
        itens.append(ft.Row([ft.Text(an.CURTO[c[0]], size=14, width=150, no_wrap=True,
                                     overflow=ft.TextOverflow.ELLIPSIS),
                             barra((v or 0) / 5), ft.Text("—" if v is None else str(v), width=20)]))
    if ativ:
        itens.append(ft.Row([chip(a) for a in ativ], wrap=True))
    if r.get("observacao"):
        itens.append(ft.Text(r["observacao"], italic=True))
    if (r.get("seguranca") or 0) > 0:
        itens.append(ft.Row([ft.Icon(ft.Icons.FAVORITE_BORDER, size=18),
                             ft.Text("Pensamentos de risco neste dia. CVV 188 · SAMU 192.", expand=True)]))
    return itens

def vista_semana(d):
    ini = d - timedelta(days=(d.weekday() + 1) % 7)  # domingo
    dias = lt.preencher_dias(ini, ini + timedelta(days=6))
    cab = ft.Row([ft.Container(width=110), ft.Row([
        ft.Column([ft.Text(s, size=13, color=C.BLACK_54), ft.Text(br_curto(r["data"]), size=10)],
                  horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0, expand=True)
        for r, s in zip(dias, SEM)], spacing=2, expand=True)], spacing=0)
    return [ft.Text(f"Semana de {br(dias[0]['data'])} a {br(dias[-1]['data'])}", size=20),
            cab, *mapa_calor(dias), lt.barras_sono(dias)]

def vista_mes(d):
    ini = d.replace(day=1)
    dias = lt.preencher_dias(ini, d.replace(day=calendar.monthrange(d.year, d.month)[1]))
    return [ft.Text(f"{MESES[d.month - 1].capitalize()} de {d.year}", size=20), lt.widget_sequencias(),
            *mapa_calor(dias), lt.barras_sono(dias)]

def build(page):
    sel, modo = [date.today()], ["dia"]
    cabeca = ft.Text("", size=22, expand=True, text_align=ft.TextAlign.CENTER)
    cal, detalhe = ft.Column(spacing=4), ft.Column(spacing=12)

    def desenhar():
        y, m = sel[0].year, sel[0].month
        mapa = {r["data"]: r for r in db.registros_entre(date(y, m, 1).isoformat(),
                                                         date(y, m, calendar.monthrange(y, m)[1]).isoformat())}
        cabeca.value = f"{MESES[m - 1].capitalize()} de {y}"
        linhas = [ft.Row([ft.Text(s, expand=True, text_align=ft.TextAlign.CENTER, size=13, color=C.BLACK_54)
                          for s in SEM])]
        for semana in calendar.Calendar(firstweekday=6).monthdatescalendar(y, m):
            cels = []
            for dia in semana:
                if dia.month != m:
                    cels.append(ft.Container(expand=True, height=44))
                    continue
                r = mapa.get(dia.isoformat())
                h = r.get("humor") if r else None
                marcado = dia == sel[0]
                cels.append(ft.Container(
                    ft.Text(str(dia.day), size=15, color=C.WHITE if (h is not None and h <= 2) else C.BLACK),
                    expand=True, height=44, alignment=ft.Alignment.CENTER, border_radius=22,
                    bgcolor=cor(h) if r else None,
                    border=ft.Border.all(2 if marcado else 1, C.BLACK if marcado else C.BLACK_12),
                    on_click=lambda e, dia=dia: escolher(dia)))
            linhas.append(ft.Row(cels, spacing=4))
        cal.controls = linhas
        detalhe.controls = {"dia": vista_dia, "semana": vista_semana, "mes": vista_mes}[modo[0]](sel[0])

    def atualizar():
        desenhar()
        page.update()

    def escolher(d):
        sel[0] = d
        atualizar()

    def mes(delta):
        p = sel[0].replace(day=1)
        sel[0] = (p - timedelta(days=1)).replace(day=1) if delta < 0 else (p + timedelta(days=32)).replace(day=1)
        atualizar()

    seg = seletor([("dia", "Dia"), ("semana", "Semana"), ("mes", "Mês")], modo, atualizar)
    desenhar()
    return ft.Column([
        titulo("Diário"), seg,
        ft.Row([ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=lambda e: mes(-1)), cabeca,
                ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=lambda e: mes(1))]),
        cal, ft.Divider(), detalhe, ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True)
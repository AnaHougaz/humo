from datetime import date, timedelta
import flet as ft
from src import database as db
from src.services import analise as an
from src.ui import titulo, cartao, seletor, numero, barra, chip
from src.views import linha_tempo as lt

C = ft.Colors
PREDS = {n: pr for n, _, pr in an.MONITORADOS}

def faixa_dias(dias, pred):
    """Preto = dia com o padrão · cinza médio = sem o padrão · cinza claro = sem registro."""
    cel = []
    for r in dias:
        bg = "#F2F2F2" if "seguranca" not in r else (C.BLACK if pred(r) else "#CFCFCF")
        cel.append(ft.Container(expand=True, height=14, border_radius=2, bgcolor=bg, tooltip=lt.br(r["data"])))
    return ft.Row(cel, spacing=1)

def cartao_padrao(p, dias):
    return cartao(
        ft.Row([ft.Text(p["nome"], size=18, expand=True),
                ft.Text(("↻ " if p["recorrente"] else "") + p["freq"], size=13, color=C.BLACK54)]),
        ft.Row([barra(p["pct"] / 100, 8), ft.Text(f"{p['pct']}%", width=44, text_align=ft.TextAlign.RIGHT)]),
        faixa_dias(dias, PREDS[p["nome"]]),
        ft.Row([numero(p["dias"], "dias"), numero(p["maior"], "maior sequência"),
                numero(p["episodios"], "episódios"), numero(p["media"], "intensidade média")]))

def build(page):
    janela, lista = ["30"], ft.Column(spacing=12)

    def info(e):
        dlg = ft.AlertDialog(
            title=ft.Text("O que são padrões?"),
            content=ft.Column([
                ft.Text("Algo que se repete ou dura no tempo: em quantos dias aparece (frequência), por quantos "
                        "dias seguidos (duração), se volta depois de passar (recorrência ↻) e quão forte é "
                        "(intensidade). São observações para levar à consulta, não diagnóstico."),
                ft.Text("Barra = % dos dias. Faixa: preto = dia com o padrão, cinza = dia sem, cinza claro = sem registro.",
                        color=C.BLACK54),
                *[ft.Text(f"• {n}: {t}") for n, t in an.DESCR.items()]], scroll=ft.ScrollMode.AUTO, height=360),
            actions=[ft.TextButton("Fechar", on_click=lambda e: page.close(dlg))])
        page.open(dlg)

    def preencher():
        n = int(janela[0])
        fim = date.today()
        ini = fim - timedelta(days=n - 1)
        rows = db.registros_entre(ini.isoformat(), fim.isoformat())
        dias = lt.preencher_dias(ini, fim)
        itens = [ft.Text(f"{len(rows)} de {n} dias registrados", color=C.BLACK54, size=14)]
        if len(rows) < 7:
            itens.append(ft.Text("Poucos registros: leia com cautela.", size=13, color=C.BLACK54))
        pad = sorted([p for p in an.padroes(rows) if p["dias"]], key=lambda p: -p["pct"])
        itens += [cartao_padrao(p, dias) for p in pad] or [ft.Text("Nada marcante no período 🙂", color=C.BLACK54)]

        mud = an.mudancas(rows)
        itens.append(ft.Text("O que mudou · 7 dias vs 7 anteriores", size=20))
        itens.append(cartao(*[ft.Row([ft.Icon(ft.Icons.COMPARE_ARROWS, size=18), ft.Text(m, expand=True)])
                              for m in mud]) if mud else ft.Text("Sem mudanças relevantes.", color=C.BLACK54))
        ass = an.associacoes(rows)
        itens.append(ft.Text("Possíveis associações · não indicam causa", size=20))
        itens.append(ft.Column([chip(a) for a in ass], spacing=6) if ass
                     else ft.Text("Precisa de cerca de 10 dias de registro.", color=C.BLACK54))
        lista.controls = itens

    def mudou():
        preencher()
        page.update()

    preencher()
    return ft.Column([
        ft.Row([titulo("Padrões"), ft.IconButton(ft.Icons.INFO_OUTLINE, on_click=info)],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        seletor([("30", "30 dias"), ("90", "90 dias")], janela, mudou), lista, ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True)
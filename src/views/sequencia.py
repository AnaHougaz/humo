"""Bloco de motivação da aba Padrões: dias seguidos, semana, conquistas e próxima meta."""
from datetime import date
import flet as ft
from src import database as db
from src.services import gamificacao as gm
from src.ui import cartao, numero, barra

C = ft.Colors
CINZA = "#CFCFCF"
CLARO = "#F2F2F2"


def _icone(nome):
    return getattr(ft.Icons, nome, ft.Icons.STAR)

def datas_registradas():
    return [r["data"] for r in db.registros_entre("2000-01-01", date.today().isoformat())]

def bolinha(d, feito, hoje):
    return ft.Column([
        ft.Text(gm.LETRAS[d.weekday()], size=12, color=C.BLACK_54, weight=ft.FontWeight.BOLD if d == hoje else None),
        ft.Container(
            width=34, height=34, border_radius=17, alignment=ft.Alignment(0, 0),
            bgcolor=C.BLACK if feito else C.WHITE,
            border=ft.Border.all(3 if d == hoje else 2, C.BLACK if (feito or d == hoje) else CINZA),
            content=ft.Icon(ft.Icons.CHECK, size=18, color=C.WHITE) if feito else None),
    ], spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)

def texto_falta(c):
    if c["tipo"] == "seq":
        return f"Faltam {c['falta']} dia(s) seguidos."
    return f"Faltam {c['falta']} dia(s) de registro."

def abrir_conquista(page, c):
    corpo = [ft.Text(c["descr"], size=14)]
    if c["ok"]:
        corpo.append(ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=18), ft.Text("Conquista desbloqueada!", size=14)], spacing=8))
    else:
        corpo += [barra(c["prog"], 10), ft.Text(texto_falta(c), size=13, color=C.BLACK_54)]
    dlg = ft.AlertDialog(
        title=ft.Row([ft.Icon(_icone(c["icone"]) if c["ok"] else ft.Icons.LOCK_OUTLINE, size=26),
                      ft.Text(c["nome"], size=20, expand=True)], spacing=10),
        content=ft.Column(corpo, tight=True, spacing=12),
        actions=[ft.TextButton("Fechar", on_click=lambda e: page.close(dlg))])
    page.open(dlg)

def medalha(page, c):
    ok = c["ok"]
    return ft.Container(
        content=ft.Column([
            ft.Container(width=64, height=64, border_radius=32, alignment=ft.Alignment(0, 0),
                         bgcolor=C.BLACK if ok else CLARO, border=ft.Border.all(2, C.BLACK if ok else CINZA),
                         content=ft.Icon(_icone(c["icone"]) if ok else ft.Icons.LOCK_OUTLINE, size=30,
                                         color=C.WHITE if ok else CINZA)),
            ft.Text(c["nome"], size=12, text_align=ft.TextAlign.CENTER, max_lines=2,
                    color=C.BLACK if ok else C.BLACK_54),
        ], spacing=6, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        width=84, on_click=lambda e: abrir_conquista(page, c))

def build(page):
    datas = datas_registradas()
    hoje = date.today()
    atual, melhor, hoje_ok = gm.sequencias(datas)
    cs = gm.conquistas(datas)
    desbloqueadas = sum(1 for c in cs if c["ok"])
    prox = next((c for c in cs if not c["ok"]), None)

    topo = ft.Row([
        ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, size=64, color=C.BLACK if (atual and hoje_ok) else C.BLACK_38),
        ft.Column([ft.Text(str(atual), size=52, weight=ft.FontWeight.BOLD),
                   ft.Text("dia seguido" if atual == 1 else "dias seguidos", size=16)], spacing=0),
    ], spacing=14, alignment=ft.MainAxisAlignment.CENTER)

    itens = [topo,
             ft.Row([bolinha(d, feito, hoje) for d, feito in gm.semana(datas)], spacing=2),
             ft.Text(gm.mensagem(atual, melhor, hoje_ok), size=14, text_align=ft.TextAlign.CENTER),
             ft.Row([numero(melhor, "melhor sequência"), numero(len(set(datas)), "dias registrados")],
                    alignment=ft.MainAxisAlignment.SPACE_AROUND)]
    if prox:
        itens += [ft.Text(f"Próxima conquista: {prox['nome']}", size=15, weight=ft.FontWeight.BOLD),
                  barra(prox["prog"], 10), ft.Text(texto_falta(prox), size=13, color=C.BLACK_54)]
    else:
        itens.append(ft.Text("Você desbloqueou todas as conquistas!", size=15, weight=ft.FontWeight.BOLD))

    return ft.Column([
        cartao(*itens),
        ft.Row([ft.Text("Conquistas", size=20, expand=True),
                ft.Text(f"{desbloqueadas} de {len(cs)}", size=14, color=C.BLACK_54)]),
        ft.Row([medalha(page, c) for c in cs], scroll=ft.ScrollMode.AUTO, spacing=6),
    ], spacing=12)
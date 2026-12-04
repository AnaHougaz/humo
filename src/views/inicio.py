import flet as ft
from src import database as db
from src.ui import icone

C = ft.Colors

def build(page, entrar):
    nome = ft.TextField(value=db.get_nome(), hint_text="Qual seu nome?",
                        text_align=ft.TextAlign.CENTER, width=340, text_size=20,
                        border=ft.InputBorder.UNDERLINE, border_color=C.BLACK,
                        cursor_color=C.BLACK, autofocus=True)

    def ok(e):
        if not nome.value.strip():
            nome.error_text = "Escreva seu nome para continuar"
            page.update()
            return
        db.set_nome(nome.value.strip())
        entrar()

    nome.on_submit = ok
    return ft.Container(expand=True, alignment=ft.alignment.center, content=ft.Column(
        [icone("inicio", "SPA", 120),
         ft.Text("Humô", size=60, weight=ft.FontWeight.W_400),
         ft.Text("Respire fundo. Este espaço é seu.", size=20, italic=True, color=C.BLACK54),
         ft.Container(height=28), nome, ft.Container(height=12),
         ft.ElevatedButton("Entrar", on_click=ok, bgcolor=C.BLACK, color=C.WHITE, width=160, height=46)],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, spacing=6))
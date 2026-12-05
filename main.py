import flet as ft
from src import database as db
from src.services.lembrete import iniciar
from src.views import inicio, registro, historico, padroes, resumo, consultas

C = ft.Colors
VIEWS = [registro.build, historico.build, padroes.build, resumo.build, consultas.build]

def main(page: ft.Page):
    page.title = "icon.png"
    page.fonts = {"Garamond": "fonts/EBGaramond.ttf"}
    page.theme = ft.Theme(font_family="Garamond", color_scheme=ft.ColorScheme(
        primary=C.BLACK, on_primary=C.WHITE, secondary=C.BLACK, surface=C.WHITE, on_surface=C.BLACK))
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = C.WHITE
    page.padding = 0
    db.init()

    body = ft.Container(expand=True, padding=20)
    nav = ft.NavigationBar(
        bgcolor=C.WHITE, indicator_color=C.BLACK_12, on_change=lambda e: ir(),
        label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EDIT_NOTE, label="Hoje"),
            ft.NavigationBarDestination(icon=ft.Icons.CALENDAR_MONTH, label="Diário"),
            ft.NavigationBarDestination(icon=ft.Icons.INSIGHTS, label="Padrões"),
            ft.NavigationBarDestination(icon=ft.Icons.DESCRIPTION_OUTLINED, label="Resumo"),
            ft.NavigationBarDestination(icon=ft.Icons.MEDICAL_SERVICES_OUTLINED, label="Notas"),
        ])

    def ir():
        body.content = VIEWS[nav.selected_index](page)  # reconstrói com dados atualizados
        page.update()

    def entrar():
        page.clean()
        page.navigation_bar = nav
        page.add(ft.SafeArea(content=body, expand=True))
        iniciar(page)
        ir()

    if db.get_nome():
        entrar()    # já tem nome salvo: vai direto para o app
    else:
        page.add(ft.SafeArea(content=inicio.build(page, entrar), expand=True))
ft.run(main, assets_dir="assets")
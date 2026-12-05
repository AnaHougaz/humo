from datetime import date, datetime
import flet as ft
from src import database as db
from src.ui import titulo, cartao, br

C = ft.Colors

def build(page):
    hoje = lambda: br(date.today().isoformat())
    editando = [None]
    data = ft.TextField(label="Data (DD/MM/AAAA)", value=hoje(), width=200)
    tipo = ft.Dropdown(label="Profissional", value="Psiquiatra", width=190,
                       options=[ft.dropdown.Option("Psiquiatra"), ft.dropdown.Option("Psicólogo(a)")])
    nome = ft.TextField(label="Nome (opcional)")
    texto = ft.TextField(label="O que foi dito / orientações / medicação", multiline=True, min_lines=3)
    perg = ft.TextField(label="Perguntas que ele(a) fez (uma por linha)", multiline=True, min_lines=3)
    cab = ft.Text("Nova anotação", size=20)
    btn = ft.Button("Salvar anotação", icon=ft.Icons.SAVE, bgcolor=C.BLACK, color=C.WHITE,
                            on_click=lambda e: salvar())
    cancelar = ft.TextButton("Cancelar edição", visible=False, on_click=lambda e: (limpar(), page.update()))
    freq, hist = ft.Column(spacing=2), ft.Column(spacing=8)

    def limpar():
        editando[0] = None
        data.value, tipo.value = hoje(), "Psiquiatra"
        nome.value = texto.value = perg.value = ""
        cab.value, btn.text, cancelar.visible = "Nova anotação", "Salvar anotação", False

    def editar(n):
        editando[0] = n["id"]
        data.value, tipo.value = br(n["data"]), n["tipo"]
        nome.value, texto.value = n["profissional"] or "", n["texto"] or ""
        perg.value = "\n".join(db.perguntas_da_nota(n["id"]))
        cab.value, btn.text, cancelar.visible = "Editando anotação", "Salvar alterações", True
        raiz.scroll_to(offset=0, duration=300)
        page.update()

    def excluir(n):
        def sim(e):
            db.excluir_nota(n["id"])
            if editando[0] == n["id"]:
                limpar()
            page.pop_dialog()          # Flet 1.x: fecha o diálogo aberto
            atualizar()
            page.update()

        dlg = ft.AlertDialog(title=ft.Text("Excluir esta anotação?"), content=ft.Text("Isso não pode ser desfeito."),
                             actions=[ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                                      ft.TextButton("Excluir", on_click=sim)])
        page.show_dialog(dlg)          # Flet 1.x: abre o diálogo

    def atualizar():
        freq.controls = [ft.Text(f"{n}× · {t} ({tp})") for t, tp, n in db.perguntas_frequentes()] \
            or [ft.Text("Nenhuma pergunta registrada ainda.", color=C.BLACK_54)]
        hist.controls = [cartao(ft.Row([
            ft.Column([ft.Text(f"{br(n['data'])} · {n['tipo']} {n['profissional'] or ''}", size=16),
                       ft.Text(n["texto"] or "")], expand=True, spacing=2),
            ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Editar", on_click=lambda e, n=n: editar(n)),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Excluir", on_click=lambda e, n=n: excluir(n))],
            vertical_alignment=ft.CrossAxisAlignment.START)) for n in db.notas()]

    def salvar():
        try:
            iso = datetime.strptime(data.value.strip(), "%d/%m/%Y").date().isoformat()
        except ValueError:
            data.error_text = "Use DD/MM/AAAA"
            page.update()
            return
        data.error_text = None
        ps = [p.strip() for p in (perg.value or "").splitlines() if p.strip()]
        if editando[0]:
            db.atualizar_nota(editando[0], iso, tipo.value, nome.value, texto.value, ps)
        else:
            db.salvar_nota(iso, tipo.value, nome.value, texto.value, ps)
        limpar()
        atualizar()
        page.update()

    atualizar()
    raiz = ft.Column([
        titulo("Consultas"), cab, ft.Row([data, tipo], wrap=True), nome, texto, perg,
        ft.Row([btn, cancelar]),
        ft.Text("Perguntas que mais se repetem", size=18), freq,
        ft.Text("Anotações", size=18), hist, ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True)
    return raiz
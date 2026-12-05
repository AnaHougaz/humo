from datetime import date
import flet as ft
from src import database as db
from src.config import CAMPOS, ATIVIDADES, SEGURANCA, EXTRAS
from src.ui import icone, FACES, br, elemento

C = ft.Colors

def alerta(nivel):
    extra = "Procure agora o SAMU (192) ou alguém de confiança perto de você. " if nivel >= 3 else ""
    return ft.AlertDialog(
        title=ft.Text("Você não precisa passar por isso sozinho(a)"),
        content=ft.Text(extra + "O CVV atende pelo 188. Em risco imediato, ligue 192 (SAMU). "
                        "Conte também ao seu psiquiatra ou psicólogo."))

def faces(atual, ruim_alto, ao_escolher, dica):
    """5 rostos com rótulo embaixo: extremos, 'Neutro' no meio. Se ruim_alto, a ordem dos rostos se inverte."""
    esq, _, dir_ = dica.partition(" ↔ ")
    rotulos = [esq, "", "Neutro", "", dir_]
    botoes, colunas = [], []

    def pintar(sel):
        for v, b in enumerate(botoes, 1):
            on = v == sel
            b.bgcolor = C.BLACK if on else None
            b.content.color = C.WHITE if on else C.BLACK

    for v in range(1, 6):
        nome = FACES[5 - v if ruim_alto else v - 1]

        def clique(e, v=v):
            pintar(v)
            ao_escolher(v)

        b = ft.Container(ft.Icon(getattr(ft.Icons, nome), size=34), padding=8, border_radius=50,
                         border=ft.Border.all(1, C.BLACK_26), on_click=clique)
        botoes.append(b)
        colunas.append(ft.Column([b, ft.Text(rotulos[v - 1], size=16, color=C.BLACK,
                                             weight=ft.FontWeight.BOLD,
                                             text_align=ft.TextAlign.CENTER)],
                                 expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6))
    pintar(atual)
    return ft.Row(colunas, vertical_alignment=ft.CrossAxisAlignment.START, spacing=2)

def build(page):
    nome = db.get_nome()
    HOJE = date.today().isoformat()
    resp, i, horas = {}, [0], [None]
    passos = [dict(k=k, perg=p, dica=d, tipo="escala", ruim=r, ic=ic) for k, p, d, r, ic in CAMPOS] + [
        dict(k="sono_horas", perg="Quantas horas você dormiu?", tipo="horas"),
        dict(k="atividades", perg="O que você fez hoje?", tipo="atividades"),
        dict(k="seguranca", perg="Algum destes pensamentos apareceu hoje?", tipo="seguranca"),
        dict(k="observacao", perg="Quer anotar algo sobre o seu dia?", tipo="texto")]
    total = len(passos)

    ALTURA_IMG = 400   # tamanho da imagem (maior = mais espaço)
    LARGURA_IMG = 340
    TOPO_IMG = 300    # distância do topo: ~130 alinha com a linha dos rostos. Menor = mais para cima

    valor = ft.Text("— h", size=52)

    def ajustar(d):
        base = horas[0] if horas[0] is not None else 7.0
        horas[0] = min(16.0, max(0.0, base + d))
        valor.value = f"{horas[0]:g}".replace(".", ",") + " h"
        page.update()

    sono = ft.Row([ft.IconButton(ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_size=48, on_click=lambda e: ajustar(-0.5)),
                   valor,
                   ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, icon_size=48, on_click=lambda e: ajustar(0.5))],
                  alignment=ft.MainAxisAlignment.CENTER)
    checks = [ft.Checkbox(label=a) for a in ATIVIDADES]
    seg = ft.RadioGroup(value="0", content=ft.Column([ft.Radio(value=str(n), label=t) for n, t in enumerate(SEGURANCA)]))
    obs = ft.TextField(hint_text="Escreva livremente…", multiline=True, min_lines=5, border_color=C.BLACK)

    contador = ft.Text("", size=18)
    barra = ft.ProgressBar(value=0, color=C.BLACK, bgcolor=C.BLACK_12, height=3)
    corpo = ft.Container(expand=True)
    estilo = ft.ButtonStyle(text_style=ft.TextStyle(size=20))
    estilo_voltar = ft.ButtonStyle(text_style=ft.TextStyle(size=20), color=C.BLACK,
                                   side=ft.BorderSide(1, C.BLACK))
    voltar = ft.OutlinedButton("Voltar", width=170, height=64, style=estilo_voltar,
                               on_click=lambda e: mover(-1))
    proximo = ft.Button("Próxima", width=170, height=64, bgcolor=C.BLACK, color=C.WHITE, style=estilo,
                                on_click=lambda e: mover(1))
    col = ft.Column(expand=True)
    raiz = ft.Container(col, expand=True, padding=ft.Padding.only(top=36, bottom=36))  # margem média

    def escolher(v):
        resp[passos[i[0]]["k"]] = v
        mostrar()  # redesenha com o rosto marcado

    def mostrar():
        p = passos[i[0]]
        contador.value = f"{i[0] + 1}/{total}"
        barra.value = (i[0] + 1) / total
        t = p["tipo"]
        if t == "escala":
            ctrl = faces(resp.get(p["k"]), p["ruim"], escolher, p["dica"])
        elif t == "horas":
            ctrl = sono
        elif t == "atividades":
            ctrl = ft.Column(checks, spacing=4)
        elif t == "seguranca":
            ctrl = seg
        else:
            ctrl = obs

        if t in ("atividades", "seguranca"):
            ctrl = ft.Container(ctrl, bgcolor=C.WHITE, padding=16, border_radius=12,
                                border=ft.Border.all(1, C.BLACK_12),
                                margin=ft.Margin.symmetric(horizontal=8))
        ic = icone(p["k"], p.get("ic") or EXTRAS[p["k"]], 80)
        voltar.disabled = i[0] == 0
        proximo.text = "Salvar" if i[0] == total - 1 else "Próxima"
        conteudo = ft.Column([
            ft.Container(height=24),
            ft.Row([ic, ft.Text(p["perg"], size=26, expand=True)], spacing=16,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Container(height=28), ctrl, ft.Container(height=36),
            ft.Row([voltar, proximo], alignment=ft.MainAxisAlignment.CENTER, spacing=20),
            ft.Container(height=16)],
            scroll=ft.ScrollMode.AUTO)
        corpo.content = ft.Stack([
            # camada de baixo: imagem
            ft.Container(elemento(i[0], ALTURA_IMG), width=LARGURA_IMG, height=ALTURA_IMG,
                         right=0, top=TOPO_IMG, alignment=ft.Alignment.CENTER_RIGHT),
            # camada de cima: perguntas e botões
            ft.Container(conteudo, left=0, right=0, top=0, bottom=0),
        ], expand=True)
        page.update()

    def mover(d):
        if d == 1 and i[0] == total - 1:
            return salvar()
        i[0] = max(0, i[0] + d)
        mostrar()

    def montar():
        i[0] = 0
        col.controls = [
            ft.Row([ft.Text(f"Hoje · {br(HOJE)}", size=16, color=C.BLACK_54), contador],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            barra, corpo]
        mostrar()

    def salvar():
        dados = {c[0]: resp.get(c[0]) for c in CAMPOS}  # perguntas puladas ficam vazias
        dados.update(data=HOJE, sono_horas=horas[0],
                     atividades=",".join(c.label for c in checks if c.value),
                     observacao=obs.value, seguranca=int(seg.value))
        db.salvar_registro(dados)
        concluido(True)
        if dados["seguranca"] > 0:
            page.open(alerta(dados["seguranca"]))

    def editar(r):
        resp.clear()
        resp.update({c[0]: r[c[0]] for c in CAMPOS if r.get(c[0]) is not None})
        horas[0] = r.get("sono_horas")
        valor.value = "— h" if horas[0] is None else f"{horas[0]:g}".replace(".", ",") + " h"
        feitas = (r.get("atividades") or "").split(",")
        for c in checks:
            c.value = c.label in feitas
        seg.value = str(r.get("seguranca") or 0)
        obs.value = r.get("observacao") or ""
        montar()

    def concluido(acabou_de_salvar=False):
        r = db.registro_do_dia(HOJE)
        titulo_ = "Registro salvo" if acabou_de_salvar else "Registro de hoje feito"
        col.controls = [ft.Container(expand=True, alignment=ft.Alignment.CENTER, content=ft.Column([
            icone("fim", "SPA", 100),
            ft.Text(titulo_ + (f", {nome}" if nome else "") + ".", size=28, text_align=ft.TextAlign.CENTER),
            ft.Text("O próximo aparece amanhã. Lembrete às 20h.", size=18, italic=True, color=C.BLACK_54),
            ft.Container(height=16),
            ft.OutlinedButton("Editar registro de hoje", height=56, style=estilo_voltar,
                              on_click=lambda e: editar(r))],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER))]
        page.update()

    if db.registro_do_dia(HOJE):
        concluido()
    else:
        montar()
    return raiz
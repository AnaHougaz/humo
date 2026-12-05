import calendar
from datetime import date, timedelta
import flet as ft
from src import database as db
from src.config import CAMPOS
from src.ui import titulo, seletor, MESES

C = ft.Colors
SEM = ["D", "S", "T", "Q", "Q", "S", "S"]

# ---------------------------------------------------------------- sentimento
# índice 0..4  ->  nível 1..5
NIVEIS = [
    ("Péssimo", ft.Icons.SENTIMENT_VERY_DISSATISFIED, C.RED_500),
    ("Triste",  ft.Icons.SENTIMENT_DISSATISFIED,      C.BLUE_500),
    ("Neutro",  ft.Icons.SENTIMENT_NEUTRAL,           C.YELLOW_600),
    ("Bem",     ft.Icons.SENTIMENT_SATISFIED,         C.PURPLE_500),
    ("Feliz",   ft.Icons.SENTIMENT_VERY_SATISFIED,    C.GREEN_500),
]
CAMPOS_MEDIA = [c[0] for c in CAMPOS]


def nivel(media):
    return min(5, max(1, int(media + 0.5)))


def cor_nivel(valor):
    return NIVEIS[nivel(valor) - 1][2]


def media_registro(r):
    vals = [r.get(k) for k in CAMPOS_MEDIA if r.get(k) is not None]
    return sum(vals) / len(vals) if vals else None


def resumo(modo, d):
    """Retorna (media, contagens[5]) do período, ou (None, [0]*5) se vazio."""
    cont = [0] * 5
    if modo == "dia":
        r = db.registro_do_dia(d.isoformat())
        vals = [r.get(k) for k in CAMPOS_MEDIA if r and r.get(k) is not None]
        for v in vals:
            cont[nivel(v) - 1] += 1
        return (sum(vals) / len(vals) if vals else None), cont
    if modo == "semana":
        ini = d - timedelta(days=(d.weekday() + 1) % 7)
        fim = ini + timedelta(days=6)
    else:
        ini = d.replace(day=1)
        fim = d.replace(day=calendar.monthrange(d.year, d.month)[1])
    medias = [m for m in (media_registro(r) for r in
                          db.registros_entre(ini.isoformat(), fim.isoformat())) if m is not None]
    for m in medias:
        cont[nivel(m) - 1] += 1
    return (sum(medias) / len(medias) if medias else None), cont


def cartao(conteudo, **kw):
    return ft.Container(conteudo, padding=16, border_radius=20,
                        bgcolor=C.with_opacity(0.04, C.BLACK),
                        border=ft.Border.all(1, C.BLACK_12), **kw)


def painel_sentimento(modo, d):
    media, cont = resumo(modo, d)
    quando = {"dia": "do dia", "semana": "da semana", "mes": "do mês"}[modo]
    if media is None:
        return cartao(ft.Column([ft.Text(f"Sentimento {quando}", size=18),
                                 ft.Text("Sem registros neste período.", color=C.BLACK_54)]))

    nome, icone, cor_n = NIVEIS[nivel(media) - 1]
    unidade = "respostas" if modo == "dia" else "dias"

    principal = ft.Row([
        ft.Container(ft.Icon(icone, size=64, color=cor_n), padding=8, border_radius=40,
                     bgcolor=C.with_opacity(0.15, cor_n)),
        ft.Column([ft.Text(f"Sentimento {quando}", size=14, color=C.BLACK_54),
                   ft.Text(nome, size=26, weight=ft.FontWeight.BOLD, color=cor_n),
                   ft.Text("média " + f"{media:.1f}".replace(".", ",") + " de 5",
                           size=13, color=C.BLACK_54)], spacing=0),
    ], spacing=16)

    segmentos = [ft.Container(expand=n, height=18, bgcolor=NIVEIS[i][2])
                 for i, n in enumerate(cont) if n > 0]
    grafico = ft.Container(ft.Row(segmentos, spacing=0), border_radius=9,
                           clip_behavior=ft.ClipBehavior.ANTI_ALIAS)

    colunas = []
    for i, (rot, ic, cl) in enumerate(NIVEIS):
        n = cont[i]
        colunas.append(ft.Column([
            ft.Container(ft.Text(str(n), size=13, weight=ft.FontWeight.BOLD,
                                 color=C.BLACK if cl == C.YELLOW_600 else C.WHITE),
                         width=28, height=28, border_radius=14, alignment=ft.Alignment.CENTER,
                         bgcolor=cl if n else C.BLACK_12),
            ft.Icon(ic, size=40, color=cl if n else C.with_opacity(0.35, cl)),
            ft.Text(rot, size=11, color=C.BLACK_54),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, expand=True))

    return cartao(ft.Column([
        principal,
        ft.Container(height=4),
        grafico,
        ft.Text(f"Distribuição ({unidade} por nível)", size=11, color=C.BLACK_54),
        ft.Row(colunas, spacing=0, vertical_alignment=ft.CrossAxisAlignment.END),
    ], spacing=10))


# ---------------------------------------------------------------- página
def build(page):
    sel, modo = [date.today()], ["dia"]
    cabeca = ft.Text("", size=22, expand=True, text_align=ft.TextAlign.CENTER,
                     weight=ft.FontWeight.W_600)
    cal = ft.Column(spacing=4)
    painel = ft.Column()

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
                media = media_registro(r) if r else None
                cor_dia = cor_nivel(media) if media is not None else None
                marcado = dia == sel[0]
                cels.append(ft.Container(
                    ft.Text(str(dia.day), size=15,
                            color=C.BLACK if (cor_dia is None or cor_dia == C.YELLOW_600) else C.WHITE),
                    expand=True, height=44, alignment=ft.Alignment.CENTER, border_radius=22,
                    bgcolor=cor_dia,
                    border=ft.Border.all(2 if marcado else 1, C.BLACK if marcado else C.BLACK_12),
                    on_click=lambda e, dia=dia: escolher(dia)))
            linhas.append(ft.Row(cels, spacing=4))
        cal.controls = linhas
        painel.controls = [painel_sentimento(modo[0], sel[0])]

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
        painel,
        cartao(ft.Column([
            ft.Row([ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=lambda e: mes(-1)), cabeca,
                    ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=lambda e: mes(1))]),
            cal])),
        ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True, spacing=14)
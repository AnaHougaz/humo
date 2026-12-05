import unicodedata
from collections import Counter
from datetime import date, timedelta
from statistics import mean
import flet as ft
import flet_charts as fch
from src import database as db
from src.config import CAMPOS
from src.services import analise as an
from src.ui import titulo, cartao, seletor, br, br_curto, numero, chip

C = ft.Colors

SONO_IDEAL = 8  # horas dormidas que valem nota 5 (sono_horas é convertido para a escala 1 a 5)

# Uma cor para cada indicador.
COR_IND = {
    "Sono": C.INDIGO_500, "Necessidade de sono": C.CYAN_400,
    "Humor": C.AMBER_500, "Tristeza": C.BLUE_700,
    "Prazer": C.PINK_400, "Vontade de socializar": C.TEAL_400,
    "Ansiedade": C.RED_500, "Irritabilidade": C.DEEP_ORANGE_500,
    "Energia": C.LIME_600, "Vontade de fazer muitas coisas": C.ORANGE_400, "Impulsividade": C.PURPLE_500,
    "Concentração": C.LIGHT_BLUE_500, "Pensamentos acelerados": C.DEEP_PURPLE_400,
    "Apetite": C.GREEN_500, "Autocuidado": C.LIGHT_GREEN_700,
    "Dor física": C.BROWN_400, "Dor emocional": C.BLUE_GREY_500,
}

# (título, explicação da relação, [(indicador, palavra-chave do campo)])
GRUPOS = [
    ("Sono", "Horas dormidas e necessidade de sono", [("Sono", "__sono__"), ("Necessidade de sono", "necessidade")]),
    ("Humor", "Humor e tristeza caminham juntos", [("Humor", "humor"), ("Tristeza", "trist")]),
    ("Prazer e vida social", "Prazer e vontade de estar com pessoas", [("Prazer", "praz"), ("Vontade de socializar", "social")]),
    ("Tensão", "Ansiedade e irritabilidade", [("Ansiedade", "ansied"), ("Irritabilidade", "irrit")]),
    ("Ativação", "Energia, vontade de fazer e impulsividade",
     [("Energia", "energ"), ("Vontade de fazer muitas coisas", "fazer"), ("Impulsividade", "impuls")]),
    ("Mente", "Foco e velocidade dos pensamentos", [("Concentração", "concentr"), ("Pensamentos acelerados", "acelera")]),
    ("Corpo e rotina", "Apetite e cuidado consigo", [("Apetite", "apetite"), ("Autocuidado", "autocuid")]),
    ("Dor", "Dor física e emocional", [("Dor física", "fisic"), ("Dor emocional", "emocional")]),
]


def _norm(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(ch) != "Mn")


def achar(palavra):
    """Acha a chave do campo pelo nome (chave ou nome curto)."""
    for c in CAMPOS:
        k = c[0]
        if palavra in _norm(f"{k} {an.CURTO.get(k, '')}"):
            return k
    return None


def media_indicador(rows, palavra):
    if palavra == "__sono__":
        vals = [min(5, r["sono_horas"] / SONO_IDEAL * 5) for r in rows if r.get("sono_horas") is not None]
    else:
        k = achar(palavra)
        vals = [r[k] for r in rows if k and r.get(k) is not None]
    return mean(vals) if vals else None


def pizza(titulo_g, relacao, itens, rows):
    dados = [(nome, media_indicador(rows, kw)) for nome, kw in itens]
    dados = [(n, m) for n, m in dados if m is not None]
    if not dados:
        return cartao(ft.Text(titulo_g, size=18), ft.Text("Sem dados neste período.", color=C.BLACK_54))

    secoes_pizza = [fch.PieChartSection(
        value=max(m, 0.01), color=COR_IND[n], radius=62)
        for n, m in dados]

    grafico = fch.PieChart(sections=secoes_pizza, sections_space=3,
                           center_space_radius=40, width=200, height=200)

    legenda = ft.Column([
        ft.Row([ft.Container(width=12, height=12, border_radius=6, bgcolor=COR_IND[n]),
                ft.Text(f"{n} · {m:.1f}".replace(".", ","), size=13, expand=True)], spacing=8)
        for n, m in dados], spacing=4)

    return cartao(ft.Text(titulo_g, size=18, weight=ft.FontWeight.W_600),
                  ft.Text(relacao, size=12, color=C.BLACK_54),
                  ft.Row([grafico], alignment=ft.MainAxisAlignment.CENTER),
                  legenda)


def secoes(rows, ini, fim, notas):
    """Texto completo, usado só no botão Copiar."""
    S = [("Período", [f"{br(ini.isoformat())} a {br(fim.isoformat())}",
                      f"{len(rows)} dia(s) com registro de {(fim - ini).days + 1}"])]
    risco = [r["data"] for r in rows if (r.get("seguranca") or 0) > 0]
    S.append(("Segurança", [f"Pensamentos de risco em {len(risco)} dia(s): " + ", ".join(br_curto(x) for x in risco)]
              if risco else ["Nenhum pensamento de risco registrado no período."]))
    if rows:
        linhas = [f"{n}: {m:.1f}" for _, n, m in an.medias(rows)]
        sono = [r["sono_horas"] for r in rows if r.get("sono_horas") is not None]
        if sono:
            linhas.insert(0, f"Sono: média {mean(sono):.1f} h (mín {min(sono):g} · máx {max(sono):g})")
        S.append(("Médias (escala 1 a 5)", linhas))
        S.append(("Padrões observados", [
            f"{p['nome']}: {p['dias']} de {p['total']} dias ({p['pct']}%), {p['episodios']} episódio(s), "
            f"maior sequência {p['maior']} dia(s)" for p in an.padroes(rows) if p["dias"]] or ["Nada marcante."]))
        S.append(("Para conversar", an.observacoes(rows) + ["Mudança: " + x for x in an.mudancas(db.registros(14))]))
        ativ = Counter(a for r in rows for a in (r.get("atividades") or "").split(",") if a)
        S.append(("Atividades mais frequentes", [f"{a}: {n} dia(s)" for a, n in ativ.most_common(5)]))
        S.append(("Anotações do meu dia", [f"{br(r['data'])}: {r['observacao']}" for r in rows if r.get("observacao")]))
    linhas = []
    for n in notas:
        linhas.append(f"{br(n['data'])} · {n['tipo']} {n['profissional'] or ''}: {n['texto'] or ''}".strip())
        ps = db.perguntas_da_nota(n["id"])
        if ps:
            linhas.append("   Perguntas feitas: " + "; ".join(ps))
    S.append(("Consultas no período", linhas))
    return [(t, l) for t, l in S if l]


def tela(page, rows, ant, n, notas, dias):
    """Versão visual para a tela. `dias` = lista de date do período."""
    sono = [r["sono_horas"] for r in rows if r.get("sono_horas") is not None]
    risco = [r["data"] for r in rows if (r.get("seguranca") or 0) > 0]
    out = [ft.Row([numero(f"{len(rows)}/{n}", "dias registrados"),
                   numero("—" if not sono else f"{mean(sono):.1f}".replace(".", ",") + "h", "sono médio"),
                   numero(len(risco), "dias com pensamento de risco")])]
    if risco:
        out.append(ft.Container(ft.Row([
            ft.Icon(ft.Icons.FAVORITE_BORDER), ft.Text(
                "Pensamentos de risco em " + ", ".join(br_curto(x) for x in risco) +
                ". Conte ao seu profissional. CVV 188 · SAMU 192.", expand=True)], spacing=12),
            padding=14, border=ft.Border.all(2, C.BLACK), border_radius=12))
    if not rows:
        return out + [ft.Text("Sem registros neste período.", color=C.BLACK_54)]

    out.append(ft.Text("Indicadores relacionados · média das notas de 1 a 5 no período", size=14, color=C.BLACK_54))
    out += [pizza(t, rel, itens, rows) for t, rel, itens in GRUPOS]

    # pad = [p for p in an.padroes(rows) if p["dias"]]
    # if pad:
    #     out.append(ft.Row([chip(f"{p['nome']} · {p['pct']}%") for p in sorted(pad, key=lambda p: -p["pct"])],
    #                       wrap=True))
    alertas = an.observacoes(rows)
    if alertas:
        out.append(cartao(ft.Text("Para conversar", size=18),
                          *[ft.Row([ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE, size=16), ft.Text(a, expand=True)],
                                   vertical_alignment=ft.CrossAxisAlignment.START) for a in alertas]))
    # ativ = Counter(a for r in rows for a in (r.get("atividades") or "").split(",") if a)
    # if ativ:
    #     out.append(ft.Row([chip(f"{a} · {c}d") for a, c in ativ.most_common(5)], wrap=True))
    for nt in notas:
        ps = db.perguntas_da_nota(nt["id"])
        out.append(cartao(ft.Text(f"{br(nt['data'])} · {nt['tipo']} {nt['profissional'] or ''}", size=16),
                          ft.Text(nt["texto"] or ""),
                          *([ft.Text("Perguntas: " + "; ".join(ps), size=13, color=C.BLACK_54)] if ps else [])))
    return out


def build(page):
    per, conteudo, ultimo = ["7"], ft.Column(spacing=14), [""]

    def preencher():
        n = int(per[0])
        fim = date.today()
        ini = fim - timedelta(days=n - 1)
        rows = db.registros_entre(ini.isoformat(), fim.isoformat())
        ant = db.registros_entre((ini - timedelta(days=n)).isoformat(), (ini - timedelta(days=1)).isoformat())
        notas = [x for x in db.notas() if ini.isoformat() <= x["data"] <= fim.isoformat()]
        dias = [ini + timedelta(days=i) for i in range(n)]
        S = secoes(rows, ini, fim, notas)
        ultimo[0] = "RESUMO HUMÔ\n\n" + "\n\n".join(t.upper() + "\n" + "\n".join("- " + l for l in ls)
                                                  for t, ls in S) + "\n\nAutorrelato feito no app Humô. Não é diagnóstico."
        conteudo.controls = tela(page, rows, ant, n, notas, dias)

    def mudou():
        preencher()
        page.update()

    def copiar(e):
        page.set_clipboard(ultimo[0])
        page.open(ft.SnackBar(ft.Text("Resumo copiado. Cole numa mensagem ou documento.")))

    preencher()
    return ft.Column([
        titulo("Resumo para a consulta"),
        seletor([("7", "Semana"), ("30", "Mês")], per, mudou),
        ft.Button("Copiar resumo completo", icon=ft.Icons.CONTENT_COPY, bgcolor=C.BLACK, color=C.WHITE,
                  on_click=copiar),
        conteudo, ft.Text("Autorrelato, não é diagnóstico.", size=12, color=C.BLACK_54), ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True)
from collections import Counter
from datetime import date, timedelta
from statistics import mean
import flet as ft
from src import database as db
from src.services import analise as an
from src.ui import titulo, cartao, seletor, br, br_curto, numero, barra, chip

C = ft.Colors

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

def seta(d):
    return "▲" if d >= 0.3 else "▼" if d <= -0.3 else "="

def tela(rows, ant, n, notas):
    """Versão visual para a tela."""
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
            padding=14, border=ft.border.all(2, C.BLACK), border_radius=12))
    if not rows:
        return out + [ft.Text("Sem registros neste período.", color=C.BLACK54)]

    antes = {k: m for k, _, m in an.medias(ant)}
    linhas = []
    for k, nome, m in an.medias(rows):
        d = m - antes[k] if k in antes else None
        linhas.append(ft.Row([ft.Text(nome, size=14, width=130, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                              barra(m / 5), ft.Text(f"{m:.1f}", width=30),
                              ft.Text("" if d is None else seta(d), width=18)]))
    out.append(cartao(ft.Text("Médias · seta = vs período anterior", size=18), *linhas))

    pad = [p for p in an.padroes(rows) if p["dias"]]
    if pad:
        out.append(ft.Row([chip(f"{p['nome']} · {p['pct']}%") for p in sorted(pad, key=lambda p: -p["pct"])],
                          wrap=True))
    alertas = an.observacoes(rows)
    if alertas:
        out.append(cartao(ft.Text("Para conversar", size=18),
                          *[ft.Row([ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE, size=16), ft.Text(a, expand=True)],
                                   vertical_alignment=ft.CrossAxisAlignment.START) for a in alertas]))
    ativ = Counter(a for r in rows for a in (r.get("atividades") or "").split(",") if a)
    if ativ:
        out.append(ft.Row([chip(f"{a} · {c}d") for a, c in ativ.most_common(5)], wrap=True))
    for nt in notas:
        ps = db.perguntas_da_nota(nt["id"])
        out.append(cartao(ft.Text(f"{br(nt['data'])} · {nt['tipo']} {nt['profissional'] or ''}", size=16),
                          ft.Text(nt["texto"] or ""),
                          *([ft.Text("Perguntas: " + "; ".join(ps), size=13, color=C.BLACK54)] if ps else [])))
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
        S = secoes(rows, ini, fim, notas)
        ultimo[0] = "RESUMO HUMÔ\n\n" + "\n\n".join(t.upper() + "\n" + "\n".join("- " + l for l in ls)
                                                  for t, ls in S) + "\n\nAutorrelato feito no app Humô. Não é diagnóstico."
        conteudo.controls = tela(rows, ant, n, notas)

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
        ft.ElevatedButton("Copiar resumo completo", icon=ft.Icons.CONTENT_COPY, bgcolor=C.BLACK, color=C.WHITE,
                          on_click=copiar),
        conteudo, ft.Text("Autorrelato, não é diagnóstico.", size=12, color=C.BLACK54), ft.Container(height=20),
    ], scroll=ft.ScrollMode.AUTO, expand=True)
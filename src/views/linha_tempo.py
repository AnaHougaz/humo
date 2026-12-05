from datetime import timedelta
import flet as ft
from src import database as db
from src.services import analise as an
from src.ui import cor, br, br_curto

C = ft.Colors

def preencher_dias(ini, fim):
    """Uma entrada por dia do período (dias sem registro ficam só com a data)."""
    mapa = {r["data"]: r for r in db.registros_entre(ini.isoformat(), fim.isoformat())}
    out, d = [], ini
    while d <= fim:
        out.append(mapa.get(d.isoformat(), {"data": d.isoformat()}))
        d += timedelta(days=1)
    return out

def _faixa(dias, nome, campo, ruim):
    quad = [ft.Container(expand=True, height=22, border_radius=3, bgcolor=cor(r.get(campo), ruim),
                         tooltip=f"{br(r['data'])}: {r.get(campo, '—')}") for r in dias]
    return ft.Column([ft.Text(nome, size=14), ft.Row(quad, spacing=2)], spacing=2)

def faixas(dias):
    return [ft.Text("Claro = melhor · escuro = pior · cinza = sem registro", size=12, color=C.BLACK_54),
            _faixa(dias, "Humor", "humor", False), _faixa(dias, "Energia", "energia", False),
            _faixa(dias, "Ansiedade", "ansiedade", True), _faixa(dias, "Dor emocional", "dor_emocional", True),
            _faixa(dias, "Dor física", "dor_fisica", True)]

def barras_sono(dias):
    horas = [r["sono_horas"] for r in dias if r.get("sono_horas") is not None]
    media = f" · média {sum(horas) / len(horas):.1f} h".replace(".", ",") if horas else ""
    barras = []
    for r in dias:
        h = r.get("sono_horas")
        barras.append(ft.Container(
            expand=True, border_radius=2, bgcolor=C.BLACK if h is not None else C.GREY_200,
            height=3 if h is None else max(3, min(h, 12) * 8),
            tooltip=f"{br(r['data'])}: {'—' if h is None else str(h).replace('.', ',') + ' h'}"))
    return ft.Column([
        ft.Text(f"Horas de sono{media}", size=14),
        ft.Container(ft.Row(barras, spacing=2, vertical_alignment=ft.CrossAxisAlignment.END), height=100),
        ft.Text("Cinza = horas não registradas", size=12, color=C.BLACK_54)], spacing=4)

def padroes_compactos(rows):
    itens = [ft.Text(f"• {p['nome']}: {p['dias']} de {p['total']} dias · maior sequência {p['maior']} dia(s)")
             for p in an.padroes(rows) if p["dias"]]
    return [ft.Text("Padrões no período", size=18)] + (itens or [ft.Text("Nada marcante.", color=C.BLACK_54)])

def widget_sequencias():
    seqs = an.sequencias_boas(db.registros(90))[:3]
    if seqs:
        conteudo = ft.Row([ft.Column([ft.Text(str(n), size=44), ft.Text(nome, size=13, color=C.BLACK_54)],
                                     horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)
                           for nome, n in seqs], alignment=ft.MainAxisAlignment.SPACE_AROUND)
    else:
        conteudo = ft.Text("Seus dias bons seguidos vão aparecer aqui.", color=C.BLACK_54)
    return ft.Container(ft.Column([ft.Text("Dias bons seguidos", size=18), conteudo], spacing=10),
                        padding=16, border=ft.Border.all(1, C.BLACK), border_radius=14)
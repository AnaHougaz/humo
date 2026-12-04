import os, sqlite3
from datetime import date, timedelta
from pathlib import Path
from src.config import CAMPOS

# No celular o Flet fornece uma pasta gravável via variável de ambiente
BASE = Path(os.getenv("FLET_APP_STORAGE_DATA", Path(__file__).resolve().parent.parent / "data"))

def conn():
    BASE.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(BASE / "humo.db")
    c.row_factory = sqlite3.Row
    return c

def init():
    cols = ", ".join(f"{c[0]} INTEGER" for c in CAMPOS)
    with conn() as c:
        c.executescript(f"""
        CREATE TABLE IF NOT EXISTS registros (data TEXT PRIMARY KEY, sono_horas REAL, {cols},
            atividades TEXT, observacao TEXT, seguranca INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS notas (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT,
            tipo TEXT, profissional TEXT, texto TEXT);
        CREATE TABLE IF NOT EXISTS perguntas (id INTEGER PRIMARY KEY AUTOINCREMENT,
            nota_id INTEGER, tipo TEXT, texto TEXT);
        CREATE TABLE IF NOT EXISTS perfil (chave TEXT PRIMARY KEY, valor TEXT);""")

def salvar_registro(d):
    cols = list(d)
    with conn() as c:
        c.execute(f"INSERT OR REPLACE INTO registros ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                  [d[k] for k in cols])

def registros(dias):
    cut = (date.today() - timedelta(days=dias)).isoformat()
    rows = conn().execute("SELECT * FROM registros WHERE data>=? ORDER BY data", (cut,)).fetchall()
    return [dict(r) for r in rows]

def tem_registro(dia):
    return conn().execute("SELECT 1 FROM registros WHERE data=?", (dia,)).fetchone() is not None

def salvar_nota(data, tipo, prof, texto, perguntas):
    with conn() as c:
        cur = c.execute("INSERT INTO notas (data,tipo,profissional,texto) VALUES (?,?,?,?)",
                        (data, tipo, prof, texto))
        for p in perguntas:
            c.execute("INSERT INTO perguntas (nota_id,tipo,texto) VALUES (?,?,?)", (cur.lastrowid, tipo, p))

def notas():
    return [dict(r) for r in conn().execute("SELECT * FROM notas ORDER BY data DESC, id DESC").fetchall()]

def perguntas_frequentes():
    q = """SELECT lower(trim(texto)) t, tipo, COUNT(*) n FROM perguntas
           GROUP BY t, tipo ORDER BY n DESC, t LIMIT 15"""
    return [(r["t"], r["tipo"], r["n"]) for r in conn().execute(q).fetchall()]

def get_nome():
    r = conn().execute("SELECT valor FROM perfil WHERE chave='nome'").fetchone()
    return r["valor"] if r else ""

def set_nome(n):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO perfil VALUES ('nome', ?)", (n,))


def registros_entre(ini, fim):
    q = "SELECT * FROM registros WHERE data>=? AND data<=? ORDER BY data"
    return [dict(r) for r in conn().execute(q, (ini, fim)).fetchall()]

def registro_do_dia(iso):
    r = conn().execute("SELECT * FROM registros WHERE data=?", (iso,)).fetchone()
    return dict(r) if r else None

def atualizar_nota(id_, data, tipo, prof, texto, perguntas):
    with conn() as c:
        c.execute("UPDATE notas SET data=?, tipo=?, profissional=?, texto=? WHERE id=?",
                  (data, tipo, prof, texto, id_))
        c.execute("DELETE FROM perguntas WHERE nota_id=?", (id_,))
        for p in perguntas:
            c.execute("INSERT INTO perguntas (nota_id,tipo,texto) VALUES (?,?,?)", (id_, tipo, p))

def excluir_nota(id_):
    with conn() as c:
        c.execute("DELETE FROM perguntas WHERE nota_id=?", (id_,))
        c.execute("DELETE FROM notas WHERE id=?", (id_,))

def perguntas_da_nota(id_):
    q = "SELECT texto FROM perguntas WHERE nota_id=? ORDER BY id"
    return [r["texto"] for r in conn().execute(q, (id_,)).fetchall()]
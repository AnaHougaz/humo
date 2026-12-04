import threading, time
from datetime import datetime
import flet as ft
from src import database as db

HORA = 20  # lembrete diário às 20h

def iniciar(page):
    def laco():
        ultimo = None
        while True:
            agora = datetime.now()
            hoje = agora.date().isoformat()
            if agora.hour >= HORA and ultimo != hoje and not db.tem_registro(hoje):
                ultimo = hoje
                try:  # notificação do sistema (desktop)
                    from plyer import notification
                    notification.notify(title="Humô", message="Hora do seu registro de hoje 💙", timeout=10)
                except Exception:
                    pass
                try:  # aviso dentro do app
                    page.open(ft.SnackBar(ft.Text("🌙 São 20h — hora do seu registro no Humô"), duration=10000))
                except Exception:
                    pass
            time.sleep(30)
    threading.Thread(target=laco, daemon=True).start()
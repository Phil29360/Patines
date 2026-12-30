# -*- coding: utf-8 -*-
"""
Atelier Patines — lanceur Windows sans fichier .bat
Double-cliquez sur ce fichier : le serveur démarre et le navigateur s'ouvre.
(Nécessite Python installé : https://www.python.org/downloads/)

Pour arrêter l'application : fermez le processus "pythonw" dans le
Gestionnaire des tâches (Ctrl+Alt+Suppr), ou redémarrez simplement
votre ordinateur. Le serveur ne tourne que sur votre machine.
"""

import os
import subprocess
import sys
import threading
import time
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
URL = "http://127.0.0.1:8080"


def open_browser_later():
    time.sleep(2)
    webbrowser.open(URL)


def main():
    server = os.path.join(BASE, "server.py")
    if not os.path.isfile(server):
        # Le lanceur a été copié hors du dossier : on récupère l'application.
        subprocess.run([sys.executable, "-m", "pip", "--version"],
                       capture_output=True)  # simple vérification que Python répond
        print("Placez ce fichier dans le dossier de l'application Atelier Patines.")
        return 1
    proc = subprocess.Popen([sys.executable, server], cwd=BASE)
    threading.Thread(target=open_browser_later, daemon=True).start()
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())

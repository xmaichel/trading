#!/usr/bin/env python3
"""launch_dashboard.py — Lanza el dashboard en puerto fijo.
Corre como no_agent cron para mantenerlo activo.
Si ya está corriendo, no hace nada.
"""
import os
import sys
import socket
from pathlib import Path

PROJECT = Path.home() / "projects" / "trading-dashboard"
PORT = 8050

def is_running():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect(("localhost", PORT))
        s.close()
        return True
    except ConnectionRefusedError:
        return False
    finally:
        s.close()

def main():
    if is_running():
        print(f"✅ Dashboard ya corriendo en http://localhost:{PORT}")
        return
    
    os.chdir(str(PROJECT))
    
    # Override port in app.py source for this run
    # Actually, let's use env variable or just start with fixed port
    os.execvp("python3", ["python3", "-c", f"""
import sys, os
sys.path.insert(0, '{PROJECT}')
os.chdir('{PROJECT}')
from app import app
from modules.portfolio import PortfolioEngine
from modules.signals import TacticalSignals

print('📊 Trading Dashboard — Esteban')
print(f'Running on http://0.0.0.0:{PORT}')
app.run(debug=False, host='0.0.0.0', port={PORT})
"""])
    
if __name__ == "__main__":
    main()

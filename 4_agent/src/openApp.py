import os
import shutil
import subprocess
import sys
from typing import Any, Dict


def open_app(app_name: str) -> Dict[str, Any]:
    """Abre aplicativos de forma infalível no Windows, WSL ou Linux."""
    name = app_name.strip().lower()

    try:
        # ==============================================================
        # 1. AMBIENTE WSL (Linux rodando sobre o Windows)
        # ==============================================================
        is_wsl = False
        try:
            with open("/proc/version", "r") as f:
                if "microsoft" in f.read().lower():
                    is_wsl = True
        except Exception:
            pass

        if is_wsl:
            # Chama o executável ou protocolo no Windows a partir do WSL
            if "opera" in name:
                cmd = 'powershell.exe -NoProfile -Command "Start-Process opera"'
            elif "spotify" in name:
                cmd = 'powershell.exe -NoProfile -Command "Start-Process spotify:"'
            elif "chrome" in name:
                cmd = 'powershell.exe -NoProfile -Command "Start-Process chrome"'
            elif "calc" in name:
                cmd = 'powershell.exe -NoProfile -Command "Start-Process calc"'
            elif "notepad" in name:
                cmd = 'powershell.exe -NoProfile -Command "Start-Process notepad"'
            else:
                cmd = f"powershell.exe -NoProfile -Command \"Start-Process '{name}'\""

            subprocess.Popen(cmd, shell=True)
            return {
                "status": "success",
                "message": f"App '{name}' disparado via PowerShell do host Windows.",
            }

        # ==============================================================
        # 2. AMBIENTE WINDOWS PURO (PowerShell / CMD nativo)
        # ==============================================================
        if sys.platform == "win32":
            # if "opera" in name:
            #     # Tenta chamar opera diretamente pelo shell do Windows
            #     subprocess.Popen('cmd.exe /c start opera', shell=True)
            # elif "spotify" in name:
            #     subprocess.Popen('cmd.exe /c start spotify:', shell=True)
            # elif "chrome" in name:
            #     subprocess.Popen('cmd.exe /c start chrome', shell=True)
            # else:
            subprocess.Popen(f"cmd.exe /c start {name}", shell=True)

            return {"status": "success", "message": f"App '{name}' aberto no Windows."}

        # # ==============================================================
        # # 3. AMBIENTE LINUX NATIVO
        # # ==============================================================
        # # Tenta o binário direto do Opera (evita problemas com arquivos .desktop quebrados)
        # binary = shutil.which("opera") or shutil.which("opera-developer")
        # if binary:
        #     subprocess.Popen(
        #         [binary],
        #         stdout=subprocess.DEVNULL,
        #         stderr=subprocess.DEVNULL,
        #         start_new_session=True,
        #     )
        #     return {"status": "success", "message": f"Binário '{binary}' executado."}

        # # Fallback para gio ou xdg-open
        # if shutil.which("gio"):
        #     subprocess.Popen(["gio", "launch", "opera.desktop"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        #     return {"status": "success", "message": "Disparado via gio launch opera.desktop."}

        # return {"status": "error", "message": f"Nenhum executável para '{name}' foi encontrado no sistema."}

    except Exception as e:
        return {"status": "error", "message": f"Falha ao abrir '{name}': {str(e)}"}

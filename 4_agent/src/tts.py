import asyncio
import os
import queue
import re
import subprocess
import tempfile
import threading
import edge_tts

# VOICE = "en-GB-AlfieNeural"  # Timbre mais claro, expressivo e ágil (estilo James D'Arcy)
# VOICE = "en-GB-ThomasNeural"  # Mais grave, calmo e formal que o RyanNeural
VOICE = "en-GB-RyanNeural"  # Voz britânica mais leve (garantida no edge-tts)

# Fila 1: Frases em texto esperando download
_text_queue: queue.Queue[str | None] = queue.Queue()
# Fila 2: Arquivos MP3 já baixados esperando reprodução imediata
_audio_queue: queue.Queue[tuple[str, str] | None] = queue.Queue()

_PS_LOOP_SCRIPT = """
Add-Type -AssemblyName presentationCore
$player = New-Object system.windows.media.mediaplayer
while ($true) {
    $path = [Console]::In.ReadLine()
    if ($null -eq $path) { break }
    if ($path -ne "") {
        $player.Open($path)
        $player.Play()
        while ($player.NaturalDuration.HasTimeSpan -eq $false) { Start-Sleep -Milliseconds 10 }
        while ($player.Position -lt $player.NaturalDuration.TimeSpan) { Start-Sleep -Milliseconds 20 }
        $player.Close()
        Write-Output "DONE"
    }
}
"""

_ps_process = subprocess.Popen(
    ["powershell.exe", "-NoProfile", "-Command", _PS_LOOP_SCRIPT],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    text=True,
    bufsize=1,
)


def _to_win_path(linux_path: str) -> str:
    """Converte /mnt/c/... ou /tmp/... para caminho Windows sem abrir subprocesso."""
    if linux_path.startswith("/mnt/") and len(linux_path) > 6:
        drive = linux_path[5].upper()
        rest = linux_path[6:].replace("/", "\\")
        return f"{drive}:{rest}"
    # Para /tmp, usa o caminho UNC padrão do WSL2
    distro = os.environ.get("WSL_DISTRO_NAME", "Ubuntu")
    return f"\\\\wsl.localhost\\{distro}" + linux_path.replace("/", "\\")


async def _generate_audio(texto: str, caminho_saida: str) -> None:
    # communicate = edge_tts.Communicate(
    #     texto,
    #     VOICE,
    #     rate="+14%",
    #     pitch="+2Hz",  # Mantém a leveza e clareza característicos do James D'Arcy
    # )
    # communicate = edge_tts.Communicate(
    #     texto,
    #     VOICE,
    #     rate="+8%",
    #     pitch="-6Hz",  # Deixa a voz levemente mais grave e encorpada (estilo Paul Bettany)
    # )
    communicate = edge_tts.Communicate(
        texto,
        VOICE,
        rate="+15%",
        pitch="+4Hz",  # Deixa a voz levemente mais grave e encorpada (estilo Paul Bettany)
    )
    await communicate.save(caminho_saida)


def _download_worker() -> None:
    """Thread 1: Baixa o áudio da próxima frase ENQUANTO a atual está tocando."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    while True:
        frase = _text_queue.get()
        if frase is None:
            break
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            caminho_mp3 = tmp.name
        try:
            loop.run_until_complete(_generate_audio(frase, caminho_mp3))
            caminho_win = _to_win_path(caminho_mp3)
            _audio_queue.put((caminho_mp3, caminho_win))
        except Exception:
            if os.path.exists(caminho_mp3):
                os.remove(caminho_mp3)
        finally:
            _text_queue.task_done()


def _playback_worker() -> None:
    """Thread 2: Toca os áudios já baixados um atrás do outro sem parar."""
    while True:
        item = _audio_queue.get()
        if item is None:
            break
        caminho_mp3, caminho_win = item
        try:
            if _ps_process.stdin and _ps_process.stdout:
                _ps_process.stdin.write(caminho_win + "\n")
                _ps_process.stdin.flush()
                _ps_process.stdout.readline()
        finally:
            if os.path.exists(caminho_mp3):
                os.remove(caminho_mp3)
            _audio_queue.task_done()


threading.Thread(target=_download_worker, daemon=True).start()
threading.Thread(target=_playback_worker, daemon=True).start()


def speak_result(texto: str) -> None:
    """Fala síncrona (usada no encerramento do programa)."""
    if not texto or not texto.strip():
        return
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        caminho_mp3 = tmp.name
    try:
        asyncio.run(_generate_audio(texto, caminho_mp3))
        if _ps_process.stdin and _ps_process.stdout:
            _ps_process.stdin.write(_to_win_path(caminho_mp3) + "\n")
            _ps_process.stdin.flush()
            _ps_process.stdout.readline()
    finally:
        if os.path.exists(caminho_mp3):
            os.remove(caminho_mp3)


def stream_speak(frase: str) -> None:
    limpa = re.sub(r"\{.*\}", "", frase, flags=re.DOTALL).strip()
    if limpa:
        _text_queue.put(limpa)

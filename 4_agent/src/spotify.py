import os
import subprocess
import urllib.parse
import webbrowser
import time
from typing import Any, Dict, Optional

from src.auth import get_spotify_client


"""
Action Nominal Functions
"""


def launch_spotify_app() -> Dict[str, Any]:
    """Inicia o aplicativo desktop do Spotify no Windows."""
    try:
        # 1. Tenta inicialização via protocolo de URI do Windows
        subprocess.Popen(["cmd.exe", "/c", "start", "spotify:"], shell=False)
        return {
            "status": "success",
            "action": "launch_spotify_app",
            "message": "Spotify application launch command sent successfully.",
        }
    except Exception:
        # 2. Fallback buscando diretamente o binário na pasta do usuário
        local_app_data = os.environ.get("APPDATA", "")
        spotify_path = os.path.join(local_app_data, "Spotify", "Spotify.exe")

        if os.path.exists(spotify_path):
            try:
                subprocess.Popen([spotify_path])
                return {
                    "status": "success",
                    "action": "launch_spotify_app",
                    "message": "Spotify executable launched from local storage.",
                }
            except Exception as e:
                return {
                    "status": "error",
                    "message": f"Failed to execute Spotify: {str(e)}",
                }

        return {
            "status": "error",
            "message": "Unable to launch Spotify automatically. App may not be installed.",
        }


def start_spotify_session(sp, device_id: Optional[str] = None) -> Dict[str, Any]:
    """Inicializa a sessão conectando e ativando o dispositivo no Spotify sem iniciar reprodução."""
    try:
        # Se não tiver device_id prévio ou o Spotify não estiver rodando, tenta abrir o app local no Windows
        if not device_id:
            try:
                subprocess.Popen(["cmd.exe", "/c", "start", "spotify:"])
            except Exception:
                pass

            device_id = _ensure_active_spotify_device(sp)

        if not device_id:
            return {
                "status": "idle",
                "message": "Spotify inicializado, mas nenhum dispositivo ativo foi detectado ainda.",
            }

        # Transfere o playback para o dispositivo ativo garantindo force_play=False
        sp.transfer_playback(device_id=device_id, force_play=False)

        # Obtém o nome do dispositivo conectado para confirmação
        devices = sp.devices().get("devices", [])
        device_name = next(
            (d["name"] for d in devices if d["id"] == device_id), "Desktop"
        )

        return {
            "status": "success",
            "action": "session_initialized",
            "device": device_name,
            "message": f"Sessão do Spotify pronta no dispositivo '{device_name}' (em espera).",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def play_track_openbrowser(artist: str = "", track: str = "") -> Dict[str, Any]:
    """Pesquisa e inicia reprodução no Spotify Web via navegador."""
    query = f"{artist} {track}".strip()
    if not query:
        webbrowser.open("https://open.spotify.com")
        return {"status": "success", "message": "Spotify Web aberto na página inicial."}

    encoded_query = urllib.parse.quote_plus(query)
    search_url = f"https://open.spotify.com/search/{encoded_query}"
    webbrowser.open(search_url)
    return {"status": "success", "playing": query}


def play_track(
    sp, device_id: str, data: Optional[Dict[str, Any]] = None, **kwargs
) -> Dict[str, Any]:
    """Inicia ou retoma a reprodução de uma faixa ou artista."""
    try:
        if isinstance(data, dict):
            kwargs.update(data)
        elif isinstance(data, str) and "query" not in kwargs:
            kwargs["query"] = data

        # Extrai de qualquer formato que o modelo mandar
        query = kwargs.get("query")
        track = kwargs.get("track") or kwargs.get("track_name")
        artist = kwargs.get("artist")

        # Se não veio uma query pronta, monta juntando o que o usuário pediu
        parts = []
        if track:
            parts.append(str(track))
        if artist:
            parts.append(str(artist))

        if parts:
            query = " ".join(parts)
        elif not query:
            # Verifica se já há uma faixa tocando antes de tentar dar resume
            current = sp.current_playback()
            if current and current.get("is_playing"):
                return {
                    "status": "error",
                    "message": "Já existe uma música tocando. Especifique o nome da música ou artista em 'query' para trocar.",
                }
            sp.start_playback(device_id=device_id)
            return {"status": "playing", "action": "resumed"}

        # Executa a busca real no Spotify com a query montada
        results = sp.search(q=query, type="track", limit=1)
        tracks = results.get("tracks", {}).get("items", [])

        if tracks:
            track_item = tracks[0]
            sp.start_playback(device_id=device_id, uris=[track_item["uri"]])
            return {
                "status": "playing",
                "track": track_item["name"],
                "artist": track_item["artists"][0]["name"],
            }

        return {
            "status": "not_found",
            "message": f"Nenhuma faixa encontrada para '{query}'.",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def play_playlist(sp, device_id, playlist=None, query=None):
    """Localiza e inicia a reprodução de uma playlist no Spotify."""
    target_playlist = playlist or query or "starred"
    try:
        results = sp.search(q=str(target_playlist), type="playlist", limit=1)
        items = results.get("playlists", {}).get("items", [])
        if items:
            sp.start_playback(device_id=device_id, context_uri=items[0]["uri"])
            return {"status": "playing", "playlist": items[0]["name"]}

        return {
            "status": "not_found",
            "message": f"Playlist '{target_playlist}' não foi encontrada.",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def pause_track(sp, device_id):
    """Pausa a reprodução no dispositivo ativo."""
    try:
        sp.pause_playback(device_id=device_id)
        return {"status": "paused"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def next_track(sp, device_id):
    """Avança para a próxima faixa."""
    try:
        sp.next_track(device_id=device_id)
        return {"status": "success", "action": "next_track"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def previous_track(sp, device_id):
    """Retorna para a faixa anterior."""
    try:
        sp.previous_track(device_id=device_id)
        return {"status": "success", "action": "previous_track"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_current_track(sp):
    """Consulta os dados da faixa atualmente em reprodução."""
    try:
        current = sp.current_playback()
        if current and current.get("item"):
            item = current["item"]
            artists_list = item.get("artists") or []
            artist_names = (
                ", ".join([a["name"] for a in artists_list])
                if artists_list
                else "Unknown Artist"
            )
            return {
                "status": "playing" if current.get("is_playing") else "paused",
                "track": item.get("name", "Unknown Track"),
                "artist": artist_names,
            }
        return {"status": "idle", "message": "No track is currently playing."}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def set_volume(sp, device_id, **kwargs: Any):
    """Ajusta o volume do dispositivo ativo (0 a 100%)."""
    try:
        raw_val = (
            kwargs.get("value")
            or kwargs.get("volume_percentage")
            or kwargs.get("volume")
            or kwargs.get("level")
            or kwargs.get("delta")
            or 50
        )
        val = max(0, min(100, int(raw_val)))
        sp.volume(volume_percent=val, device_id=device_id)
        return {"status": "success", "volume": val}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def mute_track(sp, device_id):
    """Silencia o dispositivo ativo ajustando o volume para zero."""
    try:
        sp.volume(volume_percent=0, device_id=device_id)
        return {"status": "success", "action": "mute", "volume": 0}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_queue(sp, device_id: Optional[str] = None) -> Dict[str, Any]:
    """Consulta a faixa atual e as próximas músicas na fila do Spotify."""
    try:
        queue_data = sp.queue()
        if not queue_data:
            return {
                "status": "idle",
                "message": "Fila do Spotify está vazia no momento.",
            }

        current = queue_data.get("currently_playing")
        current_track = "Nenhuma"
        if current:
            artists = ", ".join([a["name"] for a in current.get("artists", [])])
            current_track = f"{current.get('name', 'Desconhecida')} - {artists}"

        upcoming = []
        for item in queue_data.get("queue", [])[:5]:
            artists = ", ".join([a["name"] for a in item.get("artists", [])])
            upcoming.append(f"{item.get('name', 'Desconhecida')} - {artists}")

        return {
            "status": "success",
            "currently_playing": current_track,
            "upcoming_queue": upcoming,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def include_track_queue(
    sp, device_id: str, query: Optional[str] = None, **kwargs: Any
) -> Dict[str, Any]:
    """Localiza uma faixa e a insere ao final da fila de reprodução ativa."""
    track = kwargs.get("track") or kwargs.get("song")
    artist = kwargs.get("artist")

    search_terms = []
    if track:
        search_terms.append(str(track))
    if artist:
        search_terms.append(str(artist))
    if query:
        search_terms.append(str(query))

    search_query = " ".join(search_terms).strip()

    if not search_query:
        return {
            "status": "error",
            "message": "Informe o nome da faixa ou artista para adicionar à fila.",
        }

    try:
        results = sp.search(q=search_query, type="track", limit=1)
        tracks = results.get("tracks", {}).get("items", [])

        if not tracks:
            return {
                "status": "not_found",
                "message": f"Faixa '{search_query}' não foi localizada no Spotify.",
            }

        track_item = tracks[0]
        sp.add_to_queue(uri=track_item["uri"], device_id=device_id)

        return {
            "status": "success",
            "action": "include_track_queue",
            "track": track_item["name"],
            "artist": ", ".join([a["name"] for a in track_item.get("artists", [])]),
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


"""
Auxiliary Functions
"""
# def _ensure_active_spotify_device(sp, max_retries: int = 3) -> Optional[str]:
#     """Localiza o player ativo, transfere o playback ou aguarda o app acordar."""
#     for attempt in range(max_retries):
#         try:
#             device_list = sp.devices().get("devices", [])
#             if not device_list:
#                 attempt += 1
#                 time.sleep(1)
#                 continue

#             # 1. Se já existir um dispositivo ativo, retorna o ID dele
#             for dev in device_list:
#                 if dev.get("is_active"):
#                     return dev["id"]

#             # 2. Se houver dispositivos, mas nenhum ativo, transfere o playback
#             target_id = device_list[0]["id"]
#             sp.transfer_playback(device_id=target_id, force_play=True)
#             time.sleep(0.5)
#             return target_id

#         except Exception:
#             time.sleep(1)

#     return None


def _ensure_active_spotify_device(sp, max_retries: int = 3) -> Optional[str]:
    """Localiza o player ativo, transfere o playback ou aguarda o app acordar."""
    for _ in range(max_retries):
        try:
            devices_payload = sp.devices()
            device_list = devices_payload.get("devices", []) if devices_payload else []

            if not device_list:
                time.sleep(1)
                continue

            # 1. Se já existir um dispositivo ativo, retorna o ID dele imediatamente
            for dev in device_list:
                if dev.get("is_active"):
                    return dev["id"]

            # 2. Se houver dispositivos, mas nenhum ativo, seleciona o primeiro
            target_id = device_list[0]["id"]

            # force_play=False registra o player como ativo sem forçar o play imediato
            # (evita erro de restrição caso o Spotify não tenha nenhuma faixa engatilhada)
            try:
                sp.transfer_playback(device_id=target_id, force_play=False)
                time.sleep(0.5)
            except Exception:
                # Se falhar na transferência leve, ainda retorna o target_id para que
                # a função chamadora (play_track) force o dispositivo via device_id
                pass

            return target_id

        except Exception:
            time.sleep(1)

    return None


"""
Main Function
"""


def media_player(action: str = "play", **kwargs: Any) -> Dict[str, Any]:
    """Controla reprodução com busca de faixa, artista ou playlist no Spotify."""
    sp = get_spotify_client()

    if not action:
        if any(
            k in kwargs
            for k in ("volume_percentage", "volume", "value", "level", "delta", "mute")
        ):
            action = "set_volume"
        elif any(k in kwargs for k in ("query", "track", "song", "artist", "playlist")):
            action = "play"
        else:
            return {
                "status": "error",
                "message": "Parâmetro 'action' ausente. Especifique 'pause', 'resume', 'next_track', 'mute' ou 'play'.",
            }

    action = str(action or "play").lower().strip()

    track = kwargs.get("track") or kwargs.get("song")
    artist = kwargs.get("artist")
    playlist = kwargs.get("playlist")

    search_terms = []
    if track:
        search_terms.append(str(track))
    if artist:
        search_terms.append(str(artist))
    if playlist:
        search_terms.append(str(playlist))

    query = kwargs.get("query") or " ".join(search_terms).strip() or None

    if sp:
        try:
            device_id = _ensure_active_spotify_device(sp)
            if not device_id:
                return {
                    "status": "idle",
                    "message": "Nenhum dispositivo Spotify ativo encontrado. Abra o Spotify no Windows.",
                }

            # Ações de abrir app
            if action in ["launch_spotify_app", "open_spotify", "start_app"]:
                return launch_spotify_app()
            # Ações de iniciar sessão
            elif action in ["start_session", "start_spotify_session", "init_session"]:
                return start_spotify_session(sp, device_id)
            # Ações de tocar/retomar
            elif action in [
                "play",
                "resume",
                "play_track",
                "resume_track",
                "query",
                "search",
            ]:
                return play_track(sp, device_id, query)
            # Ação de tocar playlist
            elif action == "play_playlist":
                return play_playlist(sp, device_id, playlist, query)
            # Ação de pausar
            elif action in ["pause", "pause_track"]:
                return pause_track(sp, device_id)
            # Ação de passar para a próxima
            elif action in ["next_track", "next", "skip", "skip_to_next"]:
                return next_track(sp, device_id)
            # Ação de passar para a anterior
            elif action in ["previous_track", "previous", "prev"]:
                return previous_track(sp, device_id)
            # Ação de verificar atual
            elif action in [
                "current_track",
                "get_current_track",
                "get_current_track_info",
                "current_song",
                "get_current_song",
                "get_current_song_info",
            ]:
                return get_current_track(sp)
            # Ação de ajustar volume
            elif action in [
                "adjust_volume",
                "set_volume",
                "turn up",
                "turn down",
                "lower",
                "upper",
            ]:
                return set_volume(sp, device_id, **kwargs)
            # Ação de mutar
            elif action in ["mute", "mute_track"]:
                return mute_track(sp, device_id)
            # Ação de verificar a fila
            elif action in ["get_queue", "current_queue", "track_queue"]:
                return get_queue(sp, device_id)
            # Ação de adicionar à fila
            elif action in ["add_track_queue", "include_track_queue"]:
                return include_track_queue(sp, device_id, query=query, **kwargs)
            else:
                return {
                    "status": "error",
                    "message": f"Ação de mídia não reconhecida: '{action}'.",
                }

        except Exception as e:
            return {"status": "error", "message": str(e)}

    return {
        "status": "idle",
        "action": action,
        "message": "Spotify client unavailable or not authenticated.",
    }

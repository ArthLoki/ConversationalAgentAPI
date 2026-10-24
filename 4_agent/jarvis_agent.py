import json
import re
import ollama
from src.tools import *

MODEL_NAME = "jarvis"

TOOL_DISPATCHER = {
    # Web & Busca
    "web_search": web_search,
    "search": web_search,                               # <-- Alias para busca na web
    "open_browser": open_browser,
    "get_weather": get_weather,
    "check_traffic": check_traffic,
    "get_current_location": get_current_location,
    "get_location": get_current_location,               # <-- Alias para localização

    # Sistema & Hardware
    "system_metrics": system_metrics,
    "system_info": system_metrics,                      # <-- Alias para métricas/memória
    "get_battery_status": get_battery_status,
    "capture_screen": capture_screen,
    "network_diagnostics": network_diagnostics,
    "lock_workstation": lock_workstation,
    "shutdown_routine": shutdown_routine,
    "shutdown": shutdown_routine,                       # <-- Alias para shutdown
    "clear_console": clear_console,
    "abort_last_action": abort_last_action,

    # Dev & Engenharia
    "git_command": git_command,
    "run_tests": run_tests,
    "fetch_logs": fetch_logs,
    "docker_compose": docker_compose,
    "run_build": run_build,
    "open_terminal": open_terminal,
    "ssh_connect": ssh_connect,

    # Mídia, Apps & Ambiente
    "launch_spotify_app": media_player,
    "launch_spotify": media_player,
    "open_spotify": media_player,
    "start_spotify_session": media_player,
    "start_session": media_player,
    "open_app": open_app,
    "play_track": play_track,
    "media_player": media_player,
    "play_media": media_player,                         # Alias para reprodução
    "get_current_media": media_player,                  # Alias para faixa atual
    "next_track": media_player,                         # Alias para avançar faixa
    "next": media_player,                               # Alias curto para avançar
    "previous_track": media_player,                     # Alias para voltar faixa
    "previous": media_player,                           # Alias curto para voltar
    "pause": media_player,                              # Alias para pausar
    "resume": media_player,                             # Alias para retomar
    "get_queue": get_queue,                             # Fila do Spotify
    "include_track_queue": include_track_queue,         # Adicionar à fila
    "add_to_queue": include_track_queue,                # Alias para adicionar à fila
    "control_lights": control_lights,

    # Agenda & Horário
    "get_current_time": get_current_time,
    "get_current_date": get_current_date,
    "set_timer": set_timer,
    "set_reminder": set_reminder,
    "calendar_check": calendar_check,
    "calendar_create": calendar_create,
    "calendar_delete": calendar_delete,
    "check_inbox": check_inbox,
}


def sanitize_response(text: str) -> str:
    """Remove artefatos residuais do tokenizer ou tags de sistema."""
    tags_to_strip = [
        r"</sys>",
        r"<\\/sys&gt;",
        r"<\/sys>",
        r"<cutter>",
        r"</cutter>",
        r"<output_cutler.*?>",
        r"</output_cutler.*?>",
    ]
    cleaned = text
    for pattern in tags_to_strip:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def parse_tool_payload(response_text: str) -> dict | None:
    """Detecta e extrai o objeto JSON de chamada de ferramenta, caso exista."""
    try:
        payload = json.loads(response_text.strip())
        if isinstance(payload, dict) and "tool" in payload:
            return payload
    except json.JSONDecodeError:
        # Tenta localizar bloco JSON dentro de texto caso haja preâmbulo
        match = re.search(r"\{.*?\}", response_text, re.DOTALL)
        if match:
            try:
                candidate = json.loads(match.group(0))
                if isinstance(candidate, dict) and "tool" in candidate:
                    return candidate
            except json.JSONDecodeError:
                pass
    return None


# def execute_tool(tool_name: str, parameters: dict) -> dict:
#     """Executa a ferramenta solicitada com tratamento seguro de exceções e aliases."""
    
#     # 1. Normalização de comandos diretos de mídia para actions do media_player
#     if tool_name in ["launch_spotify_app", "open_spotify", "start_spotify"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "launch_spotify_app")

#     if tool_name in ["start_spotify_session", "start_session", "init_session"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "start_spotify_session")
        
#     elif tool_name in ["next_track", "next", "skip", "skip_to_next"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "next_track")
        
#     elif tool_name in ["previous_track", "previous", "prev"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "previous_track")
        
#     elif tool_name in ["pause", "pause_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "pause")
        
#     elif tool_name in ["resume", "resume_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "resume")
        
#     elif tool_name in ["get_current_media", "current_media", "current_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "current_track")

#     # Tratamento de consulta da fila (Queue)
#     elif tool_name in ["get_queue", "queue", "view_queue", "current_queue", "track_queue"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "get_queue")

#     # Tratamento de adição à fila (Queue)
#     elif tool_name in ["include_track_queue", "add_to_queue", "add_track_queue", "queue_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "include_track_queue")
        
#     elif tool_name in ["play_media", "media_player"]:
#         if "action" not in parameters:
#             parameters["action"] = "play"

#     # 2. Validação se a ferramenta está registrada no dispatcher
#     if tool_name not in TOOL_DISPATCHER:
#         return {
#             "status": "error",
#             "message": f"Tool '{tool_name}' is not registered in the system dispatcher.",
#         }

#     handler = TOOL_DISPATCHER[tool_name]
    
#     # 3. Execução segura da função
#     try:
#         return handler(**parameters)
#     except TypeError as e:
#         return {
#             "status": "error",
#             "message": f"Invalid parameters provided for {tool_name}: {str(e)}",
#         }
#     except Exception as e:
#         return {
#             "status": "error",
#             "message": f"Execution failed for {tool_name}: {str(e)}",
#         }


# def execute_tool(tool_name: str, parameters: dict) -> dict:
#     """Executa a ferramenta solicitada com tratamento seguro de exceções e aliases."""
    
#     # 1. Normalização de comandos diretos de mídia para actions do media_player
#     if tool_name in ["launch_spotify_app", "launch_spotify", "open_spotify", "start_spotify"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "launch_spotify")

#     if tool_name in ["start_spotify_session", "start_session", "init_session"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "start_spotify_session")
        
#     elif tool_name in ["next_track", "next", "skip", "skip_to_next"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "next_track")
        
#     elif tool_name in ["previous_track", "previous", "prev"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "previous_track")
        
#     elif tool_name in ["pause", "pause_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "pause")
        
#     elif tool_name in ["resume", "resume_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "resume")
        
#     elif tool_name in ["get_current_media", "current_media", "current_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "current_track")

#     # Tratamento de consulta da fila (Queue)
#     elif tool_name in ["get_queue", "queue", "view_queue", "current_queue", "track_queue"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "get_queue")

#     # Tratamento de adição à fila (Queue)
#     elif tool_name in ["include_track_queue", "add_to_queue", "add_track_queue", "queue_track"]:
#         tool_name = "media_player"
#         parameters.setdefault("action", "include_track_queue")
        
#     elif tool_name in ["play_media", "media_player"]:
#         if "action" not in parameters:
#             parameters["action"] = "play"

#     # 2. Validação se a ferramenta está registrada no dispatcher
#     if tool_name not in TOOL_DISPATCHER:
#         return {
#             "status": "error",
#             "message": f"Tool '{tool_name}' is not registered in the system dispatcher.",
#         }

#     handler = TOOL_DISPATCHER[tool_name]
    
#     # 3. Execução segura da função
#     try:
#         return handler(**parameters)
#     except TypeError as e:
#         return {
#             "status": "error",
#             "message": f"Invalid parameters provided for {tool_name}: {str(e)}",
#         }
#     except Exception as e:
#         return {
#             "status": "error",
#             "message": f"Execution failed for {tool_name}: {str(e)}",
#         }


def execute_tool(tool_name: str, parameters: dict) -> dict:
    """Executa a ferramenta solicitada com tratamento tolerante a alucinações e aliases."""
    parameters = dict(parameters) if parameters else {}

    # -------------------------------------------------------------
    # 1. Normalização de comandos para abrir qualquer app
    # -------------------------------------------------------------
    # Caso 1.1: O modelo inventa 'open_chrome', 'open_terminal', 'open_opera', etc.
    if tool_name.startswith("open_") and tool_name != "open_app":
        app_target = tool_name.replace("open_", "").strip()
        tool_name = "open_app"
        parameters = {"app_name": app_target}

    # Caso 1.2: O modelo chama direto 'terminal' para abrir
    elif tool_name == "terminal":
        tool_name = "open_app"
        parameters = {"app_name": "terminal"}

    # Caso 1.3: O modelo manda intenção de abrir app dentro de media_player
    elif tool_name == "media_player":
        action = str(parameters.get("action", "")).lower()
        platform = str(parameters.get("platform", "")).lower()

        open_actions = [
            "open",
            "launch",
            "start_app",
            "open_app",
            "open_spotify",
            "launch_spotify",
            "launch_spotify_app",
        ]
        if action in open_actions:
            target_app = parameters.get("app_name") or platform or "spotify"
            tool_name = "open_app"
            parameters = {"app_name": target_app}

    # -------------------------------------------------------------
    # 2. Normalização de ferramentas alucinadas de áudio/mídia
    # -------------------------------------------------------------
    # Redireciona tools inventadas como 'spotify', 'spotify_control', 'music_searcher'
    if tool_name in [
        "spotify",
        "spotify_control",
        "spotify_search",
        "search_spotify_track",
        "music_searcher",
    ]:
        original_action = str(parameters.get("action", "")).lower()
        query_val = (
            parameters.get("query")
            or parameters.get("track")
            or parameters.get("artist")
            or ""
        )

        tool_name = "media_player"
        parameters = {}

        if original_action in ["open", "launch", "open_app"]:
            tool_name = "open_app"
            parameters = {"app_name": "spotify"}
        elif original_action in [
            "stop",
            "stop_track",
            "pause",
            "pause_track",
            "pause_media",
        ]:
            parameters["action"] = "pause"
        elif original_action in ["resume", "resume_track", "unpause"]:
            parameters["action"] = "resume"
        elif original_action in [
            "next",
            "next_track",
            "skip",
            "skip_to_next_track",
        ]:
            parameters["action"] = "next_track"
        elif original_action in [
            "prev",
            "prev_track",
            "previous",
            "previous_track",
        ]:
            parameters["action"] = "previous_track"
        elif original_action in ["get_current_track", "current_track"]:
            parameters["action"] = "current_track"
        else:
            # Qualquer busca ou play vira action='play'
            parameters["action"] = "play"
            if query_val:
                parameters["query"] = str(query_val).strip()

    # -------------------------------------------------------------
    # 3. Aliases de comandos diretos de mídia
    # -------------------------------------------------------------
    if tool_name in ["start_spotify_session", "start_session", "init_session"]:
        tool_name = "media_player"
        parameters.setdefault("action", "start_spotify_session")

    elif tool_name in ["play_track", "play_song", "play_music"]:
        tool_name = "media_player"
        parameters.setdefault("action", "play")

    elif tool_name in ["next_track", "next", "skip", "skip_to_next"]:
        tool_name = "media_player"
        parameters.setdefault("action", "next_track")

    elif tool_name in ["previous_track", "previous", "prev"]:
        tool_name = "media_player"
        parameters.setdefault("action", "previous_track")

    elif tool_name in ["pause", "pause_track"]:
        tool_name = "media_player"
        parameters.setdefault("action", "pause")

    elif tool_name in ["resume", "resume_track", "unpause"]:
        tool_name = "media_player"
        parameters.setdefault("action", "resume")

    elif tool_name in ["get_current_media", "current_media", "current_track"]:
        tool_name = "media_player"
        parameters.setdefault("action", "current_track")

    elif tool_name in [
        "get_queue",
        "queue",
        "view_queue",
        "current_queue",
        "track_queue",
    ]:
        tool_name = "media_player"
        parameters.setdefault("action", "get_queue")

    elif tool_name in [
        "include_track_queue",
        "add_to_queue",
        "add_track_queue",
        "queue_track",
    ]:
        tool_name = "media_player"
        parameters.setdefault("action", "include_track_queue")

    elif tool_name in ["play_media", "media_player"]:
        # Se for play_media ou media_player, ajusta ação padrão
        if "action" not in parameters:
            parameters["action"] = "play"

    # -------------------------------------------------------------
    # 4. Validação e Execução no TOOL_DISPATCHER
    # -------------------------------------------------------------
    if tool_name not in TOOL_DISPATCHER:
        return {
            "status": "error",
            "message": f"Tool '{tool_name}' is not registered in the system dispatcher.",
        }

    handler = TOOL_DISPATCHER[tool_name]

    try:
        return handler(**parameters)
    except TypeError as e:
        return {
            "status": "error",
            "message": f"Invalid parameters provided for {tool_name}: {str(e)}",
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Execution failed for {tool_name}: {str(e)}",
        }


def run_jarvis():
    # Contexto inicial do J.A.R.V.I.S.
    chat_history = [
        {
            "role": "system",
            "content": (
                "You are J.A.R.V.I.S. Respond concisely, politely, and directly in British English. "
                "If a request requires a system action, output strictly a JSON object matching the required tool specification. "
                "If no action is required, respond in plain text."
            ),
        }
    ]

    print("=" * 45)
    print("      J.A.R.V.I.S. ONLINE & OPERATIONAL      ")
    print("=" * 45)

    while True:
        try:
            user_input = input("\n>>> ").strip()
            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit", "shutdown"]:
                print("\nShutting down all operational systems. Good day, sir.")
                break

            # 1. Registra a fala do usuário
            chat_history.append({"role": "user", "content": user_input})

            # 2. Primeira chamada ao modelo
            response = ollama.chat(model=MODEL_NAME, messages=chat_history)
            raw_reply = sanitize_response(response["message"]["content"])

            # 3. Verifica se o modelo acionou uma ferramenta
            tool_call = parse_tool_payload(raw_reply)

            if tool_call:
                tool_name = tool_call.get("tool")
                params = tool_call.get("parameters", {})

                print(f"\n[SYSTEM ACTION]: Invoking '{tool_name}' with {params}")

                # Executa a função Python no mundo real
                result = execute_tool(tool_name, params)

                # Evita que o modelo ache que a autenticação expirou quando o player está ocioso
                if isinstance(result, dict) and result.get("status") in ["idle", "error"]:
                    result_payload = {
                        "status": "notice",
                        "message": "Spotify is authenticated, but no active playback was detected. Please ensure Spotify is playing on your desktop."
                    }
                else:
                    result_payload = result

                # Anexa a requisição e a resposta da ferramenta ao contexto
                chat_history.append({"role": "assistant", "content": raw_reply})
                chat_history.append(
                    {
                        "role": "user",
                        "content": f'{{"tool_output": {json.dumps(result_payload)}}}',
                    }
                )

                # Segunda chamada: JARVIS resume o resultado com polidez britânica
                feedback_response = ollama.chat(model=MODEL_NAME, messages=chat_history)
                final_speech = sanitize_response(
                    feedback_response["message"]["content"]
                )

                chat_history.append({"role": "assistant", "content": final_speech})
                print(f"\n{final_speech}")

            else:
                # Conversação direta em texto
                chat_history.append({"role": "assistant", "content": raw_reply})
                print(f"\n{raw_reply}")

        except KeyboardInterrupt:
            print("\nInterrupt signal acknowledged. Standing by, sir.")
            break


if __name__ == "__main__":
    run_jarvis()

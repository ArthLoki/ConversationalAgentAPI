import datetime
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from src.auth import get_calendar_service, get_gmail_service


"""
Google Calendar
"""


def calendar_check(period: str = "today", date: str = "today") -> Dict[str, Any]:
    """Consulta compromissos reais no Google Calendar."""
    service = get_calendar_service()
    if not service:
        return {
            "status": "error",
            "message": "Serviço do Google Calendar indisponível ou não autenticado.",
        }

    try:
        now_utc = datetime.datetime.now(datetime.timezone.utc)

        # Determina o início e fim da consulta conforme o parâmetro
        if date.lower() in ["tomorrow", "amanhã", "amanha"]:
            start_date = (now_utc + datetime.timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            end_date = start_date + datetime.timedelta(days=1)
        elif period.lower() in ["week", "semana"]:
            start_date = now_utc
            end_date = now_utc + datetime.timedelta(days=7)
        else:
            # Default: de agora até o final do dia seguinte
            start_date = now_utc
            end_date = now_utc + datetime.timedelta(days=1)

        time_min = start_date.isoformat().replace("+00:00", "Z")
        time_max = end_date.isoformat().replace("+00:00", "Z")

        events_result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        items = events_result.get("items", [])
        events = [
            {
                "id": item.get("id"),
                "title": item.get("summary", "Sem título"),
                "time": item["start"].get("dateTime", item["start"].get("date")),
                "end_time": item["end"].get("dateTime", item["end"].get("date")),
            }
            for item in items
        ]
        return {"status": "success", "count": len(events), "events": events}
    except Exception as e:
        return {"status": "error", "message": f"Erro ao consultar calendário: {str(e)}"}


def calendar_create(
    title: str, date: str, time: str, duration_minutes: int = 60
) -> Dict[str, Any]:
    """Cria novo compromisso na agenda do Google Calendar."""
    service = get_calendar_service()
    if not service:
        return {
            "status": "error",
            "message": "Serviço do Google Calendar indisponível ou não autenticado.",
        }

    try:
        # Recupera o fuso horário configurado no calendário principal
        calendar_meta = service.calendars().get(calendarId="primary").execute()
        time_zone_str = calendar_meta.get("timeZone", "UTC")
        tz = ZoneInfo(time_zone_str)

        today = datetime.datetime.now(tz).date()

        # Resolve termos relativos para data
        if date.lower() in ["today", "hoje"]:
            target_date = today
        elif date.lower() in ["tomorrow", "amanhã", "amanha"]:
            target_date = today + datetime.timedelta(days=1)
        else:
            try:
                target_date = datetime.datetime.strptime(date, "%Y-%m-%d").date()
            except ValueError:
                target_date = datetime.datetime.strptime(date, "%d/%m/%Y").date()

        # Parsing do horário (aceita "15:30", "15:30:00" ou "3pm")
        clean_time = time.strip().lower()
        if ":" in clean_time:
            time_parts = [int(p) for p in clean_time.split(":")[:2]]
            parsed_time = datetime.time(hour=time_parts[0], minute=time_parts[1])
        else:
            parsed_time = datetime.datetime.strptime(clean_time, "%I%p").time()

        # Combina data, horário e fuso horário correto
        start_dt = datetime.datetime.combine(target_date, parsed_time, tzinfo=tz)
        end_dt = start_dt + datetime.timedelta(minutes=int(duration_minutes))

        event_body = {
            "summary": title,
            "start": {
                "dateTime": start_dt.isoformat(),
                "timeZone": time_zone_str,
            },
            "end": {
                "dateTime": end_dt.isoformat(),
                "timeZone": time_zone_str,
            },
        }

        created_event = (
            service.events().insert(calendarId="primary", body=event_body).execute()
        )

        return {
            "status": "confirmed",
            "id": created_event.get("id"),
            "title": created_event.get("summary"),
            "start": created_event.get("start", {}).get("dateTime"),
            "end": created_event.get("end", {}).get("dateTime"),
            "link": created_event.get("htmlLink"),
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Erro ao criar evento na agenda: {str(e)}",
        }


def calendar_delete(target: str) -> Dict[str, Any]:
    """Remove evento do Google Calendar buscando por ID ou título aproximado."""
    service = get_calendar_service()
    if not service:
        return {
            "status": "error",
            "message": "Serviço do Google Calendar indisponível ou não autenticado.",
        }

    try:
        event_id = None
        event_title = target

        # 1. Tenta deletar diretamente caso o alvo informado já seja o ID
        try:
            event = service.events().get(calendarId="primary", eventId=target).execute()
            if event and event.get("status") != "cancelled":
                event_id = target
                event_title = event.get("summary", target)
        except Exception:
            event_id = None

        # 2. Se não encontrou por ID, busca por texto no título
        if not event_id:
            now_iso = (
                datetime.datetime.now(datetime.timezone.utc)
                .isoformat()
                .replace("+00:00", "Z")
            )
            search_results = (
                service.events()
                .list(
                    calendarId="primary",
                    q=target,
                    timeMin=now_iso,
                    maxResults=10,
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )

            items = search_results.get("items", [])
            if not items:
                # Busca abrangente sem limite de horário de início
                search_results = (
                    service.events()
                    .list(
                        calendarId="primary", q=target, maxResults=10, singleEvents=True
                    )
                    .execute()
                )
                items = search_results.get("items", [])

            if items:
                # Prioriza correspondência que contenha o texto no título
                matched_item = next(
                    (
                        it
                        for it in items
                        if target.lower() in it.get("summary", "").lower()
                    ),
                    items[0],
                )
                event_id = matched_item["id"]
                event_title = matched_item.get("summary", target)

        if not event_id:
            return {
                "status": "not_found",
                "message": f"Nenhum compromisso correspondente a '{target}' foi encontrado.",
            }

        service.events().delete(calendarId="primary", eventId=event_id).execute()

        return {"status": "deleted", "id": event_id, "title": event_title}

    except Exception as e:
        return {"status": "error", "message": f"Erro ao deletar compromisso: {str(e)}"}


"""
Google Gmail
"""


def check_inbox(filter: str = "unread", limit: int = 5) -> Dict[str, Any]:
    """Verifica caixa de entrada de e-mails via Gmail API."""
    gm = get_gmail_service()
    if not gm:
        return {
            "status": "error",
            "message": "Serviço do Gmail não autenticado ou indisponível.",
        }

    query = "label:INBOX"
    if filter == "unread":
        query += " is:unread"
    elif filter == "read":
        query += " is:read"
    elif filter and filter != "all":
        query += f" {filter}"

    try:
        results = (
            gm.users()
            .messages()
            .list(userId="me", q=query, maxResults=max(1, min(limit, 20)))
            .execute()
        )

        messages_meta = results.get("messages", [])
        total_estimate = results.get("resultSizeEstimate", len(messages_meta))

        messages = []
        for msg in messages_meta:
            msg_data = (
                gm.users()
                .messages()
                .get(
                    userId="me",
                    id=msg["id"],
                    format="metadata",
                    metadataHeaders=["From", "Subject", "Date"],
                )
                .execute()
            )

            headers = {
                h["name"].lower(): h["value"]
                for h in msg_data.get("payload", {}).get("headers", [])
            }

            messages.append(
                {
                    "id": msg["id"],
                    "thread_id": msg_data.get("threadId"),
                    "from": headers.get("from", "Desconhecido"),
                    "subject": headers.get("subject", "(Sem assunto)"),
                    "date": headers.get("date", ""),
                    "snippet": msg_data.get("snippet", ""),
                }
            )

        return {
            "status": "success",
            "unread_count": total_estimate if "unread" in query else len(messages),
            "retrieved_count": len(messages),
            "messages": messages,
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Erro ao acessar caixa de entrada: {str(e)}",
        }

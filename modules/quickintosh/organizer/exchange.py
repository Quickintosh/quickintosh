"""Exchange local events without writing to subscribed calendars."""

from datetime import datetime, timedelta, timezone
from icalendar import Calendar, Event
from calendar_store import text, set_event_dates
from uuid import uuid4


def export(rows):
    cal = Calendar()
    cal.add("prodid", "-//Quickintosh//Calendar//EN")
    cal.add("version", "2.0")
    for row in rows:
        if row["kind"] != "event" or row.get("external"):
            continue
        event = Event()
        event.add("uid", row["id"])
        event.add("dtstamp", datetime.now(timezone.utc))
        event.add("summary", row["title"])
        event.add("description", row["notes"])
        set_event_dates(
            event,
            dict(
                row,
                endDay=row["end_day"],
                allDay=row["all_day"],
                endTime=row["end_time"],
            ),
        )
        cal.add_component(event)
    return cal.to_ical()


def import_events(store, raw):
    if len(raw) > 2_000_000:
        raise ValueError("Arquivo grande demais")
    cal = Calendar.from_ical(raw)
    entries = []
    for e in cal.walk("VEVENT"):
        if "RRULE" in e or "RECURRENCE-ID" in e:
            raise ValueError("Evento recorrente não suportado na importação")
        start = e.decoded("dtstart")
        timed = isinstance(start, datetime)
        duration = e.decoded(
            "duration", timedelta(hours=1) if timed else timedelta(days=1)
        )
        end = e.decoded("dtend", start + duration)
        if timed != isinstance(end, datetime) or end <= start:
            raise ValueError("Intervalo inválido")
        if timed:
            start, end = start.astimezone(), end.astimezone()
        else:
            end -= timedelta(days=1)
        entries.append(
            (
                str(uuid4()),
                text(str(e.get("summary", "")), 500, True),
                start.strftime("%Y-%m-%d"),
                start.strftime("%H:%M"),
                end.strftime("%Y-%m-%d"),
                end.strftime("%H:%M"),
                int(not timed),
                text(str(e.get("description", "")), 10000),
            )
        )
    if not entries:
        raise ValueError("Nenhum evento")
    with store.db:
        store.db.executemany(
            "INSERT INTO entries(id,list_id,kind,title,day,time,end_day,end_time,all_day,notes) VALUES(?,'personal','event',?,?,?,?,?,?,?)",
            entries,
        )
    return len(entries)

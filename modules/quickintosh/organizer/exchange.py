"""Exchange local events without writing to subscribed calendars."""

from i18n import tr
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
        for field in ("location", "url"):
            value = row.get("details", {}).get(field)
            if value:
                event.add(field, value)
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
        raise ValueError(tr("File too large"))
    cal = Calendar.from_ical(raw)
    entries = []
    details = []
    for e in cal.walk("VEVENT"):
        if "RRULE" in e or "RECURRENCE-ID" in e:
            raise ValueError(tr("Recurring events cannot be imported"))
        start = e.decoded("dtstart")
        timed = isinstance(start, datetime)
        duration = e.decoded(
            "duration", timedelta(hours=1) if timed else timedelta(days=1)
        )
        end = e.decoded("dtend", start + duration)
        if timed != isinstance(end, datetime) or end <= start:
            raise ValueError(tr("Invalid range"))
        if timed:
            start, end = start.astimezone(), end.astimezone()
        else:
            end -= timedelta(days=1)
        details.append({k: str(e.get(k, "")) for k in ("location", "url")})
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
        raise ValueError(tr("No events"))
    with store.db:
        store.db.executemany(
            "INSERT INTO entries(id,list_id,kind,title,day,time,end_day,end_time,all_day,notes) VALUES(?,'personal','event',?,?,?,?,?,?,?)",
            entries,
        )
        for entry, data in zip(entries, details):
            store.details(entry[0], dict(details=data))
    return len(entries)

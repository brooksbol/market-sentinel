"""Opt-in Aristopaper watchlist scans and comparisons."""

from datetime import datetime, timedelta

from market_sentinel.preclose import ET

TITLE = "Market Sentinel — Newly oversold"


def due_scan(local, opening, closing):
    """Return only the latest scheduled slot, with no stale catch-up."""
    final = closing - timedelta(minutes=30)
    if not opening + timedelta(minutes=30) <= local < closing:
        return None
    if local >= final:
        return final, closing
    first = opening + timedelta(minutes=30)
    due = first + timedelta(hours=(local - first) // timedelta(hours=1))
    return due, min(due + timedelta(hours=1), final)


def compare(report, prior):
    """Advance only valid observations, preserving each symbol through gaps."""
    readings = prior.copy()
    events = []
    for row in report["results"]:
        if "latest" not in row:
            continue
        symbol = row["symbol"]
        current = dict(k=row["latest"]["k"], at=row["data_timestamp"])
        previous_close = dict(k=row["previous_k"], at=row["completed_history_through"] + " close")
        previous = readings.get(symbol, previous_close)
        if previous["at"] >= current["at"]:
            continue
        readings[symbol] = current
        if previous["k"] >= 20 > current["k"]:
            events.append(dict(symbol=symbol, previous=previous, current=current))
    return readings, sorted(events, key=lambda event: (event["current"]["k"], event["symbol"]))


def local_time(value):
    if value.endswith(" close"):
        return value[5:]
    return datetime.fromisoformat(value).astimezone(ET).strftime("%H:%M")


def message(report, final):
    summary = report["summary"]
    events = report["hourly_crossings"]
    heading = "Pre-close preview" if final else "Hourly scan"
    lines = [f"{heading} {summary['provisional_session']} ET",
             f"Provisional | {summary['usable_latest_symbols']}/{summary['configured_symbols']} available",
             f"Newly oversold: {len(events)}"]
    details = [f"{e['symbol']} {e['previous']['k']:.2f}→{e['current']['k']:.2f} "
               f"({local_time(e['previous']['at'])}→{local_time(e['current']['at'])} ET)"
               for e in events]
    for index, detail in enumerate(details):
        remaining = len(details) - index
        suffix = f"+{remaining} more in retained scan evidence"
        if len("\n".join([*lines, detail, suffix])) > 1024:
            lines.append(suffix)
            break
        lines.append(detail)
    if final:
        oversold = sorted(
            (row for row in report["results"] if "latest" in row and row["latest"]["k"] < 20),
            key=lambda row: (row["latest"]["k"], row["symbol"]),
        )
        label = f"Oversold now ({len(oversold)}): " + ", ".join(row["symbol"] for row in oversold)
        if len("\n".join([*lines, label])) <= 1024:
            lines.append(label)
    return "\n".join(lines)

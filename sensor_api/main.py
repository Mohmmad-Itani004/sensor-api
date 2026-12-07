"""Sensor API: store sensor readings in memory, query them, and show a dashboard."""
from html import escape
from threading import Lock
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Sensor API")


class ReadingIn(BaseModel):
    """R2: input validation. Anything outside these rules returns 422."""
    sensor_id: str = Field(min_length=1, max_length=20)
    value: float = Field(ge=-1000, le=1000)
    unit: Literal["C", "%", "V"]


class Reading(ReadingIn):
    id: int


# In-memory store (R1). next_id gives ids 1, 2, 3, ...
# Security fix (reviewer finding, check 3): the store is capped at MAX_READINGS so
# repeated POSTs cannot use up all the server's memory; the oldest reading is dropped.
MAX_READINGS = 10_000
readings: list[Reading] = []
next_id = 1
store_lock = Lock()  # stops two simultaneous POSTs from getting the same id


def clear_store() -> None:
    """Remove all readings and restart ids at 1 (used by the tests)."""
    global next_id
    with store_lock:
        readings.clear()
        next_id = 1


@app.post("/readings", status_code=201, response_model=Reading)
def add_reading(reading: ReadingIn) -> Reading:
    """R1: store a reading and return it with its id."""
    global next_id
    with store_lock:
        stored = Reading(id=next_id, **reading.model_dump())
        readings.append(stored)
        next_id += 1
        if len(readings) > MAX_READINGS:
            del readings[0]
    return stored


@app.get("/readings", response_model=list[Reading])
def list_readings(sensor_id: Optional[str] = None) -> list[Reading]:
    """R3: all readings, or only one sensor's readings."""
    if sensor_id is None:
        return readings
    return [r for r in readings if r.sensor_id == sensor_id]


@app.get("/stats/{sensor_id}")
def sensor_stats(sensor_id: str) -> dict:
    """R4: count, min, max and mean (2 decimals) for one sensor."""
    values = [r.value for r in readings if r.sensor_id == sensor_id]
    if not values:
        raise HTTPException(status_code=404, detail="Unknown sensor")
    return {
        "sensor_id": sensor_id,
        "count": len(values),
        "min": min(values),
        "max": max(values),
        "mean": round(sum(values) / len(values), 2),
    }


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    """R5: last 10 readings, newest first, refreshing every 5 seconds.

    Every value that came from a user is passed through html.escape, so it is
    shown as text and never interpreted as HTML.
    """
    latest = list(reversed(readings[-10:]))
    rows = "".join(
        f"<tr><td>{r.id}</td><td>{escape(r.sensor_id)}</td>"
        f"<td>{r.value}</td><td>{escape(r.unit)}</td></tr>"
        for r in latest
    )
    if not rows:
        rows = '<tr><td colspan="4">No readings yet</td></tr>'
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="5">
  <title>Sensor Dashboard</title>
  <style>
    body {{ font-family: sans-serif; margin: 2rem; }}
    table {{ border-collapse: collapse; }}
    th, td {{ border: 1px solid #ccc; padding: 6px 12px; text-align: left; }}
    th {{ background: #f0f0f0; }}
  </style>
</head>
<body>
  <h1>Sensor Dashboard</h1>
  <p>Last 10 readings, newest first. Refreshes every 5 seconds.</p>
  <table>
    <tr><th>ID</th><th>Sensor</th><th>Value</th><th>Unit</th></tr>
    {rows}
  </table>
</body>
</html>"""

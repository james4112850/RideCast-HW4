from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import pairwise
from math import fsum

from .tools import PRECIPITATION, PROBABILITY, Forecast, Route, ToolError, final_forecast_hour


MAX_CANDIDATES = 9


@dataclass(frozen=True)
class DepartureWindow:
    start: datetime
    end: datetime
    interval: int = 60
    arrive_by: datetime | None = None

    def candidates(self) -> tuple[datetime, ...]:
        if self.end <= self.start:
            raise ValueError("時間窗的結束須晚於起始。跨日請寫明第二個日期，例如「明天 23:30 到後天 01:00」。")
        if not 15 <= self.interval <= 180:
            raise ValueError("候選間隔須為 15 到 180 分鐘。")
        step = timedelta(minutes=self.interval)
        steps, remainder = divmod(self.end - self.start, step)
        if steps + 1 + bool(remainder) > MAX_CANDIDATES:
            raise ValueError(f"每輪最多比較 {MAX_CANDIDATES} 個出發時間。請縮短時間窗或加大間隔。")
        departures = tuple(self.start + i * step for i in range(steps + 1))
        return departures + (self.end,) if remainder else departures


@dataclass(frozen=True)
class Slice:
    checkpoint: int
    district: str
    start: datetime
    end: datetime
    probability: float | None
    weighted_minutes: float | None


@dataclass(frozen=True)
class Candidate:
    departure: datetime
    arrival: datetime
    exposure_minutes: float | None = None
    peak_precipitation_mm: float | None = None
    missing_minutes: float = 0
    status: str = "ok"
    slices: tuple[Slice, ...] = ()


@dataclass(frozen=True)
class Comparison:
    candidates: tuple[Candidate, ...]
    best_departures: tuple[datetime, ...]
    source: str
    retrieved: datetime | None
    arrive_by: datetime | None = None


def score_departure(route: Route, departure: datetime, arrival: datetime, forecast: Forecast) -> Candidate:
    weighted_seconds = Decimal(0)
    rainfall, missing, slices = [], [], []
    for index, (left, right) in enumerate(pairwise(route.checkpoints)):
        cursor = departure + timedelta(seconds=round(left.seconds))
        segment_end = departure + timedelta(seconds=round(right.seconds))
        while cursor < segment_end:
            hour_end = cursor.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
            boundary = min(hour_end, segment_end)
            seconds = int((boundary - cursor).total_seconds())
            minutes = seconds / 60
            station = forecast.locations[index]
            probability = station.value(PROBABILITY, hour_end)
            contribution = None
            if probability is None:
                missing.append(minutes)
            else:
                # Sum exact percentage-seconds before converting the whole trip to minutes.
                part = Decimal(str(probability)) * seconds
                weighted_seconds += part
                contribution = float(part / 6000)
            slices.append(Slice(index + 1, left.district, cursor, boundary, probability, contribution))
            rainfall.append(station.value(PRECIPITATION, hour_end))
            cursor = boundary
    peak = max(rainfall) if rainfall and None not in rainfall else None
    if missing:
        return Candidate(departure, arrival, peak_precipitation_mm=peak,
                         missing_minutes=round(fsum(missing), 2), status="missing_probability", slices=tuple(slices))
    score = (weighted_seconds / 6000).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return Candidate(departure, arrival, float(score), peak, slices=tuple(slices))


def compare_departures(route: Route, window: DepartureWindow, now: datetime, tools) -> Comparison:
    departures = window.candidates()
    duration = timedelta(seconds=round(route.checkpoints[-1].seconds))
    if duration <= timedelta(0):
        raise ToolError("invalid_route", "路線缺少有效的行車時間，無法評估出發方案。")
    last_hour = final_forecast_hour(now)
    # A late trip cannot be selected even with complete weather. Never request its extra hours.
    on_time = [d for d in departures if window.arrive_by is None or d + duration <= window.arrive_by]
    covered = [d for d in on_time if d + duration <= last_hour]
    forecast = None
    if covered:
        latest_arrival = covered[-1] + duration
        last_needed_hour = latest_arrival.replace(minute=0, second=0, microsecond=0)
        if last_needed_hour < latest_arrival:
            last_needed_hour += timedelta(hours=1)
        forecast = tools.get_forecast(route, now, covered[0], last_needed_hour)
    candidates = tuple(
        score_departure(route, departure, departure + duration, forecast)
        if departure in covered
        else Candidate(departure, departure + duration,
                       status="outside_forecast" if departure in on_time else "late_arrival")
        for departure in departures
    )
    best = ()
    eligible = [item for item in candidates if item.status != "late_arrival"]
    if eligible and all(item.status == "ok" for item in eligible):
        minimum = min(item.exposure_minutes for item in eligible)
        best = tuple(item.departure for item in eligible if item.exposure_minutes == minimum)
    return Comparison(candidates, best, forecast.source if forecast else "",
                      forecast.retrieved if forecast else None, window.arrive_by)

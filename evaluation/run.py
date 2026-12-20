"""Run cases.json without internet or model weights. A failed assertion returns exit code 1."""
import argparse
import hashlib
import json
import platform
import statistics
import sys
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from ridecast.agent import RideCast
from ridecast.cli import serialize
from ridecast.config import TAIPEI
from ridecast.tools import DemoTools, LiveTools, forecast_targets

HERE = Path(__file__).parent


class InstrumentedDemo(DemoTools):
    def __init__(self, fixture):
        super().__init__()
        self.variant = fixture
        self.batches = 0

    def sample(self, index, hour_end):
        values = list(super().sample(index, hour_end))
        if self.variant == "no_probability_08" and index == 0 and hour_end.hour == 8:
            values[1] = None
        if self.variant == "no_gust" and index == 0:
            values[3] = None
        return values

    def get_forecast(self, *args):
        self.batches += 1
        return super().get_forecast(*args)

    def get_weather(self, route, depart, now):
        forecast_targets(route, depart, now)  # This check must precede counting a simulated batch.
        self.batches += 1
        return super().get_weather(route, depart, now)


def inspect(turns, tools, engine):
    last = turns[-1]
    report = last.get("report")
    rows = report.rows if report else []
    comparison = last.get("comparison")
    options = comparison.candidates if comparison else []
    winners = comparison.best_departures if comparison else ()
    def stamp(t):
        return t.strftime("%m/%d %H:%M")
    def calls(turn):
        return " / ".join(e["內容"].split("／")[0] for e in turn["trace"] if e["階段"] == "Tool Call")
    data = {
        "status": last["status"], "code": last.get("error_code", ""),
        "calls": [calls(turn) for turn in turns], "first_status": turns[0]["status"],
        "attempts": len(engine.http.attempts), "points": len(rows), "focus": last["memory"].draft.focus,
        "missing": sum(r.incomplete for r in rows), "batches": tools.batches,
        "first_missing": "、".join(k for k,v in (("起點",turns[0]["memory"].draft.origin),
                                             ("終點",turns[0]["memory"].draft.destination)) if not v),
    }
    if rows:
        data.update(depart=stamp(rows[0].eta), eta=stamp(rows[-1].eta), first_end=stamp(rows[0].hour_end),
                    peak=max((r.probability for r in rows if r.probability is not None),default=None),
                    gust=max((r.gust for r in rows if r.gust is not None),default=None))
    if comparison:
        data.update(times=[c.departure.strftime("%H:%M") for c in options],
                    best=[stamp(d) for d in winners], eta_best=[stamp(c.arrival) for c in options if c.departure in winners],
                    scores=[c.exposure_minutes for c in options],
                    late=sum(c.status == "late_arrival" for c in options),
                    outside=sum(c.status == "outside_forecast" for c in options),
                    scored=sum(c.exposure_minutes is not None for c in options))
    return data


def execute(case):
    tools = InstrumentedDemo(case["fixture"])
    engine = RideCast(tools=tools)
    with ExitStack() as stack:
        if case["fixture"] == "timeout":
            tools.get_weather = LiveTools(engine.http).get_weather
            stack.enter_context(patch("ridecast.tools.requests.request", side_effect=requests.Timeout))
            stack.enter_context(patch("ridecast.tools.time.sleep"))
        if case["fixture"] == "short_name":
            engine.ollama_url = "http://localhost:11434"
            mock = Mock()
            mock.json.return_value = {"message": {"content": json.dumps(
                {"origin": "臺北", "destination": "武嶺", "time_text": "明天 08:00"})}}
            stack.enter_context(patch("ridecast.intent.requests.post", return_value=mock))
        turns = []
        for question in case["queries"]:
            turns.append(engine.respond(question, turns[-1]["memory"] if turns else None))
    observed = inspect(turns, tools, engine)
    if "contains" in case["expected"]:
        needle = case["expected"]["contains"]
        observed["contains"] = needle if needle in turns[-1]["answer"] else None
    checks = {k: k in observed and observed[k] == v for k,v in case["expected"].items()}
    checks["final_event"] = all(t["trace"][-1]["階段"] == "Final" for t in turns)
    if case["fixture"] == "timeout":
        observed.pop("batches")  # Real client with a simulated transport. Attempts are counted directly.
    return {**case, "actual": observed, "checks": checks, "passed": all(checks.values()),
            "turns": [serialize(t) for t in turns]}


def latency(case):
    agent = RideCast()
    query = case["queries"][0]
    agent.respond(query)
    times = []
    for _ in range(21):
        start = time.perf_counter_ns()
        agent.respond(query)
        times.append(round((time.perf_counter_ns() - start) / 1e6, 3))
    return {"warmup": 1, "n": len(times), "median_ms": statistics.median(times),
            "p95_nearest_rank_ms": sorted(times)[19], "samples_ms": times}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="Write full JSON, including each turn's tool trace")
    args = parser.parse_args()
    src = (HERE / "cases.json").read_bytes()
    cases = json.loads(src)
    results = [execute(case) for case in cases]
    for row in results:
        failed = [key for key, ok in row["checks"].items() if not ok]
        print(row["id"], "PASS" if row["passed"] else "FAIL", row["title"], *failed)
    report = {
        "executed_at": datetime.now(TAIPEI).isoformat(timespec="seconds"),
        "platform": platform.system(), "python": sys.version.split()[0],
        "dataset_sha256": hashlib.sha256(src).hexdigest(),
        "passed": sum(r["passed"] for r in results), "total":len(results),
        "latency": {case["id"]: latency(case) for case in cases if case["id"] in {"F01","F08"}},
        "cases": results,
    }
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",encoding="utf-8")
    print(f"{report['passed']}/{report['total']} PASS")
    return int(report["passed"] != report["total"])


if __name__ == "__main__":
    raise SystemExit(main())

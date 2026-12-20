import json
import unittest
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from unittest.mock import Mock, patch

import requests

from ridecast.agent import RideCast
from ridecast.cli import comparison_table
from ridecast.config import DEMO_DUE_QUERY, DEMO_NOW, DEMO_QUERY
from ridecast.tools import DemoTools


class FinalWorkflowTests(unittest.TestCase):
    def test_excluded_times_are_not_fetched(self):
        tools = DemoTools()
        with patch.object(tools, "get_forecast", wraps=tools.get_forecast) as fetch:
            result = RideCast(tools=tools).respond(DEMO_DUE_QUERY)
        fetch.assert_called_once()
        start, end = fetch.call_args.args[-2:]
        self.assertEqual((start.hour, end.hour), (7, 18))
        table = comparison_table(result["comparison"])
        self.assertEqual([r["狀態"] for r in table], ["可評分", "可評分", "最低分", "超過抵達期限", "超過抵達期限"])
        self.assertEqual(result["comparison"].best_departures[0].hour, 9)

    def test_never_fetch_when_every_trip_is_late(self):
        tools = DemoTools()
        with patch.object(tools, "get_forecast") as fetch:
            result = RideCast(tools=tools).respond(DEMO_DUE_QUERY.replace("18:00", "15:00"))
            fetch.assert_not_called()
        self.assertEqual(result["error_code"], "no_feasible_departure")
        self.assertFalse(result["comparison"].best_departures)

    def test_displayed_example_and_chinese_clock(self):
        for example in ("最晚 18:00 要抵達。幾點出門較少遇雨？", "最晚下午六點抵達", "18:00 前到達"):
            with self.subTest(example=example):
                answer = RideCast().respond(DEMO_DUE_QUERY.replace("最晚 18:00 抵達", example))
                self.assertEqual(answer["comparison"].best_departures[0].hour, 9)

    def test_invalid_deadlines_do_not_silently_disappear(self):
        for text in ("最晚 18:00 抵達", "明天 07:00 到 11:00，最晚下午抵達",
                     "明天 07:00 到 11:00，最晚 25:00 抵達", "明天 23:30 到後天 01:00，最晚 08:30 抵達",
                     "明天 07:00 到 11:00，最晚 18:00 抵達，最晚 17:00 到"):
            turn = RideCast().respond("從臺北車站到武嶺，" + text)
            self.assertEqual(turn["error_code"], "invalid_window", text)
            self.assertFalse(any(e["階段"] == "Tool Call" for e in turn["trace"]))

    def test_deadline_survives_missing_fields_and_day_shift(self):
        agent = RideCast()
        draft = agent.respond("後天何時出發較好？")
        second = agent.respond("07:00 到 11:00，最晚 18:00 抵達", draft["memory"])
        last = agent.respond("從臺北車站到武嶺。", second["memory"])
        result = last["comparison"]
        self.assertEqual(result.arrive_by.strftime("%m/%d %H:%M"), "11/24 18:00")
        self.assertEqual(result.best_departures[0].strftime("%m/%d %H:%M"), "11/24 09:00")

    def test_slices_cover_duration_once_and_sum_to_score(self):
        result = RideCast().respond(DEMO_DUE_QUERY)["comparison"]
        for item in result.candidates:
            if item.status == "late_arrival":
                self.assertFalse(item.slices)
                continue
            cursor = item.departure
            for s in item.slices:
                self.assertEqual(s.start, cursor)
                self.assertLess(s.start, s.end)
                self.assertLessEqual(s.end, s.start.replace(minute=0, second=0) + timedelta(hours=1))
                self.assertAlmostEqual((s.end-s.start).total_seconds() * s.probability / 6000, s.weighted_minutes)
                cursor = s.end
            self.assertEqual(cursor, item.arrival)
            total = sum(Decimal(str(s.weighted_minutes)) for s in item.slices)
            self.assertEqual(float(total.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)), item.exposure_minutes)

    def test_decimal_half_cent_rounding(self):
        comparison = RideCast().respond(DEMO_DUE_QUERY)["comparison"]
        best = comparison.candidates[2]
        self.assertEqual(sum(Decimal(str(s.weighted_minutes)) for s in best.slices), Decimal("195.975"))
        self.assertEqual(best.exposure_minutes, 195.98)

    def test_expired_or_future_cache_is_not_used(self):
        agent = RideCast()
        first = agent.respond(DEMO_QUERY)
        for minutes, expected in ((-1, 1), (15, 0), (16, 1)):
            turn = agent.respond("只看氣溫", first["memory"], DEMO_NOW + timedelta(minutes=minutes))
            self.assertEqual(sum(e["內容"] == "get_weather" for e in turn["trace"]), expected)

    def test_truncated_station_name_is_rejected(self):
        response = Mock()
        response.json.return_value = {"message": {"content": json.dumps(
            {"origin": "臺北", "destination": "武嶺", "time_text": "明天 08:00"})}}
        with patch("ridecast.intent.requests.post", return_value=response):
            turn = RideCast(ollama_url="http://localhost:11434").respond("臺北車站出發，目的地是武嶺。明天 08:00")
        self.assertEqual(turn["error_code"], "missing_fields")
        self.assertEqual(turn["memory"].draft.key, ("", "武嶺"))
        self.assertIn("起點：", turn["answer"])

    def test_model_disconnection_leaves_known_fields(self):
        with patch("ridecast.intent.requests.post", side_effect=requests.ConnectionError) as post:
            turn = RideCast(ollama_url="http://localhost:11434").respond("終點：武嶺；出發時間：明天 08:00")
        post.assert_called_once()
        self.assertEqual(turn["status"], "clarify")
        self.assertEqual(turn["memory"].draft.destination, "武嶺")

    def test_missing_probability_in_late_trip_does_not_block_on_time_trips(self):
        class Partial(DemoTools):
            def sample(self, index, hour_end):
                values = list(super().sample(index, hour_end))
                if index == 0 and hour_end.hour == 12:
                    values[1] = None
                return values
        agent = RideCast(tools=Partial())
        self.assertEqual(agent.respond(DEMO_DUE_QUERY)["status"], "ok")
        self.assertEqual(agent.respond(DEMO_DUE_QUERY.replace("18:00", "20:00"))["status"], "partial")


if __name__ == "__main__":
    unittest.main()

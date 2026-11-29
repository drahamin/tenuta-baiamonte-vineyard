from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class Release112TvCellarTests(unittest.TestCase):
    def test_tv_uses_three_authoritative_harvest_dates_and_readable_pressure_lines(self) -> None:
        javascript = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
        css = (ROOT / "app" / "static" / "display-extra.css").read_text(encoding="utf-8")

        self.assertIn("function tvHarvestSchedule", javascript)
        self.assertIn("recommended_pick_date", javascript)
        self.assertIn("forecast.final_forecast_date", javascript)
        self.assertIn("GDD & HARVEST FORECAST", javascript)
        self.assertIn("function tvHarvestGdd", javascript)
        self.assertIn("GW2000", javascript)
        self.assertIn("function pressureSparkline", javascript)
        self.assertIn("domainMin=Math.max(0", javascript)
        self.assertIn("domainMax=Math.min(100", javascript)
        self.assertIn("drawScale=Math.max(1,Math.min(2.4,w/520,h/260))", javascript)
        self.assertIn("todayPosition,includeZero:false", javascript)
        self.assertIn('viewBox="0 0 100 34"', javascript)
        self.assertIn('<div class="pressure-scale"', javascript)
        self.assertNotIn('<span class="pressure-scale"', javascript)
        self.assertIn(".tv-harvest-three", css)
        self.assertIn(".tv-pressure-roll svg", css)
        self.assertIn(".pressure .pressure-scale{", css)
        self.assertIn("font:700 clamp(8px,.54vw,19px)/1", css)
        self.assertIn(".pressure .pressure-scale b{display:block;font:inherit", css)
        self.assertIn("grid-template-rows:auto auto minmax(0,1fr) auto", css)

    def test_physical_vessel_type_and_process_stage_are_independent(self) -> None:
        dashboard = (ROOT / "app" / "static" / "app.js").read_text(encoding="utf-8")
        display = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        source = (ROOT / "app" / "domains" / "cellar.py").read_text(encoding="utf-8")

        for javascript in (dashboard, display):
            self.assertIn("function vesselType(type,stage)", javascript)
            self.assertIn("function cellarStageClass(stage)", javascript)
            self.assertIn("vessel-${vesselType", javascript)
            self.assertIn("stage-${cellarStageClass", javascript)
        self.assertIn('name="container_type"', html)
        self.assertIn("Save vessel & mode", html)
        self.assertIn('"container_type": container_type', source)


if __name__ == "__main__":
    unittest.main()

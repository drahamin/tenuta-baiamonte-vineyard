import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class WeatherAnimationTests(unittest.TestCase):
    def test_operations_today_maps_live_conditions_to_distinct_scenes(self):
        source = (ROOT / "app" / "static" / "app.js").read_text()
        for scene in (
            "storm",
            "pouring",
            "sleet",
            "hail",
            "snow",
            "drizzle",
            "rain",
            "fog",
            "partly-cloudy",
            "cloudy",
            "clear-night",
            "clear",
            "windy",
        ):
            self.assertIn(f"return'{scene}'", source)
        self.assertIn("weather-scene-${scene}", source)

    def test_rain_uses_depth_based_canvas_and_reduced_motion_fallback(self):
        css = (ROOT / "app" / "static" / "app.css").read_text()
        script = (ROOT / "app" / "static" / "weather-effects.js").read_text()
        html = (ROOT / "app" / "static" / "index.html").read_text()
        self.assertIn("weather-canvas", script)
        self.assertIn("devicePixelRatio", script)
        self.assertIn("canvas-rain::before{display:none", css)
        self.assertIn("baiamonteStormFlash", css)
        self.assertIn("prefers-reduced-motion:reduce", css)
        self.assertIn("weather-effects.js", html)

    def test_tv_weather_page_uses_animation_with_neutral_today_background(self):
        script = (ROOT / "app" / "static" / "display.js").read_text()
        css = (ROOT / "app" / "static" / "display-extra.css").read_text()
        html = (ROOT / "app" / "static" / "display.html").read_text()
        self.assertIn("weather-scene-${scene}", script)
        self.assertIn("BaiamonteWeatherEffects", script)
        self.assertIn("canvas-rain::before{display:none", css)
        self.assertIn("tvStormFlash", css)
        self.assertIn("weather-effects.js", html)
        self.assertIn('id="tvWeatherPageMotion"', html)
        self.assertNotIn('id="tvWeatherMotion"', html)
        self.assertNotIn('data-screen="0"].weather-scene-', css)

    def test_pi_zero_tv_uses_cached_assets_and_low_power_weather(self):
        server = (ROOT / "app" / "display_server.py").read_text()
        script = (ROOT / "app" / "static" / "weather-effects.js").read_text()
        display_script = (ROOT / "app" / "static" / "display.js").read_text()
        markup = (ROOT / "app" / "static" / "display.html").read_text()
        self.assertIn('path.startswith("/assets/")', server)
        self.assertIn("max-age=31536000, immutable", server)
        self.assertIn('data-low-power="true"', server)
        self.assertIn("document.replace('loading=\"eager\"', 'loading=\"lazy\"')", server)
        self.assertIn("data-src", server)
        self.assertIn("dataset.lowPower==='true'", script)
        self.assertIn("function manageLowPowerFrames", display_script)
        self.assertIn("function setManagedFrameSource", display_script)
        self.assertIn("function setLowPowerCameraPages", display_script)
        self.assertIn("dataset.cameraMode='scheduled-cache'", display_script)
        self.assertNotIn("[3,4,10].forEach", display_script)
        self.assertNotIn("weatherFrame.src=", display_script)
        self.assertNotIn("adsbFrame.src=", display_script)
        self.assertNotIn("aisFrame.src=", display_script)
        self.assertIn('html[data-low-power="true"]', markup)

    def test_tv_weather_page_has_animated_icons_and_scene(self):
        markup = (ROOT / "app" / "static" / "display.html").read_text()
        script = (ROOT / "app" / "static" / "display.js").read_text()
        styles = (ROOT / "app" / "static" / "display-extra.css").read_text()
        self.assertIn('id="tvWeatherPageMotion"', markup)
        self.assertIn('id="tvWeatherCurrent"', markup)
        self.assertIn("function weatherIcon", script)
        self.assertIn("weather-forecast-icon", script)
        self.assertIn("@keyframes weatherIconFloat", styles)
        self.assertIn("prefers-reduced-motion:reduce", styles)

    def test_tv_remote_supports_samsung_key_paths_and_focus_recovery(self):
        script = (ROOT / "app" / "static" / "display.js").read_text()
        for token in (
            "registerKeyBatch",
            "MediaTrackPrevious",
            "MediaTrackNext",
            "document.addEventListener('keydown',handleSamsungRemote,true)",
            "document.addEventListener('keyup',handleSamsungRemote,true)",
            "restoreTvFocus()",
        ):
            self.assertIn(token, script)


if __name__ == "__main__":
    unittest.main()

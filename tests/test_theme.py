import unittest

import plotly.express as px

from core.theme import apply_certiva_plotly, build_certiva_css, get_palette


class TestCertivvaTheme(unittest.TestCase):
    def test_light_and_dark_palettes(self) -> None:
        light = get_palette("light")
        dark = get_palette("dark")
        self.assertEqual(light["bg"], "#FFFFFF")
        self.assertEqual(light["primary"], "#0056D2")
        self.assertEqual(light["text_primary"], "#0B1220")
        self.assertEqual(dark["bg"], "#0B1120")
        self.assertEqual(dark["surface"], "#111827")
        self.assertEqual(dark["primary"], "#3B82F6")

    def test_css_contains_certivva_tokens(self) -> None:
        light_css = build_certiva_css("light")
        dark_css = build_certiva_css("dark")
        self.assertIn("#0056D2", light_css)
        self.assertIn("#CBD5E1", light_css)
        self.assertIn("#0B1120", dark_css)
        self.assertIn("Source Sans 3", light_css)
        self.assertIn("Manrope", light_css)

    def test_apply_certiva_plotly(self) -> None:
        fig = px.bar(x=["A", "B"], y=[10, 20])
        styled_light = apply_certiva_plotly(fig, "light", height=320)
        self.assertEqual(styled_light.layout.height, 320)
        self.assertEqual(styled_light.layout.plot_bgcolor, "#FFFFFF")

        styled_dark = apply_certiva_plotly(fig, "dark")
        self.assertEqual(styled_dark.layout.plot_bgcolor, "#111827")


if __name__ == "__main__":
    unittest.main()

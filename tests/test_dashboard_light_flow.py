"""In the light theme the pipeline flow card is light, and the colours of its
titles, badges and connectors are readable on it."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

PAGE = (Path(__file__).resolve().parents[1]
        / "skills/_core/command_center/static/index.html").read_text(encoding="utf-8")


def light_rule(selector: str) -> str:
    """The declarations of the light-theme rule for one selector, or ''."""
    pattern = r'\[data-theme="light"\]\s+' + re.escape(selector) + r'\s*\{([^}]*)\}'
    match = re.search(pattern, PAGE)
    return match.group(1) if match else ""


class LightFlowCardTests(unittest.TestCase):
    def test_the_card_uses_the_light_surface(self) -> None:
        rule = light_rule(".flujo-general-card")
        self.assertIn("background: var(--surface)", rule)

    def test_passed_and_active_titles_drop_the_white_glow(self) -> None:
        for selector in (".flujo-step--lit .flujo-title", ".flujo-step--active .flujo-title"):
            with self.subTest(selector=selector):
                rule = light_rule(selector)
                self.assertIn("text-shadow: none", rule)
                self.assertNotIn("#ffffff", rule)

    def test_badges_and_pending_steps_use_dark_ink(self) -> None:
        self.assertIn("color: #047857", light_rule(".flujo-step--lit .flujo-badge"))
        self.assertIn("color: #0369a1", light_rule(".flujo-step--active .flujo-badge"))
        self.assertIn("color: #475569", light_rule(".flujo-step--unlit .flujo-badge"))
        self.assertIn("background: #cbd5e1", light_rule(".flujo-connector--unlit"))

    def test_the_active_summary_badge_overrides_its_inline_colour(self) -> None:
        self.assertIn("color: #0369a1 !important", light_rule("#flujoActiveBadge"))

    def test_phase_cards_are_light_in_the_light_theme(self) -> None:
        for selector in (".phase-card--lit", ".phase-card--active"):
            with self.subTest(selector=selector):
                rule = light_rule(selector)
                self.assertIn("linear-gradient(135deg, #ffffff", rule)
                self.assertNotIn("31, 41, 55", rule)

    def test_the_dark_theme_keeps_its_gradient(self) -> None:
        self.assertIn("rgba(17, 24, 39, 0.98)", PAGE)


if __name__ == "__main__":
    unittest.main()

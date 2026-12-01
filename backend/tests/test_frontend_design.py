"""Guards for the presentation redesign: tokens, self-hosted fonts, and an honest reading wait."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "backend" / "web"


def test_tokens_match_the_shared_palette():
    css = (WEB / "css" / "tokens.css").read_text()
    for token in ("#fafaf9", "#ffffff", "#e7e5e4", "#0f172a", "#64748b", "#0e4a44", "#0a3531",
                  "--font-sans", "--font-display", "Instrument Serif", "Inter"):
        assert token in css, token
    assert "0.9375rem" in css  # 15px body


def test_fonts_are_self_hosted():
    html = (WEB / "index.html").read_text()
    css = (WEB / "css" / "tokens.css").read_text()
    joined = html + css
    assert "fonts.googleapis.com" not in joined and "fonts.gstatic.com" not in joined
    assert "/app/fonts/inter-latin.woff2" in css
    assert (WEB / "fonts" / "inter-latin.woff2").is_file()
    assert (WEB / "fonts" / "instrument-serif-latin.woff2").is_file()


def test_reading_wait_stays_honest():
    overview = (WEB / "js" / "views" / "workspace" / "overview.js").read_text()
    ui = (WEB / "js" / "ui.js").read_text()
    for sentence in (
        "Preparing your career assessment. This usually takes about a minute.",
        "Still working. A careful assessment can take about a minute and a half.",
        "Still working — trying once more. This will not hang.",
    ):
        assert sentence in overview, sentence
    assert "not which step it has reached" in ui
    assert "PMs who have a background like yours" in ui
    assert "peer pattern" not in ui.lower()
    assert "closest PMs" not in overview
    assert "id: \"ov-ai-status\"" in ui
    assert "syncReadingProgress" in overview
    assert "Try the assessment again" in overview
    privacy = (WEB / "js" / "main.js").read_text()
    assert "off until you turn it on" not in privacy
    assert "Your profile stays anonymous." in privacy
    assert "You are never shown to anyone else as an individual." in privacy
    assert "You can export or delete your data." in privacy


def test_workspace_keeps_visible_focus():
    css = (WEB / "css" / "workspace.css").read_text()
    assert css.count(":focus-visible") >= 5

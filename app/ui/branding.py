"""App identity. Uses a neutral icon: the NASA insignia is a protected mark and is not used."""
from pathlib import Path

THEME_NAME = "Deep Space Analytics"
APP_TITLE = "Web Usage Analytics - NASA HTTP Logs (1995)"
APP_SUBTITLE = "Exploring User Navigation Across Digital Space"
APP_TAGLINE = "Mission Control · Web Usage Mining · CRISP-DM"

# Local asset (preferred) — transparent PNG at project/assets/nasa_logo.png
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
NASA_LOGO_PATH = _PROJECT_ROOT / "assets" / "nasa_logo.png"
NASA_LOGO_URL = (
    str(NASA_LOGO_PATH.as_uri()) if NASA_LOGO_PATH.exists()
    else "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><circle cx='32' cy='32' r='14' fill='%2314b8a6'/><ellipse cx='32' cy='32' rx='28' ry='9' fill='none' stroke='%23e2e8f0' stroke-width='3' transform='rotate(-20 32 32)'/></svg>"
)
NASA_LOGO_WIDTH_SIDEBAR = 88
NASA_LOGO_WIDTH_HERO = 120
NASA_LOGO_WIDTH_LOADING = 100

# SVG red vector accent (inspired by NASA logotype swoosh)
RED_SWOOSH_SVG = """
<svg class="nasa-swoosh" viewBox="0 0 120 8" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <path d="M0 4 Q30 0 60 4 T120 4" stroke="#FC3D21" stroke-width="2.5" fill="none" stroke-linecap="round"/>
</svg>
"""

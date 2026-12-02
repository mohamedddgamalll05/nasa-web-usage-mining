"""NASA Deep Space Analytics — design tokens (logo-inspired palette)."""

# Deep space — pure black base (no white surfaces)
BG_VOID = "#000000"
BG_PRIMARY = "#020408"
BG_SECONDARY = "#050A14"
BG_SURFACE = "#0A1020"
BG_CARD = "#0D1528"

# NASA brand colors
NASA_BLUE = "#0B3D91"
NASA_BLUE_BRIGHT = "#2563EB"
NASA_BLUE_ELECTRIC = "#60A5FA"
NASA_RED = "#FC3D21"
NASA_RED_ACCENT = "#EF4444"

# Typography
TEXT_PRIMARY = "#FFFFFF"
TEXT_SECONDARY = "#CBD5E1"
TEXT_MUTED = "#94A3B8"

# Effects
BORDER = "rgba(11, 61, 145, 0.25)"
GLOW_BLUE = "rgba(37, 99, 235, 0.25)"
GLOW_RED = "rgba(252, 61, 33, 0.20)"

PLOTLY_COLORS = [
    NASA_BLUE,
    NASA_BLUE_BRIGHT,
    NASA_BLUE_ELECTRIC,
    "#1E40AF",
    NASA_RED,
    NASA_RED_ACCENT,
    "#93C5FD",
    "#F87171",
]

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0, 0, 0, 0)",
    plot_bgcolor="rgba(5, 10, 20, 0.85)",
    font=dict(
        family="Inter, 'Segoe UI', system-ui, sans-serif",
        color=TEXT_PRIMARY,
        size=12,
    ),
    colorway=PLOTLY_COLORS,
    title_font=dict(size=15, color=TEXT_PRIMARY, family="Inter, sans-serif"),
    legend=dict(
        bgcolor="rgba(17, 24, 39, 0.9)",
        bordercolor=BORDER,
        borderwidth=1,
        font=dict(color=TEXT_SECONDARY, size=11),
    ),
    margin=dict(l=52, r=28, t=60, b=52),
    xaxis=dict(
        gridcolor="rgba(11, 61, 145, 0.12)",
        linecolor=BORDER,
        zerolinecolor=BORDER,
        tickfont=dict(color=TEXT_MUTED, size=11),
        title_font=dict(color=TEXT_SECONDARY, size=12),
    ),
    yaxis=dict(
        gridcolor="rgba(11, 61, 145, 0.12)",
        linecolor=BORDER,
        zerolinecolor=BORDER,
        tickfont=dict(color=TEXT_MUTED, size=11),
        title_font=dict(color=TEXT_SECONDARY, size=12),
    ),
)

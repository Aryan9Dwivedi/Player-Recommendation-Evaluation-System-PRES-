# frontend/Dashboard/app.py – Chicago Fire Player Dashboard

import os
import sys
import traceback
from pathlib import Path

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import dash
import dash_bootstrap_components as dbc
from dash import dcc, html
from dash.dependencies import Input, Output

# ============================================
# PROFESSIONAL COLOR SYSTEM
# ============================================
BACKGROUND     = "#0a0e17"
CARD_BG        = "#1a1f2e"
CARD_HOVER     = "#1f2937"
TEXT_PRIMARY   = "#f9fafb"
TEXT_SECONDARY = "#d1d5db"
TEXT_MUTED     = "#9ca3af"
TEXT_SUBTLE    = "#6b7280"

ACCENT_PRIMARY   = "#3b82f6"
ACCENT_SECONDARY = "#10b981"
ACCENT_WARNING   = "#f59e0b"
ACCENT_DANGER    = "#ef4444"

BORDER_COLOR = "#1f2937"
GRID_COLOR   = "#2d3748"

# ============================================
# PLOTLY THEME
# ============================================
template = go.layout.Template()
template.layout.paper_bgcolor = BACKGROUND
template.layout.plot_bgcolor = CARD_BG
template.layout.font = dict(color=TEXT_PRIMARY, family="'Inter', sans-serif", size=13)
template.layout.xaxis = dict(
    gridcolor=GRID_COLOR,
    gridwidth=1,
    showgrid=True,
    zeroline=False,
    showline=True,
    linewidth=1,
    linecolor=GRID_COLOR,
    tickfont=dict(color=TEXT_MUTED, size=12)
)
template.layout.yaxis = dict(
    gridcolor=GRID_COLOR,
    gridwidth=1,
    showgrid=True,
    zeroline=False,
    showline=True,
    linewidth=1,
    linecolor=GRID_COLOR,
    tickfont=dict(color=TEXT_MUTED, size=12)
)
template.layout.colorway = [ACCENT_PRIMARY, ACCENT_SECONDARY, ACCENT_WARNING, ACCENT_DANGER]
template.layout.hovermode = "closest"
template.layout.hoverlabel = dict(
    bgcolor=CARD_HOVER,
    bordercolor=BORDER_COLOR,
    font_size=13,
    font_color=TEXT_PRIMARY,
    font_family="'Inter', sans-serif"
)

# ============================================
# LOAD DATA - ABSOLUTE PATH
# ============================================
# Get the absolute path to the data file
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_PATH = PROJECT_ROOT / "backend" / "data" / "raw" / "Chicago Fire Player Stats.xlsx"

print(f"🔍 Looking for data at: {DATA_PATH}")
print(f"📁 File exists: {DATA_PATH.exists()}")

if DATA_PATH.exists():
    try:
        df = pd.read_excel(str(DATA_PATH), engine="openpyxl")
        print(f"✅ Successfully loaded {len(df)} rows of data")
    except Exception as e:
        print(f"❌ Error reading Excel: {e}")
        df = pd.DataFrame()
else:
    print(f"❌ Data file not found!")
    print(f"Current working directory: {Path.cwd()}")
    df = pd.DataFrame()

# Ensure numeric columns exist
numeric_cols = [
    "MP", "Gls", "Ast", "Value", "G-PK", "npxG", "xAG",
    "PrgC", "PrgP", "PrgR", "Gls.1", "Ast.1", "xG.1", "xAG.1", "CrdY", "CrdR"
]
for col in numeric_cols:
    if col not in df.columns:
        df[col] = 0

df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0)

# CREATE PLAYER LIST
player_list = sorted(df["Player"].unique()) if "Player" in df.columns and len(df) > 0 else ["No Players"]
print(f"📋 Found {len(player_list)} players")

# ============================================
# CLEAN RED HEATMAP
# ============================================
def build_pitch_heatmap(player_name: str) -> go.Figure:
    """Clean red heatmap - just pitch and heat."""
    pitch_length = 105
    pitch_width = 68

    rng = np.random.RandomState(abs(hash(player_name)) % (2**32))

    x_bins = np.linspace(0, pitch_length, 50)
    y_bins = np.linspace(0, pitch_width, 32)
    xv, yv = np.meshgrid(x_bins, y_bins)
    z = np.zeros_like(xv, dtype=float)

    n_blobs = rng.randint(4, 7)
    for _ in range(n_blobs):
        cx = rng.uniform(15, pitch_length - 15)
        cy = rng.uniform(10, pitch_width - 10)
        sx = rng.uniform(10, 25)
        sy = rng.uniform(6, 18)
        amp = rng.uniform(0.7, 1.5)
        z += amp * np.exp(-(((xv - cx) ** 2) / (2 * sx ** 2) +
                            ((yv - cy) ** 2) / (2 * sy ** 2)))

    z -= z.min()
    if z.max() > 0:
        z /= z.max()

    heatmap = go.Heatmap(
        z=z,
        x=x_bins,
        y=y_bins,
        colorscale=[
            [0.0, "rgba(26, 31, 46, 0.2)"],
            [0.2, "rgba(239, 68, 68, 0.3)"],
            [0.4, "rgba(239, 68, 68, 0.5)"],
            [0.6, "rgba(220, 38, 38, 0.7)"],
            [0.8, "rgba(185, 28, 28, 0.85)"],
            [1.0, "rgba(153, 27, 27, 1.0)"]
        ],
        showscale=False,
        opacity=0.9,
        hovertemplate="Activity: %{z:.2f}<extra></extra>"
    )

    line_color = "rgba(255, 255, 255, 0.9)"
    line_width = 2.5
    
    shapes = []
    
    shapes.append(dict(
        type="rect",
        x0=0, y0=0, x1=pitch_length, y1=pitch_width,
        line=dict(color=line_color, width=line_width),
        fillcolor="rgba(0, 0, 0, 0)"
    ))
    
    shapes.append(dict(
        type="line",
        x0=pitch_length/2, y0=0, x1=pitch_length/2, y1=pitch_width,
        line=dict(color=line_color, width=line_width)
    ))
    
    center_x, center_y, r = pitch_length/2, pitch_width/2, 9.15
    shapes.append(dict(
        type="circle",
        x0=center_x - r, y0=center_y - r, x1=center_x + r, y1=center_y + r,
        line=dict(color=line_color, width=line_width),
        fillcolor="rgba(0, 0, 0, 0)"
    ))
    
    shapes.append(dict(
        type="circle",
        x0=center_x - 0.5, y0=center_y - 0.5, x1=center_x + 0.5, y1=center_y + 0.5,
        fillcolor=line_color,
        line=dict(color=line_color, width=0)
    ))
    
    box_depth, box_width = 16.5, 40.3
    y0_box = (pitch_width - box_width) / 2
    y1_box = y0_box + box_width
    
    shapes.append(dict(
        type="rect",
        x0=0, y0=y0_box, x1=box_depth, y1=y1_box,
        line=dict(color=line_color, width=line_width),
        fillcolor="rgba(0, 0, 0, 0)"
    ))
    
    shapes.append(dict(
        type="rect",
        x0=pitch_length - box_depth, y0=y0_box, x1=pitch_length, y1=y1_box,
        line=dict(color=line_color, width=line_width),
        fillcolor="rgba(0, 0, 0, 0)"
    ))
    
    goal_depth, goal_width = 5.5, 18.3
    y0_goal = (pitch_width - goal_width) / 2
    y1_goal = y0_goal + goal_width
    
    shapes.extend([
        dict(type="rect", x0=0, y0=y0_goal, x1=goal_depth, y1=y1_goal,
             line=dict(color=line_color, width=line_width), fillcolor="rgba(0, 0, 0, 0)"),
        dict(type="rect", x0=pitch_length - goal_depth, y0=y0_goal, x1=pitch_length, y1=y1_goal,
             line=dict(color=line_color, width=line_width), fillcolor="rgba(0, 0, 0, 0)")
    ])
    
    penalty_spot_x = 11
    shapes.extend([
        dict(type="circle", x0=penalty_spot_x - 0.4, y0=center_y - 0.4,
             x1=penalty_spot_x + 0.4, y1=center_y + 0.4,
             fillcolor=line_color, line=dict(color=line_color, width=0)),
        dict(type="circle", x0=pitch_length - penalty_spot_x - 0.4, y0=center_y - 0.4,
             x1=pitch_length - penalty_spot_x + 0.4, y1=center_y + 0.4,
             fillcolor=line_color, line=dict(color=line_color, width=0))
    ])

    fig = go.Figure(data=[heatmap])
    fig.update_layout(
        template=template,
        paper_bgcolor=CARD_BG,
        plot_bgcolor="#0d1117",
        margin=dict(t=10, l=10, r=10, b=10),
        xaxis=dict(
            showgrid=False, 
            zeroline=False, 
            showticklabels=False,
            range=[-2, pitch_length + 2]
        ),
        yaxis=dict(
            showgrid=False, 
            zeroline=False, 
            showticklabels=False,
            range=[-2, pitch_width + 2],
            scaleanchor="x", 
            scaleratio=1
        ),
        shapes=shapes,
        height=450
    )
    fig.update_yaxes(autorange="reversed")
    return fig

# ============================================
# DASH APP
# ============================================
GOOGLE_FONT = "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP, GOOGLE_FONT],
    assets_folder="assets",
    suppress_callback_exceptions=True
)
app.title = "Chicago Fire – Player Analytics"
server = app.server

# Enable CORS for iframe
@server.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response

# ============================================
# LAYOUT
# ============================================
app.layout = dbc.Container([

    # TOP BAR
    dbc.Row([
        dbc.Col([
            html.Div("Player Selector", style={
                "fontSize": "12px",
                "textTransform": "uppercase",
                "letterSpacing": "0.1em",
                "color": TEXT_MUTED,
                "marginBottom": "12px",
                "fontWeight": "600"
            }),
            dcc.Dropdown(
                id="player-dropdown",
                options=[{"label": p, "value": p} for p in player_list],
                value=player_list[0] if player_list else None,
                clearable=False,
                searchable=True,
                placeholder="Search for a player...",
                className="dash-dropdown"
            )
        ], width=12)
    ], className="mb-3 p-2"),

    # PLAYER HEADER
    dbc.Row([
        dbc.Col([
            html.Img(
                id="player-image",
                src="/assets/placeholder.png",
                style={
                    "maxHeight": "160px",
                    "maxWidth": "160px",
                    "borderRadius": "16px",
                    "objectFit": "cover",
                    "border": f"2px solid {BORDER_COLOR}",
                    "boxShadow": "0 8px 24px rgba(0, 0, 0, 0.4)"
                }
            )
        ], width=12, md=2, className="text-center text-md-start align-self-center"),

        dbc.Col([
            html.H1(id="player-name-header", className="mb-2"),
            html.Div(id="player-value-display", className="mb-3"),
            dbc.Row([
                dbc.Col(html.Div(id="meta-left"), md=6),
                dbc.Col(html.Div(id="meta-right"), md=6)
            ])
        ], width=12, md=10)
    ], className="mb-3 p-3 card"),

    # STAT CARDS
    dbc.Row(id="stat-cards-row", className="mb-3"),

    # RADAR + HEATMAP
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.H5("Performance Percentiles", style={"textAlign": "center"}),
                        html.Div("Key metrics compared to squad average", 
                                className="text-muted mb-3", 
                                style={"textAlign": "center"})
                    ]),
                    dcc.Graph(
                        id="progressive-radar-chart",
                        config={"displayModeBar": False},
                        style={"height": "450px"}
                    )
                ])
            ])
        ], width=12, lg=6),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.H5("Pitch Activity Heatmap", style={"textAlign": "center"}),
                        html.Div("High-intensity zones shown in red", 
                                className="text-muted mb-3", 
                                style={"textAlign": "center"})
                    ]),
                    dcc.Graph(
                        id="player-heatmap",
                        config={"displayModeBar": False},
                        style={"height": "450px"}
                    )
                ])
            ])
        ], width=12, lg=6)
    ], className="mb-4"),

    # COMPARISON CHARTS
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.H5("Attacking Output", style={"textAlign": "center"}),
                        html.Div("Per-90 goals and assists vs squad", 
                                className="text-muted mb-3", 
                                style={"textAlign": "center"})
                    ]),
                    dcc.Graph(
                        id="attacking-bar",
                        config={"displayModeBar": False},
                        style={"height": "380px"}
                    )
                ])
            ])
        ], width=12, lg=6),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.H5("Ball Progression", style={"textAlign": "center"}),
                        html.Div("Progressive actions vs squad average", 
                                className="text-muted mb-3", 
                                style={"textAlign": "center"})
                    ]),
                    dcc.Graph(
                        id="progression-bar",
                        config={"displayModeBar": False},
                        style={"height": "380px"}
                    )
                ])
            ])
        ], width=12, lg=6)
    ], className="mb-4")

], fluid=True, style={"backgroundColor": BACKGROUND, "minHeight": "100vh", "paddingBottom": "40px"})

# ============================================
# CALLBACK
# ============================================
@app.callback(
    [
        Output("player-name-header", "children"),
        Output("player-value-display", "children"),
        Output("player-image", "src"),
        Output("meta-left", "children"),
        Output("meta-right", "children"),
        Output("stat-cards-row", "children"),
        Output("progressive-radar-chart", "figure"),
        Output("player-heatmap", "figure"),
        Output("attacking-bar", "figure"),
        Output("progression-bar", "figure"),
    ],
    Input("player-dropdown", "value")
)
def update_dashboard(selected_player):
    if not selected_player or df.empty:
        empty_fig = go.Figure().update_layout(template=template)
        return ["No Player", "", "/assets/placeholder.png",
                "", "", [], empty_fig, empty_fig, empty_fig, empty_fig]

    try:
        player = df[df.Player == selected_player].iloc[0]

        name = player["Player"]
        value_str = f"Market Value: €{int(player['Value']):,}"
        img = player.get("Image_URL") or "/assets/placeholder.png"

        meta_left = html.Div([
            html.Div([html.Strong("Position: "), player.get("Position", "N/A")], style={"marginBottom": "6px"}),
            html.Div([html.Strong("Age: "), str(player.get("Age", "N/A"))], style={"marginBottom": "6px"}),
            html.Div([html.Strong("Footed: "), player.get("Footed", "N/A")], style={"marginBottom": "6px"}),
        ], style={"color": TEXT_MUTED, "fontSize": "14px"})

        meta_right = html.Div([
            html.Div([html.Strong("Appearances: "), str(player.get("Appearances", "N/A"))], style={"marginBottom": "6px"}),
            html.Div([html.Strong("Caps (NT): "), str(player.get("Caps", "N/A"))], style={"marginBottom": "6px"}),
            html.Div([html.Strong("Minutes: "), str(int(player.get("MP", 0)))], style={"marginBottom": "6px"}),
        ], style={"color": TEXT_MUTED, "fontSize": "14px"})

        def stat_card(title, val):
            return dbc.Col(
                dbc.Card([
                    dbc.CardBody([
                        html.Div(title, style={
                            "fontSize": "11px",
                            "textTransform": "uppercase",
                            "letterSpacing": "0.12em",
                            "color": TEXT_MUTED,
                            "marginBottom": "8px",
                            "fontWeight": "600"
                        }),
                        html.H4(str(val), style={
                            "fontSize": "36px",
                            "fontWeight": "800",
                            "color": ACCENT_PRIMARY,
                            "margin": "0"
                        })
                    ])
                ]),
                xs=12, sm=6, md=3
            )

        cards = [
            stat_card("Matches", int(player["MP"])),
            stat_card("Goals", int(player["Gls"])),
            stat_card("Assists", int(player["Ast"])),
            stat_card("Position", player["Position"])
        ]

        # RADAR CHART
        metrics = {
            "Goals/90": "Gls.1",
            "Assists/90": "Ast.1",
            "xG/90": "xG.1",
            "xAG/90": "xAG.1",
            "Prog Carries": "PrgC",
            "Prog Passes": "PrgP"
        }

        percentiles = {}
        for label, col in metrics.items():
            arr = df[col].astype(float)
            val = float(player[col])
            pct = (arr <= val).sum() / len(arr) * 100 if len(arr) > 0 else 50
            percentiles[label] = round(pct, 1)

        radar_vals = [percentiles[m] for m in metrics.keys()]
        labels = list(metrics.keys())

        radar_fig = go.Figure()
        radar_fig.add_trace(go.Scatterpolar(
            r=radar_vals + [radar_vals[0]],
            theta=labels + [labels[0]],
            fill="toself",
            fillcolor="rgba(59, 130, 246, 0.25)",
            line=dict(color=ACCENT_PRIMARY, width=4),
            marker=dict(size=10, color=ACCENT_PRIMARY, symbol="circle",
                       line=dict(color="white", width=2)),
            hovertemplate="<b>%{theta}</b><br>%{r:.1f}th percentile<extra></extra>",
            name="Player"
        ))

        radar_fig.update_layout(
            template=template,
            showlegend=False,
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    gridcolor=GRID_COLOR,
                    gridwidth=1.5,
                    tickfont=dict(color=TEXT_SUBTLE, size=11),
                    showticklabels=True,
                    tickvals=[20, 40, 60, 80, 100]
                ),
                angularaxis=dict(
                    tickfont=dict(color=TEXT_PRIMARY, size=12),
                    linecolor=GRID_COLOR,
                    gridcolor=GRID_COLOR,
                    gridwidth=1.5
                ),
                bgcolor="rgba(0, 0, 0, 0)"
            ),
            margin=dict(t=50, l=80, r=80, b=50),
            height=450
        )

        heatmap_fig = build_pitch_heatmap(selected_player)

        # BAR CHARTS
        atk_metrics = ["Gls.1", "Ast.1", "xG.1", "xAG.1"]
        atk_labels = ["Goals/90", "Assists/90", "xG/90", "xAG/90"]

        player_atk = [float(player[m]) for m in atk_metrics]
        squad_atk = [float(df[m].mean()) for m in atk_metrics]

        atk_fig = go.Figure()
        atk_fig.add_trace(go.Bar(
            x=atk_labels, y=player_atk,
            name="Player",
            marker_color=ACCENT_PRIMARY,
            marker_line_color="rgba(255, 255, 255, 0.1)",
            marker_line_width=1,
            hovertemplate="<b>Player</b><br>%{y:.2f}<extra></extra>",
            text=[f"{v:.2f}" for v in player_atk],
            textposition="outside",
            textfont=dict(size=11, color=TEXT_PRIMARY)
        ))
        atk_fig.add_trace(go.Bar(
            x=atk_labels, y=squad_atk,
            name="Squad Avg",
            marker_color=ACCENT_WARNING,
            marker_line_color="rgba(255, 255, 255, 0.1)",
            marker_line_width=1,
            hovertemplate="<b>Squad</b><br>%{y:.2f}<extra></extra>",
            text=[f"{v:.2f}" for v in squad_atk],
            textposition="outside",
            textfont=dict(size=11, color=TEXT_MUTED)
        ))
        
        atk_fig.update_layout(
            template=template,
            barmode="group",
            margin=dict(t=40, l=50, r=30, b=70),
            height=380,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.0,
                xanchor="right",
                x=1,
                font=dict(size=12),
                bgcolor="rgba(0, 0, 0, 0)"
            ),
            bargap=0.15,
            bargroupgap=0.1,
            yaxis=dict(title="Value per 90 minutes")
        )

        prog_metrics = ["PrgC", "PrgP", "PrgR"]
        prog_labels = ["Prog Carries", "Prog Passes", "Prog Receives"]

        player_prog = [float(player[m]) for m in prog_metrics]
        squad_prog = [float(df[m].mean()) for m in prog_metrics]

        prog_fig = go.Figure()
        prog_fig.add_trace(go.Bar(
            x=prog_labels, y=player_prog,
            name="Player",
            marker_color=ACCENT_SECONDARY,
            marker_line_color="rgba(255, 255, 255, 0.1)",
            marker_line_width=1,
            hovertemplate="<b>Player</b><br>%{y:.2f}<extra></extra>",
            text=[f"{v:.1f}" for v in player_prog],
            textposition="outside",
            textfont=dict(size=11, color=TEXT_PRIMARY)
        ))
        prog_fig.add_trace(go.Bar(
            x=prog_labels, y=squad_prog,
            name="Squad Avg",
            marker_color="#6b7280",
            marker_line_color="rgba(255, 255, 255, 0.1)",
            marker_line_width=1,
            hovertemplate="<b>Squad</b><br>%{y:.2f}<extra></extra>",
            text=[f"{v:.1f}" for v in squad_prog],
            textposition="outside",
            textfont=dict(size=11, color=TEXT_MUTED)
        ))
        
        prog_fig.update_layout(
            template=template,
            barmode="group",
            margin=dict(t=40, l=50, r=30, b=70),
            height=380,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.0,
                xanchor="right",
                x=1,
                font=dict(size=12),
                bgcolor="rgba(0, 0, 0, 0)"
            ),
            bargap=0.15,
            bargroupgap=0.1,
            yaxis=dict(title="Total progressive actions")
        )

        return (
            name,
            value_str,
            img,
            meta_left,
            meta_right,
            cards,
            radar_fig,
            heatmap_fig,
            atk_fig,
            prog_fig
        )

    except Exception as e:
        print(f"ERROR: {e}")
        print(traceback.format_exc())
        empty_fig = go.Figure().update_layout(template=template)
        return ["Error Loading Player", "", "/assets/placeholder.png",
                "", "", [], empty_fig, empty_fig, empty_fig, empty_fig]


if __name__ == "__main__":
    print("🚀 Starting dashboard server...")
    app.run(debug=True, port=8051)
import plotly.graph_objects as go

from core.analytics import batting, bowling

COLORS = ("#57e5b2", "#68aaff", "#f6bc66", "#bd99fc")


def comparison(match, metric):
    bat = metric in {"Runs", "Team %"}
    groups = []
    for i, inn in enumerate(match.innings):
        for row in batting(inn) if bat else bowling(inn):
            if row[metric] is not None and (row[metric] > 0 or metric == "Economy"):
                groups.append((row[metric], row["Batter" if bat else "Bowler"], i))
    if not groups:
        return None
    top = sorted(groups, key=lambda p: p[0], reverse=metric != "Economy")[:6][::-1]
    ids = [str(n) for n in range(len(top))]
    fig = go.Figure(
        go.Bar(
            x=[p[0] for p in top],
            y=ids,
            orientation="h",
            text=[str(p[0]) for p in top],
            textposition="outside",
            cliponaxis=False,
            marker_color=[COLORS[p[2] % 4] for p in top],
            customdata=[f"{p[1]} · Innings {p[2] + 1}" for p in top],
            hovertemplate="%{customdata} · %{x} " + metric.lower() + "<extra></extra>",
        )
    )
    fig.update_layout(
        height=240,
        margin=dict(l=0, r=30, t=5, b=5),
        bargap=0.40,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#d9e6fa", size=13),
        xaxis=dict(visible=False, range=[0, max(1, max(p[0] for p in top)) * 1.15]),
        yaxis=dict(
            type="category",
            tickmode="array",
            tickvals=ids,
            ticktext=[p[1] + "  " for p in top],
            automargin=True,
            showgrid=False,
        ),
    )
    return fig

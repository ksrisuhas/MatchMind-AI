"""Streamlit entry point. Launch from the repository root."""

import importlib.util
import logging
from html import escape

import streamlit as st
from pydantic import ValidationError

from api.cricbuzz_client import CricbuzzClient, DataError
from config.agents_config import OBJECTIVES, ROLES
from config.settings import ROOT, Settings
from core.analytics import balls, batting, bowling, display, rate, score
from core.matchmind_engine import MatchMindEngine
from orchestrator.execution import model_ready
from services.demo_service import samples
from services.report_service import markdown
from ui.charts import COLORS, comparison

st.set_page_config(page_title="MatchMind AI · Cricket analytics", layout="wide", page_icon="🏏")
st.html("<style>" + (ROOT / "ui/styles.css").read_text() + "</style>")


def selector(settings):
    with st.sidebar:
        st.html('<div class="brand"><span class="mark">▮▮▮</span>MatchMind <em>AI</em></div>')
        modes = {"demo": "Demo", "local": "Local AI", "live": "Live AI"}
        mode = st.selectbox(
            "Workspace", list(modes), index=list(modes).index(settings.mode), format_func=modes.get
        )
        settings.mode = mode
        if mode == "live":
            category = st.selectbox("Match category", ["recent", "live", "upcoming"])
            if st.button("Refresh matches"):
                st.session_state.pop("matches", None)
                st.session_state.pop("live_card", None)
                st.session_state.pop("analysis", None)
            client = CricbuzzClient(settings)
            cache = st.session_state.setdefault("matches", {})
            if category not in cache:
                cache[category] = client.matches(category)
            options = cache[category]
            if not options:
                st.info("No matches in this category.")
                st.stop()
            mid = st.selectbox("Fixture", list(options), format_func=options.get)
            if category == "upcoming":
                st.info("Analysis opens once a scorecard is available.")
                st.stop()
            if st.session_state.get("live_card", (None,))[0] != mid:
                st.session_state.live_card = (mid, client.match(mid))
            match = st.session_state.live_card[1]
        else:
            fixtures = samples()
            mid = st.selectbox(
                "Fixture",
                list(fixtures),
                format_func=lambda i: " vs ".join(team.split()[-1] for team in fixtures[i].teams),
            )
            match = fixtures[mid]
        st.divider()
        st.subheader("Analysis")
        objectives = list(OBJECTIVES) + (["Custom"] if mode != "demo" else [])
        objective = st.selectbox("Focus", objectives)
        question = st.text_area("Question", max_chars=400) if objective == "Custom" else ""
        if objective in OBJECTIVES:
            st.caption(" · ".join(OBJECTIVES[objective]))
        ready = mode == "demo" or importlib.util.find_spec("crewai") is not None
        if not ready:
            st.warning("Install requirements-ai.txt and run Ollama to use this mode.")
        if ready and mode != "demo":
            ready = model_ready(settings)
            if not ready:
                st.warning("Ollama or the selected model is unavailable.")
                st.button("Recheck model")
            else:
                st.caption("Ollama model available")
        run = st.button(
            "Analyze match",
            type="primary",
            width="stretch",
            disabled=not match.innings
            or not ready
            or (objective == "Custom" and not question.strip()),
        )
        st.divider()
        if mode == "demo":
            st.caption(
                "Synthetic fixtures and simulated advice. Statistics are calculated from the scorecard."
            )
        else:
            st.caption(
                ("Cricbuzz data" if mode == "live" else "Synthetic fixture")
                + " · "
                + settings.ollama_model
            )
        with st.expander("System details"):
            st.write("Scorecard → Python analytics → specialists → report")
            for role, description in ROLES.items():
                st.caption(f"{role} · {description}")
            st.caption(
                f"Worker limit {settings.max_workers} · timeout {settings.agent_timeout_seconds}s"
            )
    return match, objective, question, run


def overview(match):
    st.html(
        '<div class="kicker">'
        + escape(match.series)
        + " &nbsp; / &nbsp; "
        + escape(match.format)
        + "</div>"
    )
    st.title(" vs ".join(match.teams))
    st.caption(f"{match.venue}   ·   {match.date}   ·   {match.status}")
    for start in range(0, len(match.innings), 2):
        for index, (col, inn) in enumerate(
            zip(st.columns(2), match.innings[start : start + 2], strict=False), start
        ):
            rr = rate(inn.runs, balls(inn.overs), 6)
            team = inn.team or f"Innings {index + 1}"
            col.html(
                f'<div class="score" style="--accent:{COLORS[index % 4]}"><small>{escape(team)}</small>'
                f"<b>{score(inn)}</b><span>{display(inn.overs)} overs &nbsp; · &nbsp; Run rate {display(rr)}</span></div>"
            )


def metrics(match):
    for col, metric in zip(st.columns(2), ["Runs", "Wickets"], strict=True):
        with col.container(border=True):
            st.subheader("Leading batters" if metric == "Runs" else "Leading bowlers")
            if metric == "Runs":
                metric = (
                    st.radio(
                        "Batting metric",
                        ["Runs", "Team %"],
                        horizontal=True,
                        label_visibility="collapsed",
                    )
                    or "Runs"
                )
            else:
                metric = (
                    st.radio(
                        "Bowling metric",
                        ["Wickets", "Economy"],
                        horizontal=True,
                        label_visibility="collapsed",
                    )
                    or "Wickets"
                )
            st.caption(
                "Colors show the innings in which each player "
                + ("batted." if metric in {"Runs", "Team %"} else "bowled.")
            )
            fig = comparison(match, metric)
            if fig is not None:
                st.plotly_chart(fig, theme=None, config={"displayModeBar": False})
            else:
                st.info(f"No {metric.lower()} recorded.")


def scorecard(match):
    for i, inn in enumerate(match.innings, 1):
        st.subheader(f"{i} · {inn.team or 'Innings'}   {score(inn)}")
        for title, rows in [("Batting", batting(inn)), ("Bowling", bowling(inn))]:
            if rows:
                st.caption(title)
                st.dataframe(rows, hide_index=True, width="stretch")
        if inn.extras:
            st.caption(
                "Extras · " + ", ".join(f"{key} {value}" for key, value in inn.extras.items())
            )


def results(report):
    if not report:
        st.info("Choose a focus in the sidebar and select Analyze match.")
        return
    st.subheader("Match report")
    st.caption(f"{report.plan_note} · {report.status.capitalize()} · {report.objective}")
    if report.status != "complete":
        st.warning("Some analysis is unavailable. Review the individual results below.")
    if report.mode == "demo":
        st.info("Simulated analysis using synthetic match data.")
    for row in reversed(report.results):
        with st.expander(
            f"{row.agent}   ·   {row.status}   ·   {row.seconds:.2f}s",
            expanded=row.agent == "Report",
        ):
            if row.insight:
                st.write(row.insight.advice)
                for key in row.insight.references:
                    st.caption(f"{key}   {report.facts[key]}")
            else:
                st.warning(row.note)
    st.caption("A single scorecard cannot establish fitness, availability or long-term form.")
    left, right = st.columns(2)
    prefix = f"matchmind-{report.match.match_id}"
    left.download_button(
        "Download Markdown", markdown(report), prefix + ".md", "text/markdown", on_click="ignore"
    )
    right.download_button(
        "Download JSON",
        report.model_dump_json(indent=2),
        prefix + ".json",
        "application/json",
        on_click="ignore",
    )


def main():
    try:
        settings = Settings.load()
        logging.basicConfig(level=settings.log_level)
        match, objective, question, run = selector(settings)
    except ValidationError:
        st.error("Invalid environment settings. Compare .env with .env.example.")
        return
    except (DataError, ValueError) as exc:
        st.error(str(exc))
        return
    overview(match)
    if not match.innings:
        st.info("No innings available yet.")
        return
    key = (settings.mode, match.model_dump_json(), objective, question)
    if run:
        bar = st.progress(0, text="Preparing analysis…")

        def progress(row, n, total):
            bar.progress(n / total, text=f"{row.agent} · {row.status}")

        report = MatchMindEngine(settings).analyze(match, objective, question, progress)
        st.session_state.analysis = (key, report)
        bar.empty()
    previous, report = st.session_state.get("analysis", (None, None))
    if previous != key:
        report = None
    if report:
        st.caption("Analysis available in Match report · " + report.status)
    charts, table, analysis = st.tabs(["Overview", "Scorecard", "Match report"])
    with charts:
        metrics(match)
    with table:
        scorecard(match)
    with analysis:
        results(report)


if __name__ == "__main__":
    main()

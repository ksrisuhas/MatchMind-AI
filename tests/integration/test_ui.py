from streamlit.testing.v1 import AppTest


def test_demo_journey(monkeypatch):
    monkeypatch.setenv("APP_MODE", "demo")
    app = AppTest.from_file("ui/app.py", default_timeout=15).run()
    assert not app.exception and len(app.dataframe) == 4
    app.button[0].click().run()
    assert not app.exception and len(app.get("download_button")) == 2
    app.run()
    assert len(app.get("download_button")) == 2
    app.selectbox[2].select("Batting").run()
    assert not app.get("download_button")
    app.button[0].click().run()
    assert len(app.expander) == 4
    app.selectbox[1].select(102).run()
    assert not app.exception and "Valley Foxes" in app.title[0].value
    assert not app.get("download_button")

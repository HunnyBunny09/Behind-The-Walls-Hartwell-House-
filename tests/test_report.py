"""The cost report runs against a stand-in model: no OpenAI calls, no cost."""
import re
from types import SimpleNamespace

from mystery import llm, report, rules, settings
from mystery.meter import meter


class FakeModel:
    def invoke(self, messages):
        system = messages[0][1]
        answer = re.search(r"it is: (\w+)", system).group(1)
        return SimpleNamespace(content=f"{answer.capitalize()}, dear.", usage_metadata={"input_tokens": 200, "output_tokens": 20})


def test_report_counts_calls_and_cost(dbfile, monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "get_llm", lambda: FakeModel())
    monkeypatch.setattr(settings, "openai_settings", lambda: {"api_key": "test", "model": "stand-in"})
    monkeypatch.setattr(settings, "prices", lambda: {"input": 0.15, "output": 0.6})
    for q in report.QUESTIONS:  # every scripted question must be understood and must not name an object
        assert rules.answer_question("doll", q).counted and not rules.names_an_object(q)
    meter.calls.clear()
    md = report.main(["--runs", "3", "--yes"], out_dir=tmp_path)
    text = md.read_text()
    assert "Model calls: 18.0" in text and "(3 solved)" in text
    # 18 calls x (200 x 0.15 + 20 x 0.6) / 1e6 = $0.00076 per game
    assert "$0.00076" in text
    assert (tmp_path / md.name.replace(".md", ".csv")).exists()

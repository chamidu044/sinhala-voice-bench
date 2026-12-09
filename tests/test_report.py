from svbench import report
from svbench.results import ResultWriter


def test_report_builds_tables_from_results(tmp_path):
    with ResultWriter("stt", tmp_path) as w:
        for i in range(10):
            w.write(
                service_id="svc-a",
                provider="x",
                mode="stream",
                clip_id=f"c{i}",
                lane="mixed",
                split="public",
                audio="16k",
                reference="මගේ order එක",
                hypothesis="මගේ ඕඩර් එක",
                finalisation_ms=300 + i,
            )
    with ResultWriter("e2e", tmp_path) as w:
        w.write(pipeline_id="p1", kind="greeting", audio="16k", greeting_latency_ms=900)
        for i in range(10):
            w.write(
                pipeline_id="p1",
                kind="turn",
                audio="16k",
                clip_id=f"c{i}",
                lane="si",
                split="public",
                response_latency_ms=1000 + 10 * i,
            )
    md = report.build(str(tmp_path), lexicon_path="data/lexicon/code_mixed.tsv", readme=None)
    assert "Code-mixed" in md and "svc-a" in md
    assert "33.3" in md  # plain WER: 1 of 3 words differs by script
    assert "| 0.0 |" in md  # mixed error rate forgives the script choice
    assert "1045" in md  # p50 latency
    assert (tmp_path / "leaderboard.csv").exists()


def test_report_with_no_results(tmp_path):
    assert "No results yet" in report.build(str(tmp_path), readme=None)

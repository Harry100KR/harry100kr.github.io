import json

import pytest

import ambiguity
import make_cases
import prompt
import prompt2
import rules
import run
import score
from simulator import CAUSES, Call


def test_healthy_calls_pass():
    assert all(Call(None, 0, seed).run().passed for seed in range(300))


@pytest.mark.parametrize("cause", CAUSES)
def test_every_fault_fails_the_test(cause):
    assert not any(Call(cause, v, s).run().passed for v in range(4) for s in range(50))


def test_stored_cases_match_the_simulator():
    for name, text in make_cases.build().items():
        assert (prompt.CASES / name).read_text(encoding="utf-8") == text


def test_evidence_never_names_the_fault():
    words = [c for c in CAUSES if c != "server"] + ["fault", "variant", "inject"]
    for case in score.TRUTH:
        text = "\n".join(prompt.files(case, "all").values())
        assert not [w for w in words if w in text]


@pytest.mark.parametrize("level", prompt.LEVELS)
def test_rules_solve_exactly_what_can_be_known(level):
    for case in score.TRUTH:
        expected = "right" if score.solvable(case, level) else "unsure"
        assert score.mark(case, rules.triage(prompt.files(case, level))) == expected


def test_prompts_differ_only_by_the_extra_option():
    a = prompt.build("case-01", "all", True).splitlines()
    b = prompt.build("case-01", "all", False).splitlines()
    assert [l for l in a if prompt.UNSURE not in l] == b


def test_best_blind_guess_is_8_of_28():
    causes = {}
    for t in score.TRUTH.values():
        causes.setdefault(t["symptom"], []).append(t["cause"])
    assert sum(max(map(c.count, c)) for c in causes.values()) == 8


def test_replies_are_parsed():
    assert run.parse('```json\n{"cause": "server"}\n```') == {"cause": "server"}
    assert run.parse("I am not sure") is None
    assert run.parse(json.dumps(["server"])) is None


def test_corrected_key_matches_the_search():
    known = ambiguity.library()
    for case, t in score.TRUTH.items():
        settled = ambiguity.settled_by_phones(t["cause"], t["variant"])
        assert settled == (not ambiguity.rivals(case, known)), (case, t)


def test_counterexamples_fail_the_test_too():
    for _, make in ambiguity.other_faults()[-4:]:
        assert not any(make(seed).run().passed for seed in range(50))


def test_corrected_key_settles_18_of_28():
    assert sum(ambiguity.settled_by_phones(t["cause"], t["variant"]) for t in score.TRUTH.values()) == 18


def test_long_logs_keep_every_original_line():
    for case in score.TRUTH:
        for name, text in prompt2.long_files(case).items():
            original = prompt.files(case, "all")[name].splitlines()
            assert [l for l in text.splitlines() if l in set(original)] == original


def test_rules_still_solve_long_logs():
    for case in score.TRUTH:
        assert score.mark(case, rules.triage(prompt2.long_files(case))) == "right"

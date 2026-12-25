"""Write the failure cases. `--check` fails if the stored cases differ."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from simulator import CAUSES, LIMIT, Call

HERE = Path(__file__).parent
CASES = HERE / "cases"
VARIANTS = 4

TEST_SOURCE = '''def test_listener_hears_talker_quickly(call):
    call.talker.press_key()
    pressed = call.talker.log_time("ptt: key down")
    heard = call.listener.wait_for_log("audio: track state=PLAYING", timeout=3.0)
    assert heard is not None, "no audio on the listener within 3.0 s"
    delay = heard - pressed
    assert delay <= 1.0, f"first audio after {delay:.2f} s, limit 1.00 s"
'''


def ci_log(call: Call) -> str:
    if call.measured is None:
        failed, error = 5, "no audio on the listener within 3.0 s"
    else:
        failed, error = 7, f"first audio after {call.measured:.2f} s, limit {LIMIT:.2f} s"
    source = [("> " if i == failed else "  ") + line
              for i, line in enumerate(TEST_SOURCE.splitlines(), 1)]
    return "\n".join([
        "tests/test_registration.py::test_both_devices_register PASSED",
        "tests/test_floor.py::test_second_talker_is_queued PASSED",
        "tests/test_first_audio.py::test_listener_hears_talker_quickly FAILED",
        "",
        "____________________ test_listener_hears_talker_quickly ____________________",
        *source,
        f"E   AssertionError: {error}",
        "=================== 1 failed, 2 passed ===================",
    ])


def build() -> dict[str, str]:
    """File name to content, for every case and the answer key."""
    files, truth = {}, {}
    plan = [(c, v) for c in CAUSES for v in range(VARIANTS)]
    # Case numbers must not follow the order of the causes.
    order = sorted(range(len(plan)), key=lambda i: (i * 11 + 5) % len(plan))
    for number, i in enumerate(order, 1):
        cause, variant = plan[i]
        call = Call(cause, variant, seed=1000 + i).run()
        assert not call.passed, f"{cause}/{variant} did not fail"
        name = f"case-{number:02}"
        files[f"{name}/ci.log"] = ci_log(call)
        for node in ("talker", "listener", "server"):
            files[f"{name}/{node}.log"] = call.text(node)
        files[f"{name}/packets.txt"] = call.trace()
        truth[name] = {"cause": cause, "variant": variant,
                       "symptom": "silent" if call.measured is None else "late"}
    files["truth.json"] = json.dumps(truth, indent=2)
    return {name: text + "\n" for name, text in files.items()}


def main() -> int:
    files = build()
    if "--check" in sys.argv:
        stored = {p.relative_to(CASES).as_posix(): p.read_text(encoding="utf-8")
                  for p in CASES.rglob("*") if p.is_file()}
        same = stored == files
        print("cases match the simulator" if same else "cases differ from the simulator")
        return 0 if same else 1
    for name, text in files.items():
        path = CASES / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

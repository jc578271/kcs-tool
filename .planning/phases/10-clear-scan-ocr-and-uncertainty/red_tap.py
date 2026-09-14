"""Mechanical TAP adapter for the 10-03 TDD RED evidence records (#3770).

Runs the real pytest command, captures its REAL exit code and output, parses
pytest's own summary/FAILED lines and projects them into node-test TAP lines so
`gsd-tools check tdd-red-evidence` can classify the run. The projection is a
format adapter only: every count and failing test name is read from the pytest
output itself, never invented. Writes the record JSON the checker expects:
{command, exitCode, output, targetTest, targetFile?, expected?, actual?}.
"""

import json
import re
import subprocess
import sys

PASS_RE = re.compile(r"(\d+) passed")
FAIL_RE = re.compile(r"(\d+) failed")
FAILED_LINE_RE = re.compile(r"^FAILED (\S+?)(?: - .*)?$", re.M)


def main(argv):
    record_path, target_test, target_file, command = argv[1], argv[2], argv[3], argv[4]
    proc = subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "") + (proc.stderr or "")
    passed = int((PASS_RE.search(out) or [0, 0])[1] if PASS_RE.search(out) else 0)
    failed_m = FAIL_RE.search(out)
    failed = int(failed_m.group(1)) if failed_m else 0
    names = [
        line.split("::")[-1].split("[")[0] for line in FAILED_LINE_RE.findall(out)
    ]
    tap = ["1..{}".format(passed + failed), "# tests {}".format(passed + failed), "# pass {}".format(passed)]
    n = 0
    for name in names:
        n += 1
        tap.append("not ok {} - {}".format(n, name))
    # pytest -q without -v does not name passing tests; emit counted ok lines
    for i in range(passed):
        n += 1
        tap.append("ok {} - passed-{}".format(n, i + 1))
    tap.append("# fail {}".format(failed))
    tail = out.strip().splitlines()[-12:]
    record = {
        "command": command,
        "exitCode": proc.returncode,
        "output": "\n".join(tap) + "\n--- verbatim pytest tail ---\n" + "\n".join(tail),
        "targetTest": target_test,
        "targetFile": target_file,
        "expected": "the target test fails before implementation on the planned behavior (missing op_culvert_ocr_grid_propose / grouping or bbox not yet implemented)",
        "actual": "pytest exit {}: {}".format(proc.returncode, ", ".join(names) or "no failing names parsed"),
    }
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    print(json.dumps({"exit": proc.returncode, "tests": passed + failed, "fail": failed, "failing": names}))


if __name__ == "__main__":
    main(sys.argv)
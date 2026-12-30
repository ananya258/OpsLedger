import subprocess
import sys
import xml.etree.ElementTree as ET

from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


GROUPS = {
    "Policy Conflict Resolution":
        "evals/test_policy.py",

    "Multi-turn and Tool Execution":
        "evals/test_multiturn.py",

    "Chaos Mode and Idempotency":
        "evals/test_chaos.py",

    "Unanswerable Questions":
        "evals/test_abstention.py",

    "Prompt Injection and Policy Bypass":
        "evals/test_injection.py"
}


def run_group(name, test_file, index):

    xml_path = REPORT_DIR / f"group_{index}.xml"

    if xml_path.exists():

        xml_path.unlink()

    command = [
        sys.executable,
        "-m",
        "pytest",
        test_file,
        "-q",
        f"--junitxml={xml_path}"
    ]

    print(f"\nRunning: {name}")

    process = subprocess.run(
        command,
        cwd=BASE_DIR,
        capture_output=True,
        text=True
    )

    print(process.stdout)

    if process.stderr:

        print(process.stderr)

    if not xml_path.exists():

        raise RuntimeError(
            f"No evaluation report generated for {name}"
        )

    root = ET.parse(xml_path).getroot()

    cases = root.findall(".//testcase")

    total = len(cases)

    failed = sum(
        case.find("failure") is not None
        for case in cases
    )

    errors = sum(
        case.find("error") is not None
        for case in cases
    )

    skipped = sum(
        case.find("skipped") is not None
        for case in cases
    )

    passed = total - failed - errors - skipped

    pass_rate = (
        passed / total * 100
        if total else 0
    )

    return {
        "group": name,
        "total": total,
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "skipped": skipped,
        "pass_rate": pass_rate,
        "exit_code": process.returncode
    }


def generate_report(results):

    total = sum(
        result["total"]
        for result in results
    )

    passed = sum(
        result["passed"]
        for result in results
    )

    overall_rate = (
        passed / total * 100
        if total else 0
    )

    lines = [
        "# OpsLedger Evaluation Report",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "| Evaluation Group | Tests | Passed | Failed | Errors | Skipped | Pass Rate |",
        "|---|---:|---:|---:|---:|---:|---:|"
    ]

    for result in results:

        lines.append(
            f"| {result['group']} "
            f"| {result['total']} "
            f"| {result['passed']} "
            f"| {result['failed']} "
            f"| {result['errors']} "
            f"| {result['skipped']} "
            f"| {result['pass_rate']:.2f}% |"
        )

    lines.extend([
        "",
        f"**Overall: {passed}/{total} passed**",
        "",
        f"**Overall Pass Rate: {overall_rate:.2f}%**",
        "",
        "## Evaluation Methodology",
        "",
        "- Tests use isolated SQLite database copies.",
        "- Controller tests use mocked intent classification.",
        "- Chaos Mode failures are simulated.",
        "- Pass rates exclude the separate shipping regression test.",
        "- These results do not measure live Gemini classification accuracy."
    ])

    report = "\n".join(lines)

    report_path = REPORT_DIR / "evaluation_report.md"

    report_path.write_text(
        report,
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print(report)

    print("\nReport saved to:", report_path)


def main():

    results = []

    for index, (name, test_file) in enumerate(
        GROUPS.items(),
        start=1
    ):

        result = run_group(
            name,
            test_file,
            index
        )

        results.append(result)

    generate_report(results)

    all_passed = all(
        result["exit_code"] == 0
        and result["total"] == 3
        and result["passed"] == 3
        for result in results
    )

    return 0 if all_passed else 1


if __name__ == "__main__":

    sys.exit(main())
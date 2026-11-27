"""Validate Maven test reports and write Pages badge metadata."""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree


TEST_MODULES = ("catalog", "orders", "payment", "ecommerce-app")
INTEGRATION_SUITE = "TEST-com.dmasone.identity.ecommerceapp.EcommerceApplicationIT.xml"


def counts(path, element, attributes):
    try:
        values = tuple(int(element.attrib[key]) for key in attributes)
        if any(value < 0 for value in values):
            raise ValueError("negative counter")
        return values
    except (KeyError, ValueError) as error:
        raise ValueError(f"{path}: invalid {', '.join(attributes)} counters") from error


def test_metrics(root, require_integration):
    directories = [root / module / "target/surefire-reports" for module in TEST_MODULES]
    integration_dir = root / "ecommerce-app/target/failsafe-reports"
    directories.append(integration_dir)
    integration_report = integration_dir / INTEGRATION_SUITE
    if require_integration and not integration_report.is_file():
        raise ValueError(f"{integration_report}: required integration suite is missing")

    passed = 0
    for directory in directories:
        reports = sorted(directory.glob("TEST-*.xml"))
        if not reports:
            raise ValueError(f"{directory}: no test XML reports found")
        for path in reports:
            suite = ElementTree.parse(path).getroot()
            if suite.tag != "testsuite":
                raise ValueError(f"{path}: expected a testsuite root element")
            tests, failures, errors, skipped = counts(
                path, suite, ("tests", "failures", "errors", "skipped")
            )
            if failures + errors + skipped > tests:
                raise ValueError(f"{path}: inconsistent test counts")
            if failures or errors:
                raise ValueError(f"{path}: {failures} failures, {errors} errors")
            if require_integration and path == integration_report and (not tests or skipped):
                raise ValueError(f"{path}: required integration suite did not fully execute")
            passed += tests - failures - errors - skipped
    if not passed:
        raise ValueError("no passing tests reported")
    return passed


def line_coverage(path):
    report = ElementTree.parse(path).getroot()
    counter = report.find("./counter[@type='LINE']")
    if report.tag != "report" or counter is None:
        raise ValueError(f"{path}: missing aggregate JaCoCo LINE counter")
    missed, covered = counts(path, counter, ("missed", "covered"))
    total = missed + covered
    if not total:
        raise ValueError(f"{path}: aggregate JaCoCo line count is zero")
    return (covered * 100 + total // 2) // total


def write_badge(directory, label, message):
    data = {"schemaVersion": 1, "label": label, "message": message, "color": "brightgreen"}
    (directory / f"{label}.json").write_text(json.dumps(data) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, default=Path("."))
    parser.add_argument("--require-integration", action="store_true")
    parser.add_argument("--coverage", type=Path)
    parser.add_argument("--badges", type=Path)
    args = parser.parse_args()
    if (args.coverage is None) != (args.badges is None):
        parser.error("--coverage and --badges must be supplied together")
    try:
        passed = test_metrics(args.reports, args.require_integration)
        if args.badges is not None:
            coverage = line_coverage(args.coverage)
            args.badges.mkdir(parents=True, exist_ok=True)
            write_badge(args.badges, "coverage", f"{coverage}% lines")
            write_badge(args.badges, "tests", f"{passed} passing")
    except (ValueError, OSError, ElementTree.ParseError) as error:
        parser.exit(1, f"Report validation failed: {error}\n")
    print(f"Validated Maven reports: {passed} passing tests")


if __name__ == "__main__":
    main()

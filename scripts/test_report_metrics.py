import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from report_metrics import INTEGRATION_SUITE, TEST_MODULES, line_coverage, test_metrics


class ReportMetricsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for module in TEST_MODULES:
            path = self.root / module / "target/surefire-reports/TEST-unit.xml"
            path.parent.mkdir(parents=True)
            self.write_suite(path)
        self.integration = self.root / "ecommerce-app/target/failsafe-reports" / INTEGRATION_SUITE
        self.integration.parent.mkdir(parents=True)
        self.write_suite(self.integration)

    def write_suite(self, path, skipped=0, failures=0, errors=0):
        path.write_text(
            f'<testsuite tests="2" failures="{failures}" errors="{errors}" skipped="{skipped}"/>',
            encoding="utf-8",
        )

    def test_successful_reports(self):
        self.assertEqual(test_metrics(self.root, True), 10)

    def test_skips_are_excluded_and_ci_requires_the_integration_suite(self):
        for skipped in (1, 2):
            with self.subTest(skipped=skipped):
                self.write_suite(self.integration, skipped=skipped)
                self.assertEqual(test_metrics(self.root, False), 10 - skipped)
                with self.assertRaisesRegex(ValueError, "did not fully execute"):
                    test_metrics(self.root, True)

    def test_failed_and_errored_reports_are_rejected(self):
        for counts in ({"failures": 1}, {"errors": 1}):
            with self.subTest(counts=counts):
                self.write_suite(self.integration, **counts)
                with self.assertRaisesRegex(ValueError, "failures, .* errors"):
                    test_metrics(self.root, False)

    def test_missing_and_malformed_reports_are_rejected(self):
        self.integration.unlink()
        with self.assertRaisesRegex(ValueError, "required integration suite is missing"):
            test_metrics(self.root, True)
        self.integration.write_text("<testsuite", encoding="utf-8")
        with self.assertRaises(ElementTree.ParseError):
            test_metrics(self.root, False)
        self.integration.write_text('<testsuite tests="2"/>', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid .* counters"):
            test_metrics(self.root, False)

    def test_coverage_uses_only_the_root_counter(self):
        coverage = self.root / "jacoco.xml"
        coverage.write_text(
            '<report><group><counter type="LINE" missed="1" covered="0"/></group>'
            '<counter type="LINE" covered="11" missed="1"/></report>',
            encoding="utf-8",
        )
        self.assertEqual(line_coverage(coverage), 92)

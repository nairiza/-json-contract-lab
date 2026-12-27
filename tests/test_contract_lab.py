"""Suite de pruebas unitarias y de integracion para json-contract-lab."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from json_contract_lab.cli import main as cli_main
from json_contract_lab.engine import AuditEngine
from json_contract_lab.errors import EmptyInputError, InvalidFilePathError, MalformedJsonError
from json_contract_lab.hasher import sha256_file, sha256_text
from json_contract_lab.inference import detect_json_type, infer_contract
from json_contract_lab.loader import load_json_file
from json_contract_lab.reporters import render_html_report
from json_contract_lab.type_checker import matches_expected_type

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


class TestContractLab(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = AuditEngine()

    def test_sha256_consistency_and_file_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "data.json"
            content = '{"ok": true}'
            sample.write_text(content, encoding="utf-8")
            self.assertEqual(sha256_file(sample), sha256_text(content))
            self.assertEqual(len(sha256_file(sample)), 64)

    def test_loader_defensive_errors(self) -> None:
        with self.assertRaises(InvalidFilePathError):
            load_json_file("")
        with self.assertRaises(InvalidFilePathError):
            load_json_file("archivo_inexistente_123.json")

        with tempfile.TemporaryDirectory() as tmp:
            empty_file = Path(tmp) / "empty.json"
            empty_file.write_text("   \n", encoding="utf-8")
            with self.assertRaises(EmptyInputError):
                load_json_file(empty_file)

            broken_file = Path(tmp) / "broken.json"
            broken_file.write_text("{malformed", encoding="utf-8")
            with self.assertRaises(MalformedJsonError):
                load_json_file(broken_file)

    def test_boolean_is_strictly_separated_from_integer(self) -> None:
        self.assertEqual(detect_json_type(True), "boolean")
        self.assertEqual(detect_json_type(1), "integer")
        self.assertFalse(matches_expected_type(True, ["integer"]))
        self.assertTrue(matches_expected_type(10, ["number"]))

    def test_audit_valid_sample_passes_with_full_score(self) -> None:
        report = self.engine.audit_files(
            SAMPLES_DIR / "orders_valid.json",
            SAMPLES_DIR / "orders_contract.json",
        )
        self.assertEqual(report.score.status, "PASS")
        self.assertEqual(report.score.score, 100)
        self.assertEqual(len(report.issues), 0)
        self.assertEqual(len(report.report_sha256), 64)

    def test_audit_broken_sample_detects_errors_and_warnings(self) -> None:
        report = self.engine.audit_files(
            SAMPLES_DIR / "orders_broken.json",
            SAMPLES_DIR / "orders_contract.json",
        )
        codes = {issue.code for issue in report.issues}
        self.assertEqual(report.score.status, "FAIL")
        self.assertEqual(report.score.error_count, 4)
        self.assertEqual(report.score.warning_count, 2)
        self.assertIn("PATTERN_MISMATCH", codes)
        self.assertIn("ENUM_MISMATCH", codes)
        self.assertIn("UNEXPECTED_KEY", codes)
        self.assertIn("TYPE_MISMATCH", codes)
        self.assertIn("NUMBER_BELOW_MIN", codes)
        self.assertIn("STRING_TOO_SHORT", codes)

    def test_html_report_escapes_markup_and_stays_offline(self) -> None:
        payload = {"label": "<script>alert(1)</script>"}
        contract = infer_contract(payload, name="<img src=x onerror=1>")
        report = self.engine.audit_data(payload, contract)
        html = render_html_report(report)

        self.assertIn("backdrop-filter", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertNotIn("<img src=x onerror=1>", html)
        self.assertIn("&lt;img src=x onerror=1&gt;", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

    def test_cli_infer_and_audit_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            inferred_path = tmp_dir / "inferred.json"
            json_out = tmp_dir / "report.json"
            html_out = tmp_dir / "report.html"

            code_infer = cli_main(
                [
                    "infer",
                    "--data",
                    str(SAMPLES_DIR / "orders_valid.json"),
                    "--out",
                    str(inferred_path),
                    "--name",
                    "orders-auto",
                ]
            )
            self.assertEqual(code_infer, 0)
            self.assertTrue(inferred_path.exists())

            code_pass = cli_main(
                [
                    "audit",
                    "--data",
                    str(SAMPLES_DIR / "orders_valid.json"),
                    "--contract",
                    str(SAMPLES_DIR / "orders_contract.json"),
                    "--json-out",
                    str(json_out),
                    "--html-out",
                    str(html_out),
                ]
            )
            self.assertEqual(code_pass, 0)
            self.assertTrue(json_out.exists())
            self.assertTrue(html_out.exists())
            exported = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(exported["integrity"]["algorithm"], "SHA-256")

            code_fail = cli_main(
                [
                    "audit",
                    "--data",
                    str(SAMPLES_DIR / "orders_broken.json"),
                    "--contract",
                    str(SAMPLES_DIR / "orders_contract.json"),
                ]
            )
            self.assertEqual(code_fail, 1)

            code_err = cli_main(
                [
                    "audit",
                    "--data",
                    str(tmp_dir / "missing.json"),
                    "--contract",
                    str(SAMPLES_DIR / "orders_contract.json"),
                ]
            )
            self.assertEqual(code_err, 2)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_repo  # noqa: E402
import validate_cnpj  # noqa: E402


class ValidateCnpjTests(unittest.TestCase):
    def setUp(self) -> None:
        vectors_path = ROOT / "references" / "test-vectors.json"
        self.vectors = json.loads(vectors_path.read_text(encoding="utf-8"))

    def test_valid_vectors(self) -> None:
        for case in self.vectors["valid"]:
            with self.subTest(cnpj=case["input"]):
                res = validate_cnpj.validate_cnpj(case["input"])
                self.assertTrue(res.valid, f"Esperava válido: {case}")
                self.assertEqual(res.normalized, case["normalized"])
                self.assertEqual(res.is_alphanumeric, case["is_alphanumeric"])

    def test_invalid_vectors(self) -> None:
        for case in self.vectors["invalid"]:
            with self.subTest(cnpj=case["input"]):
                res = validate_cnpj.validate_cnpj(case["input"])
                self.assertFalse(res.valid, f"Esperava inválido: {case}")

    def test_official_dv_calculation(self) -> None:
        info = validate_cnpj.calculate_dv("12ABC34501DE")
        self.assertEqual(info["dv1"]["sum"], 459)
        self.assertEqual(info["dv1"]["value"], 3)
        self.assertEqual(info["dv2"]["sum"], 424)
        self.assertEqual(info["dv2"]["value"], 5)
        self.assertEqual(info["formatted"], "12.ABC.345/01DE-35")

    def test_generate_alpha_and_numeric(self) -> None:
        rng = random.Random(42)
        for _ in range(10):
            alpha = validate_cnpj.generate_cnpj("alpha", rng=rng)
            res = validate_cnpj.validate_cnpj(alpha)
            self.assertTrue(res.valid, alpha)
            self.assertTrue(res.is_alphanumeric, alpha)

            num = validate_cnpj.generate_cnpj("numeric", rng=rng)
            res_num = validate_cnpj.validate_cnpj(num)
            self.assertTrue(res_num.valid, num)
            self.assertFalse(res_num.is_alphanumeric, num)


class AuditRepoTests(unittest.TestCase):
    def test_detects_common_breakages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "validator.ts").write_text(
                'export function cleanCnpj(v: string) { return v.replace(/\\D/g, ""); }\n'
                'export const re = /^\\d{14}$/;\n',
                encoding="utf-8",
            )
            (root / "schema.sql").write_text(
                "CREATE TABLE companies (id INT, cnpj BIGINT NOT NULL);\n",
                encoding="utf-8",
            )
            (root / "Form.tsx").write_text(
                '<input name="cnpj" type="number" inputMode="numeric" placeholder="00.000.000/0000-00" />\n',
                encoding="utf-8",
            )

            findings = audit_repo.scan_path(root)
            rule_ids = {f.rule_id for f in findings}

            self.assertIn("SANITIZE_DIGITS_ONLY", rule_ids)
            self.assertIn("REGEX_14_DIGITS", rule_ids)
            self.assertIn("SQL_NUMERIC_COLUMN", rule_ids)
            self.assertIn("UI_NUMERIC_INPUT", rule_ids)
            self.assertIn("RIGID_NUMERIC_MASK", rule_ids)


if __name__ == "__main__":
    unittest.main()

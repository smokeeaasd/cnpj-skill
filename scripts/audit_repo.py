#!/usr/bin/env python3
"""Scanner estático para encontrar pontos que quebram com o CNPJ alfanumérico.

Detecta suposições "somente dígitos" em regex, sanitização, colunas SQL,
inputs/máscaras de UI e bibliotecas legadas. Apenas biblioteca padrão.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

IGNORED_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "out",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "target",
    "coverage",
    ".pytest_cache",
}

ALLOWED_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".py", ".go", ".java", ".kt", ".cs", ".php", ".rb", ".rs",
    ".sql", ".prisma", ".graphql",
    ".html", ".vue", ".svelte", ".json",
}

CONTEXT_RE = re.compile(r"cnpj|cpf_cnpj|cpfcnpj|tax[_-]?id|document|inscricao", re.IGNORECASE)


@dataclass(frozen=True)
class Rule:
    rule_id: str
    severity: str
    pattern: re.Pattern[str]
    needs_context: bool
    message: str
    suggestion: str


RULES: tuple[Rule, ...] = (
    Rule(
        rule_id="SANITIZE_DIGITS_ONLY",
        severity="alta",
        pattern=re.compile(r"(\\D|\[\^0-9\]|onlyDigits|stripNonDigits|\.isdigit\(\)|isNumeric)", re.IGNORECASE),
        needs_context=True,
        message="Sanitização ou validação parece aceitar apenas dígitos.",
        suggestion="Converta para maiúsculas e remova apenas pontuação (ou use [^A-Z0-9]).",
    ),
    Rule(
        rule_id="REGEX_14_DIGITS",
        severity="alta",
        pattern=re.compile(r"(\\d\{14\}|\\d\{2\}\\\.?\\d\{3\}\\\.?\\d\{3\}\\/?\\d\{4\}-?\\d\{2\}|\[0-9\]\{14\})"),
        needs_context=False,
        message="Regex rígida de CNPJ aceita apenas dígitos.",
        suggestion="Use ^[A-Z0-9]{12}[0-9]{2}$ (ou equivalente com pontuação opcional).",
    ),
    Rule(
        rule_id="SQL_NUMERIC_COLUMN",
        severity="alta",
        pattern=re.compile(r"\b(BIGINT|INT|INTEGER|NUMERIC\s*\(\s*14|DECIMAL\s*\(\s*14|NUMBER\s*\(\s*14)\b", re.IGNORECASE),
        needs_context=True,
        message="Coluna de banco numérica pode truncar ou rejeitar letras e zeros à esquerda.",
        suggestion="Migre para CHAR(14) ou VARCHAR(14) com LPAD para preservar CNPJs antigos.",
    ),
    Rule(
        rule_id="UI_NUMERIC_INPUT",
        severity="media",
        pattern=re.compile(r'(type\s*=\s*["\']number["\']|inputMode\s*=\s*["\']numeric["\'])', re.IGNORECASE),
        needs_context=True,
        message="Input numérico impede digitar letras de A-Z no CNPJ.",
        suggestion='Use type="text" inputMode="text" autoCapitalize="characters".',
    ),
    Rule(
        rule_id="RIGID_NUMERIC_MASK",
        severity="media",
        pattern=re.compile(r"00\.000\.000/0000-00|99\.999\.999/9999-99"),
        needs_context=False,
        message="Máscara rígida parece aceitar apenas números.",
        suggestion="Atualize para máscara alfanumérica nas 12 primeiras posições e numérica nos 2 DVs.",
    ),
    Rule(
        rule_id="LEGACY_LIB",
        severity="media",
        pattern=re.compile(r"\b(cpf-cnpj-validator|validate-docbr|br-validations|gerador-validador-cpf)\b", re.IGNORECASE),
        needs_context=False,
        message="Biblioteca legada de CPF/CNPJ pode não suportar CNPJ alfanumérico.",
        suggestion="Verifique se há atualização compatível com a IN RFB nº 2.229/2024 ou valide com módulo próprio.",
    ),
)


@dataclass
class Finding:
    file: str
    line: int
    rule_id: str
    severity: str
    message: str
    snippet: str
    suggestion: str


def _has_nearby_context(lines: list[str], index: int, window: int = 2) -> bool:
    start = max(0, index - window)
    end = min(len(lines), index + window + 1)
    return any(CONTEXT_RE.search(lines[i]) for i in range(start, end))


def scan_path(root: Path, include_tests: bool = False) -> list[Finding]:
    findings: list[Finding] = []
    files = [root] if root.is_file() else []

    if root.is_dir():
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
            for name in filenames:
                p = Path(dirpath) / name
                if p.suffix.lower() not in ALLOWED_EXTS:
                    continue
                if not include_tests and re.search(r"(\.test\.|\.spec\.|/tests?/)", p.as_posix(), re.IGNORECASE):
                    continue
                files.append(p)

    for file_path in sorted(files):
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        lines = text.splitlines()
        rel = str(file_path.relative_to(root)) if root.is_dir() else str(file_path)

        for idx, line in enumerate(lines):
            for rule in RULES:
                if not rule.pattern.search(line):
                    continue
                if rule.needs_context and not _has_nearby_context(lines, idx):
                    continue
                findings.append(
                    Finding(
                        file=rel,
                        line=idx + 1,
                        rule_id=rule.rule_id,
                        severity=rule.severity,
                        message=rule.message,
                        snippet=line.strip()[:160],
                        suggestion=rule.suggestion,
                    )
                )

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audita um repositório em busca de código incompatível com CNPJ alfanumérico.")
    parser.add_argument("path", help="Diretório ou arquivo a auditar.")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Formato de saída.")
    parser.add_argument("--include-tests", action="store_true", help="Inclui arquivos de teste na varredura.")
    args = parser.parse_args(argv)

    target = Path(args.path).resolve()
    if not target.exists():
        print(f"Erro: caminho não encontrado: {target}")
        return 2

    findings = scan_path(target, include_tests=args.include_tests)

    if args.format == "json":
        summary = {
            "total": len(findings),
            "alta": sum(1 for f in findings if f.severity == "alta"),
            "media": sum(1 for f in findings if f.severity == "media"),
        }
        print(json.dumps({"summary": summary, "findings": [asdict(f) for f in findings]}, ensure_ascii=False, indent=2))
    else:
        if not findings:
            print("Nenhum padrão suspeito encontrado.")
            return 0
        print(f"Encontrados {len(findings)} ponto(s) para revisão:\n")
        for f in findings:
            print(f"[{f.severity.upper()}] {f.file}:{f.line} ({f.rule_id})")
            print(f"  Código:   {f.snippet}")
            print(f"  Motivo:   {f.message}")
            print(f"  Sugestão: {f.suggestion}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

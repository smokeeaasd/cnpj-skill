#!/usr/bin/env python3
"""CLI determinístico para validar, formatar, calcular DV e gerar CNPJs alfanuméricos.

Base normativa: IN RFB nº 2.229/2024 (ASCII - 48 + Módulo 11).
Apenas biblioteca padrão do Python (3.10+).
"""

from __future__ import annotations

import argparse
import json
import random
import re
import string
import sys
from dataclasses import dataclass

WEIGHTS_DV1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
WEIGHTS_DV2 = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
BASE_REGEX = re.compile(r"^[A-Z0-9]{12}$")
FULL_REGEX = re.compile(r"^[A-Z0-9]{12}[0-9]{2}$")
ALPHA_CHARS = string.digits + string.ascii_uppercase


@dataclass
class ValidationResult:
    valid: bool
    normalized: str
    formatted: str | None
    is_alphanumeric: bool
    reason: str | None = None


def normalize_cnpj(value: str) -> str:
    """Remove pontuação comum (., /, -, espaços) e converte para maiúsculas."""
    cleaned = re.sub(r"[.\-/\s]", "", value)
    return cleaned.upper()


def format_cnpj(value: str) -> str:
    """Formata um CNPJ limpo de 14 caracteres como AA.AAA.AAA/AAAA-DV."""
    norm = normalize_cnpj(value)
    if len(norm) != 14 or not FULL_REGEX.match(norm):
        raise ValueError(f"CNPJ inválido para formatação: {value!r}")
    return f"{norm[:2]}.{norm[2:5]}.{norm[5:8]}/{norm[8:12]}-{norm[12:]}"


def char_value(ch: str) -> int:
    """Converte caractere [A-Z0-9] para valor numérico via ASCII - 48."""
    code = ord(ch)
    if not (48 <= code <= 57 or 65 <= code <= 90):
        raise ValueError(f"Caractere inválido no CNPJ: {ch!r}")
    return code - 48


def _calc_digit(chars: str, weights: tuple[int, ...]) -> tuple[int, int, int, list[dict]]:
    steps = []
    total = 0
    for ch, weight in zip(chars, weights):
        val = char_value(ch)
        prod = val * weight
        total += prod
        steps.append({"char": ch, "ascii": ord(ch), "value": val, "weight": weight, "product": prod})
    remainder = total % 11
    dv = 0 if remainder < 2 else 11 - remainder
    return dv, total, remainder, steps


def calculate_dv(base12: str) -> dict:
    """Calcula os dois dígitos verificadores para os 12 primeiros caracteres."""
    norm = normalize_cnpj(base12)
    if not BASE_REGEX.match(norm):
        raise ValueError("A base deve conter exatamente 12 caracteres [A-Z0-9].")

    dv1, sum1, rem1, steps1 = _calc_digit(norm, WEIGHTS_DV1)
    dv2, sum2, rem2, steps2 = _calc_digit(f"{norm}{dv1}", WEIGHTS_DV2)

    return {
        "base": norm,
        "dv": f"{dv1}{dv2}",
        "full": f"{norm}{dv1}{dv2}",
        "formatted": format_cnpj(f"{norm}{dv1}{dv2}"),
        "dv1": {"value": dv1, "sum": sum1, "remainder": rem1, "steps": steps1},
        "dv2": {"value": dv2, "sum": sum2, "remainder": rem2, "steps": steps2},
    }


def validate_cnpj(value: str) -> ValidationResult:
    """Valida um CNPJ numérico ou alfanumérico."""
    if not isinstance(value, str) or not value.strip():
        return ValidationResult(False, "", None, False, "Valor vazio.")

    norm = normalize_cnpj(value)

    if len(norm) != 14:
        return ValidationResult(False, norm, None, False, f"Tamanho inválido ({len(norm)}; esperado 14).")

    if not re.match(r"^[A-Z0-9]{14}$", norm):
        return ValidationResult(False, norm, None, False, "Contém caracteres fora de [A-Z0-9].")

    if not norm[12:].isdigit():
        return ValidationResult(False, norm, None, True, "Os dois dígitos verificadores devem ser numéricos.")

    if len(set(norm[:12])) == 1:
        return ValidationResult(
            False, norm, None, any(c.isalpha() for c in norm[:12]), "Sequência base repetida é inválida."
        )

    calc = calculate_dv(norm[:12])
    expected_dv = calc["dv"]
    is_alpha = any(c.isalpha() for c in norm[:12])

    if norm[12:] != expected_dv:
        return ValidationResult(
            False,
            norm,
            None,
            is_alpha,
            f"DV inválido (informado {norm[12:]}, esperado {expected_dv}).",
        )

    return ValidationResult(True, norm, format_cnpj(norm), is_alpha, None)


def generate_cnpj(kind: str = "alpha", rng: random.Random | None = None) -> str:
    """Gera um CNPJ válido ('alpha' ou 'numeric')."""
    r = rng or random.Random()
    while True:
        if kind == "numeric":
            base_list = [r.choice(string.digits) for _ in range(12)]
        else:
            base_list = [r.choice(ALPHA_CHARS) for _ in range(12)]
            if not any(c.isalpha() for c in base_list):
                idx = r.randrange(12)
                base_list[idx] = r.choice(string.ascii_uppercase)

        base = "".join(base_list)
        if len(set(base)) > 1:
            return calculate_dv(base)["formatted"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validador e gerador de CNPJ alfanumérico (IN RFB 2.229/2024).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Valida um CNPJ.")
    p_val.add_argument("cnpj", help="CNPJ com ou sem máscara.")
    p_val.add_argument("--json", action="store_true", help="Saída em JSON.")

    p_fmt = sub.add_parser("format", help="Formata um CNPJ como AA.AAA.AAA/AAAA-DV.")
    p_fmt.add_argument("cnpj", help="CNPJ com 14 caracteres alfanuméricos.")

    p_dv = sub.add_parser("dv", help="Calcula os dígitos verificadores para 12 caracteres base.")
    p_dv.add_argument("base", help="Primeiros 12 caracteres [A-Z0-9].")
    p_dv.add_argument("--explain", action="store_true", help="Mostra o passo a passo do cálculo.")
    p_dv.add_argument("--json", action="store_true", help="Saída em JSON.")

    p_gen = sub.add_parser("generate", help="Gera CNPJs válidos para testes.")
    p_gen.add_argument("--type", choices=("alpha", "numeric"), default="alpha", help="Tipo de CNPJ.")
    p_gen.add_argument("--count", type=int, default=1, help="Quantidade a gerar.")
    p_gen.add_argument("--raw", action="store_true", help="Sem máscara.")
    p_gen.add_argument("--seed", type=int, default=None, help="Seed opcional para reprodutibilidade.")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "validate":
        res = validate_cnpj(args.cnpj)
        payload = {
            "valid": res.valid,
            "normalized": res.normalized,
            "formatted": res.formatted,
            "is_alphanumeric": res.is_alphanumeric,
            "reason": res.reason,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            status = "VÁLIDO" if res.valid else "INVÁLIDO"
            kind = "alfanumérico" if res.is_alphanumeric else "numérico"
            if res.valid:
                print(f"[{status}] {res.formatted} ({kind})")
            else:
                print(f"[{status}] {args.cnpj} — {res.reason}")
        return 0 if res.valid else 1

    if args.command == "format":
        try:
            print(format_cnpj(args.cnpj))
            return 0
        except ValueError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 1

    if args.command == "dv":
        try:
            info = calculate_dv(args.base)
        except ValueError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 1

        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        elif args.explain:
            print(f"Base: {info['base']}")
            for idx, key in ((1, "dv1"), (2, "dv2")):
                d = info[key]
                terms = " + ".join(f"{s['char']}({s['value']})×{s['weight']}" for s in d["steps"])
                print(f"\nDV{idx}: {terms} = {d['sum']}")
                print(f"     {d['sum']} % 11 = {d['remainder']} -> DV{idx} = {d['value']}")
            print(f"\nCompleto: {info['formatted']}")
        else:
            print(info["dv"])
        return 0

    if args.command == "generate":
        rng = random.Random(args.seed) if args.seed is not None else random.Random()
        for _ in range(max(1, args.count)):
            value = generate_cnpj(args.type, rng=rng)
            print(normalize_cnpj(value) if args.raw else value)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

<div align="center">

<img src="./assets/banner.svg" alt="cnpj-skill — Auditoria estática e validação Módulo 11 do novo CNPJ." width="100%" />

<br />

Audite, adapte, valide e teste aplicações compatíveis com o CNPJ alfanumérico (IN RFB nº 2.229/2024).

<br />

[![skills.sh](https://img.shields.io/badge/skills.sh-install-10b981?style=flat)](https://skills.sh)
[![IN RFB](https://img.shields.io/badge/IN%20RFB-2.229%2F2024-10b981?style=flat)](./references/spec-receita.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-10b981?style=flat)](https://www.python.org/)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-10b981?style=flat)](./LICENSE)

<br />

[Sobre](#sobre) · [Instalação](#instalação) · [Uso rápido](#uso-rápido) · [Testes](#testes) · [Licença](#licença)

</div>

---

## Sobre

Agent Skill (`SKILL.md`) compatível com Claude Code, Cursor, Codex e Antigravity.

- **Auditoria (`scripts/audit_repo.py`)** — detecta regex só numéricas, colunas SQL (`BIGINT`, `NUMERIC(14)`), inputs/máscaras rígidas e libs legadas.
- **Validação determinística (`scripts/validate_cnpj.py`)** — implementa `ASCII - 48` + Módulo 11 (Python stdlib, zero dependências).
- **Correções por stack (`references/stack-fixes.md`)** — padrões antes/depois para TS/JS, Python, SQL e HTML/React.

## Instalação

```bash
npx skills add smokeeaasd/cnpj-skill
```

Ou copie a pasta para `.agents/skills/cnpj-skill` / `.claude/skills/cnpj-skill`.

## Uso rápido

Requer Python 3.10+.

```bash
python scripts/audit_repo.py /caminho/do/projeto --format json
python scripts/validate_cnpj.py validate "12.ABC.345/01DE-35"
python scripts/validate_cnpj.py format "12abc34501de35"
python scripts/validate_cnpj.py dv "12ABC34501DE" --explain
python scripts/validate_cnpj.py generate --type alpha --count 5
```

## Testes

```bash
python -m unittest discover -s tests -v
```

## Licença

[MIT](./LICENSE) © 2026 smokeeaasd

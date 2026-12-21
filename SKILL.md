---
name: cnpj-skill
description: >-
  Audita, adapta, valida e gera testes para o CNPJ alfanumérico brasileiro
  (IN RFB nº 2.229/2024). Acione quando o usuário pedir para adaptar um projeto
  ao novo CNPJ, auditar banco/API/frontend para ver o que quebra, implementar
  validador ou máscara de CNPJ alfanumérico, ou criar testes de CNPJ.
---

# CNPJ Alfanumérico (IN RFB nº 2.229/2024)

Use os scripts locais deste pacote para resultados determinísticos. Não calcule
dígitos verificadores "de cabeça" nem invente CNPJs de teste.

## Fluxo obrigatório

1. **Auditar o projeto primeiro**
   Execute o scanner estático no diretório alvo:
   ```bash
   python scripts/audit_repo.py <caminho-do-projeto> --format json
   ```
2. **Classificar e separar achados**
   - `alta`: sanitização destrutiva (`\D`, `[^0-9]`, `isdigit()`), regex rígida (`^\d{14}$`), colunas numéricas no banco (`BIGINT`, `INTEGER`, `NUMERIC(14)`), cálculo de DV legado.
   - `media`: inputs/máscaras (`type="number"`, `inputMode="numeric"`, `00.000.000/0000-00`), bibliotecas legadas.
   - **Atenção:** se o campo for misto (`CPF/CNPJ`), preserve o **CPF como estritamente numérico** e aplique alfanumérico apenas ao ramo de CNPJ.
3. **Aplicar ou propor correções**
   Consulte [references/spec-receita.md](references/spec-receita.md) para a regra oficial e
   [references/stack-fixes.md](references/stack-fixes.md) para padrões seguros antes/depois.
   Mantenha retrocompatibilidade total com CNPJs numéricos antigos.
4. **Verificar de forma determinística**
   Sempre valide exemplos, migrações ou fixtures usando:
   ```bash
   python scripts/validate_cnpj.py validate "<cnpj>"
   python scripts/validate_cnpj.py dv "<12-chars>" --explain
   python scripts/validate_cnpj.py generate --type alpha --count 3
   ```
   Use os casos de [references/test-vectors.json](references/test-vectors.json) ao escrever testes unitários.

## Regras essenciais

- Formato limpo: 14 caracteres — posições **1–12** `[A-Z0-9]`, posições **13–14 (DV)** `[0-9]`.
- Sempre normalizar para **maiúsculo** e remover apenas pontuação (`.`, `/`, `-`) antes de validar.
- Conversão de cálculo: `valor = ASCII(char) - 48` (`'0'..'9' -> 0..9`, `'A'..'Z' -> 17..42`).
- Pesos do Módulo 11 permanecem inalterados:
  - 1º DV: `[5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]`
  - 2º DV: `[6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]`
- Em bancos SQL, migre colunas numéricas para `CHAR(14)` ou `VARCHAR(14)` preservando zeros à esquerda (`LPAD`).
- Nunca altere dados reais de produção sem confirmação explícita do usuário.

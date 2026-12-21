# Especificação Técnica — CNPJ Alfanumérico (IN RFB nº 2.229/2024)

## Estrutura
- Tamanho total: **14 caracteres** (sem máscara).
- Máscara visual: `AA.AAA.AAA/AAAA-DV`.
- Posições **1 a 8** (raiz): `[A-Z0-9]`.
- Posições **9 a 12** (ordem/filial): `[A-Z0-9]`.
- Posições **13 e 14** (dígitos verificadores): `[0-9]` (exclusivamente numéricos).

## Regra de conversão (`ASCII - 48`)
Para cada caractere das 12 primeiras posições (após normalizar para maiúsculo):
- `'0'` a `'9'` (ASCII `48..57`) → `0` a `9`
- `'A'` a `'Z'` (ASCII `65..90`) → `17` a `42` (`A=17`, `B=18`, ..., `Z=42`)

Como os dígitos numéricos preservam seus valores originais, o algoritmo é **100% retrocompatível** com CNPJs exclusivamente numéricos.

## Cálculo dos dígitos verificadores (Módulo 11)
- **Pesos do 1º DV (12 caracteres):** `[5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]`
- **Pesos do 2º DV (12 caracteres + 1º DV):** `[6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]`
- Multiplica-se cada valor convertido pelo seu peso e soma-se tudo.
- `resto = soma % 11`
- Se `resto < 2` → `dv = 0`, senão `dv = 11 - resto`.

## Exemplo oficial (Receita Federal / Serpro)
Entrada: `12.ABC.345/01DE`

1. **1º DV**
   - Valores: `1, 2, 17, 18, 19, 3, 4, 5, 0, 1, 20, 21`
   - Soma ponderada: `459`
   - `459 % 11 = 8` → `11 - 8 = 3`
2. **2º DV**
   - Valores (incluindo `3`): `1, 2, 17, 18, 19, 3, 4, 5, 0, 1, 20, 21, 3`
   - Soma ponderada: `424`
   - `424 % 11 = 6` → `11 - 6 = 5`

Resultado final: **`12.ABC.345/01DE-35`**.

## Armadilhas comuns
- Não usar `toLowerCase()` — o padrão oficial é sempre **maiúsculo**.
- Não converter campos mistos **CPF/CNPJ** para aceitar letras no CPF (CPF continua estritamente numérico).
- Não usar `BIGINT`/`INT` no banco — letras não cabem e zeros à esquerda se perdem.

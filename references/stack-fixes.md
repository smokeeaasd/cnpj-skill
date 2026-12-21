# Correções por Stack (Antes → Depois)

## TypeScript / JavaScript

### Sanitização e Regex
```ts
// Antes (quebra com letras)
const clean = input.replace(/\D/g, "");
const isShapeValid = /^\d{14}$/.test(clean);

// Depois
const clean = input.toUpperCase().replace(/[^A-Z0-9]/g, "");
const isShapeValid = /^[A-Z0-9]{12}[0-9]{2}$/.test(clean);
```

### Validador (com Zod)
```ts
import { z } from "zod";

const WEIGHTS_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const WEIGHTS_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

function calcDv(base: string, weights: number[]): number {
  const sum = [...base].reduce((acc, ch, i) => acc + (ch.charCodeAt(0) - 48) * weights[i], 0);
  const rem = sum % 11;
  return rem < 2 ? 0 : 11 - rem;
}

export function isValidCnpj(raw: string): boolean {
  const value = raw.replace(/[.\-/\s]/g, "").toUpperCase();
  if (!/^[A-Z0-9]{12}[0-9]{2}$/.test(value)) return false;
  if (/^([A-Z0-9])\1{11}$/.test(value.slice(0, 12))) return false;
  const dv1 = calcDv(value.slice(0, 12), WEIGHTS_1);
  const dv2 = calcDv(value.slice(0, 12) + dv1, WEIGHTS_2);
  return value.slice(12) === `${dv1}${dv2}`;
}

export const cnpjSchema = z
  .string()
  .transform((v) => v.replace(/[.\-/\s]/g, "").toUpperCase())
  .refine(isValidCnpj, "CNPJ inválido");
```

---

## Python

```python
import re

WEIGHTS_1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
WEIGHTS_2 = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)

def _calc_dv(chars: str, weights: tuple[int, ...]) -> int:
    total = sum((ord(c) - 48) * w for c, w in zip(chars, weights))
    rem = total % 11
    return 0 if rem < 2 else 11 - rem

def is_valid_cnpj(raw: str) -> bool:
    value = re.sub(r"[.\-/\s]", "", raw).upper()
    if not re.match(r"^[A-Z0-9]{12}[0-9]{2}$", value):
        return False
    if len(set(value[:12])) == 1:
        return False
    dv1 = _calc_dv(value[:12], WEIGHTS_1)
    dv2 = _calc_dv(f"{value[:12]}{dv1}", WEIGHTS_2)
    return value[12:] == f"{dv1}{dv2}"
```

---

## SQL (PostgreSQL)

Migração segura de `BIGINT` para `CHAR(14)` preservando zeros à esquerda:

```sql
ALTER TABLE companies
  ALTER COLUMN cnpj TYPE CHAR(14)
  USING LPAD(cnpj::text, 14, '0');
```

*(Para colunas que guardam CPF ou CNPJ, use `VARCHAR(14)` e nunca aplique `LPAD` cego de 14 dígitos em CPFs.)*

---

## HTML / React

```tsx
// Antes
<input type="number" inputMode="numeric" placeholder="00.000.000/0000-00" />

// Depois
<input
  type="text"
  inputMode="text"
  autoCapitalize="characters"
  maxLength={18}
  placeholder="AA.AAA.AAA/AAAA-00"
/>
```

# Composition Security Argument

## Проблема

Система — композиция трёх примитивов (PQC KEM + Paillier + Shamir).
Каждый безопасен по отдельности, но **композиция не имеет формального
доказательства в UC framework**.

## Informal Argument

**Layer 1 → 2 (PQC KEM → Paillier):** IND-CCA2 ∘ IND-CPA = IND-CPA
- Mitigation: HMAC authentication tags к ciphertext

**Layer 2 → 3 (Paillier → Shamir):** вычисления безопасны при f < t
- Mitigation: параметризация n, t, f (реализовано)

**Layer 3 → 1 (Shamir → PQC KEM):** shares передаются по защищённому каналу
- Mitigation: ephemeral shares для каждой сессии

## Что нужно для UC proof

1. Определить ideal functionality для каждого слоя
2. Доказать UC emulation для каждого
3. Доказать composition theorem

**Effort:** 6-12 месяцев research

## Вывод

Полный UC proof — PhD-level работа. Мы предоставляем informal argument,
честные limitations и mitigations.

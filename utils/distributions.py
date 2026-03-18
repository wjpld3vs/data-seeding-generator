from __future__ import annotations

import random


def stable_int(seed: int, index: int, salt: int, modulus: int = 2_147_483_647) -> int:
    value = (seed * 1_103_515_245 + (index + 1) * 12_345 + salt * 2_654_435_761) & 0x7FFFFFFF
    return value % modulus


def stable_unit(seed: int, index: int, salt: int) -> float:
    return stable_int(seed, index, salt, modulus=1_000_000) / 1_000_000


def allocation_for_slot(slot_index: int, total: int, slots: int) -> int:
    if total <= 0 or slots <= 0:
        return 0
    base = total // slots
    remainder = total % slots
    return base + (1 if slot_index < remainder else 0)


def bounded_step_days(
    seed: int,
    index: int,
    history_index: int,
    minimum_days: int,
    maximum_days: int,
) -> int:
    if maximum_days <= minimum_days:
        return minimum_days
    spread = maximum_days - minimum_days
    return minimum_days + stable_int(seed, index + history_index, 41 + history_index, spread + 1)


def salary_for_distribution(
    seed: int,
    employee_index: int,
    history_index: int,
    distribution: str,
    custom_distribution: list[float],
) -> int:
    if distribution == "normal":
        rng = random.Random(seed + employee_index * 131 + history_index * 17)
        sampled = int(rng.gauss(76000, 18000))
        return max(32000, min(220000, sampled))

    if distribution == "custom" and custom_distribution:
        bands = [
            (32000, 48000),
            (48001, 68000),
            (68001, 92000),
            (92001, 135000),
            (135001, 220000),
        ]
        weight_total = sum(custom_distribution)
        target = stable_unit(seed, employee_index + history_index, 59) * weight_total
        cumulative = 0.0
        selected_band = bands[min(len(bands), len(custom_distribution)) - 1]
        for band, weight in zip(bands, custom_distribution):
            cumulative += weight
            if target <= cumulative:
                selected_band = band
                break
        start, end = selected_band
        return start + stable_int(seed, employee_index, 67 + history_index, end - start + 1)

    return 35000 + stable_int(seed, employee_index, 71 + history_index, 145001)

import csv
import os
import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Literal


@dataclass
class GeneratedMultipleChoiceQuestion:
    kind: Literal["multiple_choice"]
    text: str
    choices: list[str]
    correct: int


@dataclass
class GeneratedSliderQuestion:
    kind: Literal["slider"]
    text: str
    min_value: float
    max_value: float
    step: float
    unit: str
    correct: float


GeneratedQuestion = GeneratedMultipleChoiceQuestion | GeneratedSliderQuestion


ZONES = {
    "AT": "Austria",
    "BE": "Belgium",
    "CH": "Switzerland",
    "CZ": "Czech Republic",
    "DE": "Germany",
    "DK1": "Denmark",
    "FR": "France",
    "NL": "Netherlands",
    "PL": "Poland",
}


def _get_annual_load(zone: str) -> float:
    filepath = f"data/total-load/{zone}-total-load.csv"
    if not os.path.exists(filepath):
        return 0.0

    total = 0.0
    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    total += float(row[1])
                except ValueError:
                    pass
    return total


def _get_spot_prices(zone: str) -> list[float]:
    filepath = f"data/spot-price/{zone}-spot-price.csv"
    if not os.path.exists(filepath):
        return []

    prices: list[float] = []
    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    prices.append(float(row[1]))
                except ValueError:
                    pass
    return prices


def _quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    sorted_values = sorted(values)
    idx = int(q * (len(sorted_values) - 1))
    return sorted_values[idx]


def q_annual_load() -> GeneratedQuestion:
    """Generates a question comparing annual consumption between two random countries."""
    zones = random.sample(list(ZONES.keys()), 2)
    z1, z2 = zones[0], zones[1]

    load1 = _get_annual_load(z1)
    load2 = _get_annual_load(z2)

    # In the rare event of a tie or missing data, default to first option just to have an answer,
    # though with real data load1 != load2 is almost guaranteed.
    ans_idx = 0 if load1 > load2 else 1

    return GeneratedMultipleChoiceQuestion(
        kind="multiple_choice",
        text=f"Who consumes more electricity annually: {ZONES[z1]} or {ZONES[z2]}?",
        choices=[ZONES[z1], ZONES[z2]],
        correct=ans_idx,
    )


def _has_negative_prices(zone: str) -> bool:
    filepath = f"data/spot-price/{zone}-spot-price.csv"
    if not os.path.exists(filepath):
        return False

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    if float(row[1]) < 0:
                        return True
                except ValueError:
                    pass
    return False


def q_negative_prices() -> GeneratedQuestion:
    """Generates a question about whether a specific country experiences negative spot prices."""
    zone = random.choice(list(ZONES.keys()))
    has_neg = _has_negative_prices(zone)

    return GeneratedMultipleChoiceQuestion(
        kind="multiple_choice",
        text=f"True or False: In {ZONES[zone]}, spot prices sometimes drop below zero when there is too much sun and wind.",
        choices=["True", "False"],
        correct=0 if has_neg else 1,
    )


def _get_lowest_load_time(zone: str) -> int:
    filepath = f"data/total-load/{zone}-total-load.csv"
    if not os.path.exists(filepath):
        return 12  # fallback

    hourly_sums = defaultdict(float)
    hourly_counts = defaultdict(int)

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    hour = int(row[0].split("T")[1].split(":")[0])
                    hourly_sums[hour] += float(row[1])
                    hourly_counts[hour] += 1
                except (ValueError, IndexError):
                    pass

    if not hourly_counts:
        return 12

    hourly_averages = {h: hourly_sums[h] / hourly_counts[h] for h in hourly_counts}
    return min(hourly_averages, key=hourly_averages.get)


def q_lowest_load_time() -> GeneratedQuestion:
    """Generates a question asking when a country's total load is lowest."""
    zone = random.choice(list(ZONES.keys()))
    lowest_hour = _get_lowest_load_time(zone)

    # Generate some plausible wrong times
    wrong_hours = set()
    while len(wrong_hours) < 3:
        h = random.randint(0, 23)
        if h != lowest_hour:
            wrong_hours.add(h)

    choices = [f"{lowest_hour:02d}:00"] + [f"{h:02d}:00" for h in wrong_hours]
    random.shuffle(choices)

    correct_idx = choices.index(f"{lowest_hour:02d}:00")

    return GeneratedMultipleChoiceQuestion(
        kind="multiple_choice",
        text=f"You've landed in {ZONES[zone]}. At what time of day is their total load usually the lowest?",
        choices=choices,
        correct=correct_idx,
    )


def q_slider_annual_load_estimate() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    annual_load_gwh = _get_annual_load(zone) / 1000.0
    upper = max(100.0, round(annual_load_gwh * 1.25, -1))
    return GeneratedSliderQuestion(
        kind="slider",
        text=f"Estimate the annual total load for {ZONES[zone]}.",
        min_value=0.0,
        max_value=upper,
        step=1.0,
        unit="GWh",
        correct=annual_load_gwh,
    )


def q_slider_negative_price_share() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    prices = _get_spot_prices(zone)
    if not prices:
        share = 0.0
    else:
        negative_count = sum(1 for p in prices if p < 0)
        share = (negative_count / len(prices)) * 100.0

    return GeneratedSliderQuestion(
        kind="slider",
        text=f"Estimate the share of hours with negative spot prices in {ZONES[zone]}.",
        min_value=0.0,
        max_value=100.0,
        step=0.5,
        unit="%",
        correct=share,
    )


def q_slider_lowest_hour_estimate() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    lowest_hour = float(_get_lowest_load_time(zone))

    return GeneratedSliderQuestion(
        kind="slider",
        text=f"Estimate the hour when {ZONES[zone]} has the lowest average load.",
        min_value=0.0,
        max_value=23.0,
        step=1.0,
        unit="hour",
        correct=lowest_hour,
    )


def q_slider_spot_price_median() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    prices = _get_spot_prices(zone)
    median_price = _quantile(prices, 0.5)

    return GeneratedSliderQuestion(
        kind="slider",
        text=f"Estimate the median spot price in {ZONES[zone]}.",
        min_value=-100.0,
        max_value=300.0,
        step=1.0,
        unit="EUR/MWh",
        correct=median_price,
    )


def q_slider_spot_price_peak() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    prices = _get_spot_prices(zone)
    peak_price = max(prices) if prices else 0.0
    upper = max(200.0, round(peak_price * 1.1, -1))

    return GeneratedSliderQuestion(
        kind="slider",
        text=f"Estimate the highest spot price reached in {ZONES[zone]}.",
        min_value=0.0,
        max_value=upper,
        step=1.0,
        unit="EUR/MWh",
        correct=peak_price,
    )


def generate_question() -> GeneratedQuestion:
    """
    Randomly selects a generic question generator, executes it against the
    actual dataset, and returns a MultipleChoiceQuestion equivalent.
    """
    generators = [
        q_annual_load,
        q_negative_prices,
        q_lowest_load_time,
        q_slider_annual_load_estimate,
        q_slider_negative_price_share,
        q_slider_lowest_hour_estimate,
        q_slider_spot_price_median,
        q_slider_spot_price_peak,
    ]

    # Pick a random question generator and execute it
    generator_func = random.choice(generators)
    return generator_func()

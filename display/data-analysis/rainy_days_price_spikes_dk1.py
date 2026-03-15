import csv
import os
from collections import defaultdict


def analyze_rainy_days_dk1():
    """
    Analyzes the average spot price in DK1 on rainy days vs non-rainy days.
    """
    weather_file = "data/weather/DK1-weather.csv"
    price_file = "data/spot-price/DK1-spot-price.csv"

    if not os.path.exists(weather_file):
        print(f"Error: Weather file not found - {weather_file}")
        return

    if not os.path.exists(price_file):
        print(f"Error: Spot price file not found - {price_file}")
        return

    print("Analyzing DK1 spot prices on rainy vs non-rainy days...\n")

    # 1. Aggregate daily precipitation
    daily_precip = defaultdict(float)
    with open(weather_file, "r") as f:
        reader = csv.reader(f)
        header = next(reader, [])

        # Find the precipitation column index dynamically
        precip_idx = -1
        for i, col in enumerate(header):
            if "precipitation" in col.lower() or "rain" in col.lower():
                precip_idx = i
                break

        # Fallback if header doesn't clearly state precipitation, guess index 2 based on description order
        if precip_idx == -1:
            precip_idx = 2

        for row in reader:
            if len(row) > precip_idx:
                timestamp = row[0]
                if "T" not in timestamp:
                    continue
                date = timestamp.split("T")[0]
                try:
                    daily_precip[date] += float(row[precip_idx])
                except ValueError:
                    pass

    # 2. Aggregate daily spot prices
    daily_prices_sum = defaultdict(float)
    daily_prices_count = defaultdict(int)
    with open(price_file, "r") as f:
        reader = csv.reader(f)
        # Skip header
        next(reader, None)

        for row in reader:
            if len(row) >= 2:
                timestamp = row[0]
                if "T" not in timestamp:
                    continue
                date = timestamp.split("T")[0]
                try:
                    price = float(row[1])
                    daily_prices_sum[date] += price
                    daily_prices_count[date] += 1
                except ValueError:
                    pass

    # Calculate average daily prices
    daily_avg_price = {
        date: daily_prices_sum[date] / daily_prices_count[date]
        for date in daily_prices_sum
        if daily_prices_count[date] > 0
    }

    # 3. Compare rainy vs non-rainy days
    # Define a threshold for what constitutes a "rainy" day (e.g., > 2.0 mm total precipitation)
    RAIN_THRESHOLD = 2.0

    rainy_day_prices = []
    non_rainy_day_prices = []

    for date, avg_price in daily_avg_price.items():
        # If we don't have weather data for a day, we skip it
        if date in daily_precip:
            if daily_precip[date] >= RAIN_THRESHOLD:
                rainy_day_prices.append(avg_price)
            else:
                non_rainy_day_prices.append(avg_price)

    if not rainy_day_prices or not non_rainy_day_prices:
        print("Not enough intersecting data to compare rainy vs non-rainy days.")
        return

    avg_rainy_price = sum(rainy_day_prices) / len(rainy_day_prices)
    avg_non_rainy_price = sum(non_rainy_day_prices) / len(non_rainy_day_prices)

    print(f"Number of Rainy Days (>= {RAIN_THRESHOLD}mm): {len(rainy_day_prices)}")
    print(
        f"Number of Non-Rainy Days (< {RAIN_THRESHOLD}mm): {len(non_rainy_day_prices)}"
    )
    print("-" * 40)
    print(f"Average Spot Price (Rainy Days):     {avg_rainy_price:,.2f}")
    print(f"Average Spot Price (Non-Rainy Days): {avg_non_rainy_price:,.2f}")
    print("-" * 40)

    price_diff = avg_rainy_price - avg_non_rainy_price

    if price_diff > 0:
        print(f"Result: The average price SPIKES by {price_diff:,.2f} on rainy days.")
    else:
        print(
            f"Result: The average price DROPS by {abs(price_diff):,.2f} on rainy days."
        )


if __name__ == "__main__":
    analyze_rainy_days_dk1()

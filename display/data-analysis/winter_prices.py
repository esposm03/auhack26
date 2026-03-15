import csv
import glob
import os
from collections import defaultdict


def calculate_winter_average(filepath):
    """
    Calculates the average spot price during winter months (Dec, Jan, Feb)
    for a given CSV file.
    """
    winter_months = {"12", "01", "02"}
    total_price = 0.0
    count = 0

    try:
        with open(filepath, "r") as f:
            reader = csv.reader(f)
            # Skip header
            next(reader, None)

            for row in reader:
                if len(row) < 2:
                    continue

                timestamp, value_str = row[0], row[1]
                if not value_str.strip():
                    continue

                # Extract month from ISO 8601 timestamp (YYYY-MM-DDTHH:mm:ss)
                try:
                    date_part = timestamp.split("T")[0]
                    month = date_part.split("-")[1]

                    if month in winter_months:
                        value = float(value_str)
                        total_price += value
                        count += 1
                except (ValueError, IndexError):
                    pass

    except FileNotFoundError:
        print(f"Warning: File not found - {filepath}")
        return None

    if count == 0:
        return None

    return total_price / count


def main():
    print("Calculating average spot prices during winter (Dec, Jan, Feb)...\n")

    files = glob.glob("data/spot-price/*-spot-price.csv")
    if not files:
        print("No spot price data files found in data/spot-price/")
        return

    zone_averages = {}

    for filepath in files:
        zone = os.path.basename(filepath).split("-")[0]
        avg_price = calculate_winter_average(filepath)

        if avg_price is not None:
            zone_averages[zone] = avg_price

    if not zone_averages:
        print("Could not calculate winter averages for any zones.")
        return

    # Sort zones by highest average price
    sorted_zones = sorted(zone_averages.items(), key=lambda x: x[1], reverse=True)

    print("Winter Average Spot Prices (Highest to Lowest):")
    print("-" * 50)
    for zone, avg_price in sorted_zones:
        print(f"{zone:.<10} {avg_price:,.2f} / MWh")
    print("-" * 50)

    highest_zone, highest_price = sorted_zones[0]
    lowest_zone, lowest_price = sorted_zones[-1]

    print(
        f"\nResult: {highest_zone} generally has the highest average megawatt-hour price during winter ({highest_price:,.2f} / MWh)."
    )
    print(
        f"Result: {lowest_zone} has the lowest average winter price ({lowest_price:,.2f} / MWh)."
    )


if __name__ == "__main__":
    main()

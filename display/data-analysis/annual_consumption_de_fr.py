import csv
from collections import defaultdict


def get_annual_consumption(filepath):
    """
    Calculates the total load per year from a given CSV file.
    Assumes CSV format: timestamp (YYYY-MM-DDTHH:mm:ss), value
    """
    annual_load = defaultdict(float)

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

                # Extract year from ISO 8601 timestamp
                year = timestamp.split("-")[0]

                try:
                    value = float(value_str)
                    annual_load[year] += value
                except ValueError:
                    # Handle missing or malformed data points
                    pass
    except FileNotFoundError:
        print(f"Warning: File not found - {filepath}")

    return annual_load


def main():
    de_filepath = "data/total-load/DE-total-load.csv"
    fr_filepath = "data/total-load/FR-total-load.csv"

    print("Calculating annual consumption (total load)...\n")

    de_annual_load = get_annual_consumption(de_filepath)
    fr_annual_load = get_annual_consumption(fr_filepath)

    # Find all unique years present in either dataset
    all_years = sorted(list(set(de_annual_load.keys()) | set(fr_annual_load.keys())))

    for year in all_years:
        de_load = de_annual_load.get(year, 0)
        fr_load = fr_annual_load.get(year, 0)

        print(f"--- Year {year} ---")
        print(f"Germany (DE) Total Load: {de_load:,.2f} MW")
        print(f"France (FR) Total Load:  {fr_load:,.2f} MW")

        if de_load > fr_load:
            print("=> Germany consumes more electricity.\n")
        elif fr_load > de_load:
            print("=> France consumes more electricity.\n")
        else:
            print("=> Consumption is equal or data is missing.\n")


if __name__ == "__main__":
    main()

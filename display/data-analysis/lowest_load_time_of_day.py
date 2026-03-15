import csv
import glob
import os
from collections import defaultdict


def find_lowest_load_time(filepath):
    """
    Finds the hour of the day (0-23) with the lowest average total load.
    """
    hourly_sums = defaultdict(float)
    hourly_counts = defaultdict(int)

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

                # Extract hour from ISO 8601 timestamp (YYYY-MM-DDTHH:mm:ss)
                try:
                    time_part = timestamp.split("T")[1]
                    hour = int(time_part.split(":")[0])
                    value = float(value_str)

                    hourly_sums[hour] += value
                    hourly_counts[hour] += 1
                except (ValueError, IndexError):
                    pass

    except FileNotFoundError:
        print(f"Warning: File not found - {filepath}")
        return None

    if not hourly_counts:
        return None

    hourly_averages = {
        hour: hourly_sums[hour] / hourly_counts[hour] for hour in hourly_counts
    }

    lowest_hour = min(hourly_averages, key=hourly_averages.get)
    return lowest_hour, hourly_averages[lowest_hour]


def main():
    print("Finding the time of day with the lowest average total load...\n")

    files = glob.glob("data/total-load/*-total-load.csv")
    if not files:
        print("No total load data files found in data/total-load/")
        return

    for filepath in files:
        zone = os.path.basename(filepath).split("-")[0]
        result = find_lowest_load_time(filepath)

        if result:
            lowest_hour, lowest_avg = result
            # Convert to 12-hour format for easier reading
            am_pm = "AM" if lowest_hour < 12 else "PM"
            display_hour = lowest_hour if lowest_hour <= 12 else lowest_hour - 12
            display_hour = 12 if display_hour == 0 else display_hour

            print(f"Zone: {zone}")
            print(
                f"Lowest average load occurs at: {lowest_hour:02d}:00 ({display_hour}:00 {am_pm})"
            )
            print(f"Average Load: {lowest_avg:,.2f} MW\n")


if __name__ == "__main__":
    main()

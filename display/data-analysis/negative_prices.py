import csv
import os


def check_negative_prices():
    """
    Checks if spot prices in Germany (DE) ever drop below zero.
    Answers the question: True or False: In markets with high renewable energy,
    spot prices can sometimes drop below zero (negative prices) when there is
    too much sun and wind.
    """
    filepath = "data/spot-price/DE-spot-price.csv"

    if not os.path.exists(filepath):
        print(f"Error: File not found - {filepath}")
        return

    negative_count = 0
    total_count = 0
    min_price = float("inf")

    print("Checking for negative spot prices in Germany (DE)...\n")

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        # Skip header
        next(reader, None)

        for row in reader:
            if len(row) < 2:
                continue

            try:
                price = float(row[1])
                total_count += 1

                if price < min_price:
                    min_price = price

                if price < 0:
                    negative_count += 1
            except ValueError:
                pass

    if negative_count > 0:
        print(
            "Statement: In markets with high renewable energy, spot prices can sometimes drop below zero."
        )
        print("Answer: TRUE\n")
        print(f"Data Analysis:")
        print(f" - Spot prices in Germany dropped below zero {negative_count} times.")
        print(f" - Out of {total_count} total recorded periods.")
        print(f" - The lowest recorded price was {min_price:,.2f} / MWh.")
    else:
        print(
            "Statement: In markets with high renewable energy, spot prices can sometimes drop below zero."
        )
        print("Answer: FALSE\n")
        print(f"Data Analysis:")
        print(
            f" - Spot prices in Germany never dropped below zero in the {total_count} recorded periods."
        )
        if min_price != float("inf"):
            print(f" - The lowest recorded price was {min_price:,.2f} / MWh.")


if __name__ == "__main__":
    check_negative_prices()

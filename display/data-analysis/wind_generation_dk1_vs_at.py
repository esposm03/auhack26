import csv
import os


def analyze_wind_spikes(filepath):
    """
    Analyzes the generation data to find the sharpest spike in wind power.
    A 'spike' is defined as the maximum hour-over-hour increase in total wind generation.
    Returns the maximum single-hour increase and the absolute maximum generation.
    """
    if not os.path.exists(filepath):
        print(f"Warning: File not found - {filepath}")
        return None, None

    wind_cols = []
    prev_wind_gen = None
    max_spike = 0.0
    max_gen = 0.0

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            return None, None

        # Find all columns related to Wind (e.g., 'Wind Onshore', 'Wind Offshore')
        for i, col in enumerate(header):
            if "wind" in col.lower():
                wind_cols.append(i)

        if not wind_cols:
            print(f"Warning: No wind generation columns found in {filepath}")
            return None, None

        for row in reader:
            if not row or len(row) < max(wind_cols) + 1:
                continue

            # Sum up all wind generation for this timestamp
            current_wind_gen = 0.0
            valid_data = False
            for col_idx in wind_cols:
                val_str = row[col_idx]
                if val_str.strip():
                    try:
                        current_wind_gen += float(val_str)
                        valid_data = True
                    except ValueError:
                        pass

            if not valid_data:
                continue

            # Update max generation
            if current_wind_gen > max_gen:
                max_gen = current_wind_gen

            # Calculate spike (hour-over-hour increase)
            if prev_wind_gen is not None:
                spike = current_wind_gen - prev_wind_gen
                if spike > max_spike:
                    max_spike = spike

            prev_wind_gen = current_wind_gen

    return max_spike, max_gen


def main():
    print("Comparing wind power generation spikes: Denmark (DK1) vs Austria (AT)...\n")

    dk1_file = "data/generation/DK1-generation.csv"
    at_file = "data/generation/AT-generation.csv"

    dk1_max_spike, dk1_max_gen = analyze_wind_spikes(dk1_file)
    at_max_spike, at_max_gen = analyze_wind_spikes(at_file)

    if dk1_max_spike is None or at_max_spike is None:
        print("Could not complete comparison due to missing data.")
        return

    print(f"Denmark (DK1):")
    print(f"  Max hour-over-hour wind spike: {dk1_max_spike:,.2f} MW")
    print(f"  Max total wind generation:     {dk1_max_gen:,.2f} MW\n")

    print(f"Austria (AT):")
    print(f"  Max hour-over-hour wind spike: {at_max_spike:,.2f} MW")
    print(f"  Max total wind generation:     {at_max_gen:,.2f} MW\n")

    if dk1_max_spike > at_max_spike:
        print("=> Denmark (DK1) shows a sharper spike in wind power.")
    elif at_max_spike > dk1_max_spike:
        print("=> Austria (AT) shows a sharper spike in wind power.")
    else:
        print("=> Both countries show an equal maximum spike in wind power.")


if __name__ == "__main__":
    main()

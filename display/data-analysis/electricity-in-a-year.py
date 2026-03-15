countries = ["AT", "BE", "CH", "CZ", "DE", "DK1", "FR", "NL", "PL"]

for country in countries:
    total = 0.0
    file = open(f"data/total-load/{country}-total-load.csv")
    for line in file.read().strip().splitlines()[1:]:
        date, value = line.split(",")
        total += float(value)

    print(f"{country=}", "%.2E (MWh)" % total)

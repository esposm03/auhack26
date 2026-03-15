countries = ["AT", "BE", "CH", "CZ", "DE", "DK1", "FR", "NL", "PL"]

for country in countries:
    totalSpring = 0.0
    amtSpring = 0
    totalSummer = 0.0
    amtSummer = 0
    totalAutumn = 0.0
    amtAutumn = 0
    totalWinter = 0.0
    amtWinter = 0

    file = open(f"data/spot-price/{country}-spot-price.csv")
    for line in file.read().strip().splitlines()[1:]:
        date, value = line.split(",")
        date, time = date.split("T")
        year, month, day = date.split("-")
        hour, minute = time.split(":")
        month = int(month)
        value = float(value)

        if 3 <= month <= 5:
            totalSpring += value
            amtSpring += 1
        elif 6 <= month <= 8:
            totalSummer += value
            amtSummer += 1
        elif 9 <= month <= 11:
            totalAutumn += value
            amtAutumn += 1
        else:
            totalWinter += value
            amtWinter += 1

    print(f"{country=} spring {totalSpring / amtSpring} EUR/MWh")
    print(f"{country=} summer {totalSummer / amtSummer} EUR/MWh")
    print(f"{country=} autumn {totalAutumn / amtAutumn} EUR/MWh")
    print(f"{country=} winter {totalWinter / amtWinter} EUR/MWh")

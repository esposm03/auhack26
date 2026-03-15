import math

import matplotlib.pyplot as plt
import numpy as np

counts = [0 for _ in range(24)]
totals = [0.0 for _ in range(24)]
values = []

for line in open("data/total-load/DK1-total-load.csv").read().strip().splitlines()[1:]:
    date, value = line.split(",")
    date, time = date.split("T")
    year, month, day = date.split("-")
    hour, minute = time.split(":")

    value = float(value)
    counts[int(hour)] += 1
    totals[int(hour)] += value
    values.append(value)
values.sort()
print("90th percentile:", values[math.ceil(len(values) * 0.9)])

for i in range(24):
    print(f"average at {i:02}:00: {totals[i] / counts[i]}")

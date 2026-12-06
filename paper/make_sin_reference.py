"""Writes results/sin_reference.csv: sin(x) to 40 significant digits (300-bit mpmath)
at the doubles nearest to k*pi (k = 1..400) and nine further points. Shared with the
Java paper, which reads the same file."""
import csv
import math

import mpmath
import numpy as np

mpmath.mp.prec = 300
rows = []
points = [float(k) * math.pi for k in np.linspace(1, 400, 400)]
points += [math.pi, 2 * math.pi, 10 * math.pi, 1000 * math.pi, 1e6, 1e15, 0.5, 1.0, 100.0]
for x in points:
    s = mpmath.sin(mpmath.mpf(x))
    rows.append((x.hex(), repr(float(s)), mpmath.nstr(s, 40)))
with open("results/sin_reference.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["x_hex", "sin_double", "sin_40_digits"])
    w.writerows(rows)
print(len(rows), "reference values written")

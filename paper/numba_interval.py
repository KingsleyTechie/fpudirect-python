"""Does directed rounding survive Numba (LLVM) compilation? Python paper, experiment P3b."""
import numba, numpy as np, math, json, time
from fractions import Fraction
import fpu_direct as F

get, setm, mul, div = F.get_mxcsr, F.set_mxcsr, F.sse_mul, F.sse_div

@numba.njit
def cg_interval_nb(age, wt, scr, fem, lo, hi):
    base = get() & ~(3 << 13)
    for i in range(age.size):
        d = 140.0 - age[i]
        setm(base | (1 << 13)); num_lo = d * wt[i]; den_lo = 72.0 * scr[i]
        setm(base | (2 << 13)); num_hi = d * wt[i]; den_hi = 72.0 * scr[i]; h = num_hi / den_lo
        if fem[i]: h = h * 0.85
        setm(base | (1 << 13)); l = num_lo / den_hi
        if fem[i]: l = l * 0.85
        setm(base); lo[i] = l; hi[i] = h

@numba.njit
def cg_interval_nb_machine(age, wt, scr, fem, lo, hi):
    base = get() & ~(3 << 13)
    for i in range(age.size):
        d = 140.0 - age[i]
        setm(base | (1 << 13)); num_lo = mul(d, wt[i]); den_lo = mul(72.0, scr[i])
        setm(base | (2 << 13)); num_hi = mul(d, wt[i]); den_hi = mul(72.0, scr[i]); h = div(num_hi, den_lo)
        if fem[i]: h = mul(h, 0.85)
        setm(base | (1 << 13)); l = div(num_lo, den_hi)
        if fem[i]: l = mul(l, 0.85)
        setm(base); lo[i] = l; hi[i] = h

def exact(a, w, s, f):
    v = (Fraction(140) - Fraction(a)) * Fraction(w) / (Fraction(72) * Fraction(s))
    return v * Fraction(0.85) if f else v

rng = np.random.default_rng(7); n = 400_000
age = rng.integers(18, 95, n).astype(float); wt = np.round(rng.normal(72, 15, n).clip(35, 180), 1)
scr = np.round(rng.lognormal(0, .35, n).clip(.3, 8), 2); fem = rng.random(n) < .5
rows = []
for name, fn in (("Numba, Python operators", cg_interval_nb), ("Numba, machine code operations", cg_interval_nb_machine)):
    lo = np.empty(n); hi = np.empty(n); fn(age, wt, scr, fem, lo, hi)
    t = time.perf_counter(); fn(age, wt, scr, fem, lo, hi); dt = time.perf_counter() - t
    idx = range(0, n, 50)
    enc = sum(Fraction(lo[i]) <= exact(age[i], wt[i], scr[i], fem[i]) <= Fraction(hi[i]) for i in idx)
    rows.append(dict(mode=name, checked=len(idx), enclosed=int(enc), degenerate=int((lo == hi).sum()), runtime_ms=1000 * dt))
json.dump(rows, open("results/py_p3_numba_interval.json", "w"), indent=1); print(rows)

"""Case study (Python paper): batch monitoring of floating point faults in a patient record pipeline.
1,000,000 records in batches of 1,000 with 0.1 percent injected faults, computed with NumPy arrays."""
import numpy as np, time, json
import fpu_direct as F
rng = np.random.default_rng(11); N, B = 1_000_000, 1000
wt = 50 + 40 * rng.random(N); ht = 1.5 + 0.4 * rng.random(N); age = rng.integers(18, 95, N).astype(float); scr = 0.5 + rng.random(N); z = -3 + 6 * rng.random(N)
fault = np.zeros(N, int); idx = np.where(rng.random(N) < 0.001)[0]; kinds = rng.integers(1, 6, idx.size); fault[idx] = kinds
wt[idx[kinds == 1]] = 0; ht[idx[kinds == 2]] = 0; scr[idx[kinds == 3]] = -1; z[idx[kinds == 4]] = 1000; wt[idx[kinds == 5]] = np.nan
fb = np.bincount(np.arange(N)[fault > 0] // B, minlength=N // B) > 0
def batch(i):
    s = slice(i * B, (i + 1) * B)
    bmi = wt[s] / (ht[s] * ht[s]); crcl = (140 - age[s]) * wt[s] / (72 * scr[s]); risk = 1 / (1 + np.exp(-z[s])) * np.sqrt(scr[s])
    return bmi, crcl, risk
rows = []
for policy in ("no checks", "explicit numpy.isfinite check", "hardware flags once per batch", "numpy.errstate(all='call') callback"):
    flagged = np.zeros(N // B, bool); hits = []
    def cb(kind, flag): hits.append(kind)
    t0 = time.perf_counter()
    with np.errstate(all="ignore") if policy != "numpy.errstate(all='call') callback" else np.errstate(all="call", under="ignore"):
        if policy.startswith("numpy.errstate"): np.seterrcall(cb)
        for i in range(N // B):
            if policy.startswith("hardware"): F.clear_all_flags()
            hits.clear()
            bmi, crcl, risk = batch(i)
            if policy.startswith("explicit"): flagged[i] = not (np.isfinite(bmi).all() and np.isfinite(crcl).all() and np.isfinite(risk).all())
            elif policy.startswith("hardware"): flagged[i] = bool(set(F.raised_flags()) - {"inexact", "underflow", "denormal"})
            elif policy.startswith("numpy.errstate"): flagged[i] = bool(hits)
    ms = 1000 * (time.perf_counter() - t0)
    rows.append(dict(policy=policy, faulty_batches=int(fb.sum()), flagged=int(flagged.sum()), missed=int((fb & ~flagged).sum()), false_alarms=int((~fb & flagged).sum()), ms=round(ms, 1)))
json.dump(rows, open("results/py_flag_monitor.json", "w"), indent=1); print(*rows, sep="\n")

# pure Python version: Python floats, math functions, per record try/except
import math
W, H, A, S, Z = wt.tolist(), ht.tolist(), age.tolist(), scr.tolist(), z.tolist()
for policy in ("Python exceptions only (try/except)", "Python exceptions plus hardware flags per batch"):
    flagged = np.zeros(N // B, bool); t0 = time.perf_counter()
    for i in range(N // B):
        bad = False
        if "hardware" in policy: F.clear_all_flags()
        for k in range(i * B, (i + 1) * B):
            try:
                bmi = W[k] / (H[k] * H[k]); crcl = (140 - A[k]) * W[k] / (72 * S[k]); risk = 1 / (1 + math.exp(-Z[k])) * math.sqrt(S[k])
            except (ZeroDivisionError, ValueError, OverflowError):
                bad = True
        if "hardware" in policy and set(F.raised_flags()) - {"inexact", "underflow", "denormal"}: bad = True
        flagged[i] = bad
    ms = 1000 * (time.perf_counter() - t0)
    rows.append(dict(policy=policy, faulty_batches=int(fb.sum()), flagged=int(flagged.sum()), missed=int((fb & ~flagged).sum()), false_alarms=int((~fb & flagged).sum()), ms=round(ms, 1)))
json.dump(rows, open("results/py_flag_monitor.json", "w"), indent=1); print(*rows[-2:], sep="\n")

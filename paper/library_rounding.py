"""Do library functions honour the MXCSR rounding mode, and do they give valid bounds? (Python paper)"""
import math, json, threading, numpy as np, mpmath
import fpu_direct as F
mpmath.mp.prec = 200
rng = np.random.default_rng(5); x = rng.uniform(0.5, 20, 2000); xl = x.tolist()
funcs = {
    "x * 1.1 (operator)": (lambda v: v * 1.1, lambda a: a * 1.1, lambda m: m * mpmath.mpf(1.1)),
    "x / 3.0 (operator)": (lambda v: v / 3.0, lambda a: a / 3.0, lambda m: m / 3),
    "sqrt": (math.sqrt, np.sqrt, mpmath.sqrt),
    "exp": (math.exp, np.exp, mpmath.exp),
    "log": (math.log, np.log, mpmath.log),
    "sin": (math.sin, np.sin, mpmath.sin),
    "pow(x, 0.75)": (lambda v: v ** 0.75, lambda a: a ** 0.75, lambda m: m ** mpmath.mpf(0.75)),
}
rows = []
for name, (pf, nf, mf) in funcs.items():
    res = {}
    for mode, tag in ((F.ROUND_DOWN, "dn"), (F.ROUND_UP, "up"), (F.ROUND_NEAREST, "ne")):
        with F.rounding(mode):
            p = [pf(v) for v in xl]; n = nf(x)
        res[tag] = (np.array(p), np.array(n))
    tr = [mf(mpmath.mpf(v)) for v in xl]
    for k, lib in ((0, "Python math"), (1, "NumPy")):
        dn, up = res["dn"][k], res["up"][k]
        follows = float(np.mean(dn != up))
        enclosed = float(np.mean([mpmath.mpf(float(dn[i])) <= tr[i] <= mpmath.mpf(float(up[i])) for i in range(len(xl))]))
        rows.append(dict(function=name, library=lib, share_mode_changes_result=follows, share_enclosed=enclosed))
# threads
seen = {}
with F.rounding(F.ROUND_UP):
    t = threading.Thread(target=lambda: seen.update(worker=F.rounding_mode())); t.start(); t.join()
    seen["main"] = F.rounding_mode()
json.dump(dict(rows=rows, threads=seen), open("results/py_library_rounding.json", "w"), indent=1)
for r in rows: print(r)
print(seen)

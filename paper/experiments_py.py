"""Experiments for the Python paper: direct floating point unit access from Python.
Run:  python3 experiments_py.py      (Linux, x86-64; numpy, cffi, numba, mpmath)
Writes CSV and JSON results and PNG figures to results/py_*"""
import ctypes, dis, io, json, math, os, platform, statistics, sys, time, timeit
from fractions import Fraction
import numpy as np
import cffi, numba, mpmath
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import fpu_direct as F

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "native", "libfpumed.so")
rng = np.random.default_rng(42)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
R = {}

# native library through ctypes and cffi
C = ctypes.CDLL(LIB)
for n in ("c_sum", "c_sum_ld", "c_var_naive", "c_var_naive_ld"):
    getattr(C, n).restype = ctypes.c_double; getattr(C, n).argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_long]
C.c_nop.restype = ctypes.c_double; C.c_nop.argtypes = [ctypes.c_double]
ffi = cffi.FFI(); ffi.cdef("double c_sum_ld(const double*, long); double c_sum(const double*, long); double c_nop(double);")
CF = ffi.dlopen(LIB)

def ulp_err(x, ref):
    return abs(Fraction(x) - Fraction(ref)) / Fraction(math.ulp(ref)) if ref != 0 else abs(x)

def best_time(fn, reps=5, number=1):
    return min(timeit.repeat(fn, repeat=reps, number=number)) / number

# ------------------------------------------------------------------ P1 summation
@numba.njit(cache=False)
def nb_sum(a):
    s = 0.0
    for x in a: s += x
    return s

def p1():
    N = 10_000_000
    data = {"Infusion increments, 0.1 mL": np.full(N, 0.1),
            "Drug doses, lognormal mg": rng.lognormal(3.0, 1.0, N)}
    rows = []
    for dname, a in data.items():
        ref = math.fsum(a); p = F.as_pointer(a); lst = a.tolist(); cp = ffi.cast("double *", a.ctypes.data)
        nb_sum(a[:10])
        def py_loop():
            s = 0.0
            for x in lst: s += x
            return s
        meths = [
            ("Python for loop", "interpreter, double", py_loop, 1),
            ("built in sum()", "interpreter, compensated", lambda: sum(lst), 3),
            ("math.fsum", "exact, then rounded", lambda: math.fsum(lst), 3),
            ("numpy.sum", "pairwise, SIMD", lambda: float(a.sum()), 5),
            ("Numba loop", "LLVM JIT, double", lambda: nb_sum(a), 5),
            ("ctypes C double", "native, SSE2 double", lambda: C.c_sum(p, N), 5),
            ("ctypes C long double", "native, x87 80 bit", lambda: C.c_sum_ld(p, N), 5),
            ("cffi C long double", "native, x87 80 bit", lambda: CF.c_sum_ld(cp, N), 5),
            ("direct SSE2 code", "machine code, 53 bit", lambda: F.sse_sum(p, N), 5),
            ("direct x87 code", "machine code, 64 bit", lambda: F.x87_sum(p, N), 5),
        ]
        for name, kind, fn, reps in meths:
            v = fn(); t = best_time(fn, reps)
            rows.append(dict(dataset=dname, method=name, kind=kind, value=repr(v), abs_error=float(abs(Fraction(v) - Fraction(ref))),
                             ulp_error=float(ulp_err(v, ref)), ns_per_element=1e9 * t / N))
        print("P1", dname, "done", flush=True)
    R["p1"] = rows
    import pandas as pd
    df = pd.DataFrame(rows); df.to_csv(f"{OUT}/py_p1_summation.csv", index=False)
    return df

# ------------------------------------------------------------------ P2 variance vs conditioning
def exact_var(a):
    fr = [x.as_integer_ratio() for x in a.tolist()]
    E = max(d for _, d in fr).bit_length() - 1
    ints = [n << (E - (d.bit_length() - 1)) for n, d in fr]
    n = len(ints); S1 = sum(ints); S2 = sum(i * i for i in ints)
    return Fraction(n * S2 - S1 * S1, n * (n - 1) * (1 << (2 * E)))

@numba.njit
def nb_welford(a):
    m = 0.0; s = 0.0; k = 0
    for x in a:
        k += 1; d = x - m; m += d / k; s += d * (x - m)
    return s / (k - 1)

def p2():
    n = 100_000; rows = []
    z = rng.standard_normal(n)
    for lk in range(0, 19):
        M = 10 ** (lk / 2); a = M + z  # kappa = mean^2 / var ~ 10^lk
        ref = exact_var(a); p = F.as_pointer(a); kappa = float(Fraction(a.mean()) ** 2 / ref)
        meth = {"double, one pass (C)": C.c_var_naive(p, n), "x87 80 bit, one pass (direct)": F.x87_var(p, n),
                "long double, one pass (C)": C.c_var_naive_ld(p, n), "Welford, double (Numba)": nb_welford(a),
                "numpy.var two pass": float(a.var(ddof=1))}
        for k, v in meth.items():
            rel = float(abs(Fraction(v) - ref) / ref)
            rows.append(dict(log10_kappa=math.log10(kappa), method=k, variance=v, exact=float(ref), rel_error=rel))
    import pandas as pd
    df = pd.DataFrame(rows); df.to_csv(f"{OUT}/py_p2_variance.csv", index=False)
    fig, ax = plt.subplots(figsize=(4.4, 3.0))
    sty = {"double, one pass (C)": ("o", "--"), "x87 80 bit, one pass (direct)": ("s", "-"), "long double, one pass (C)": ("x", ":"),
           "Welford, double (Numba)": ("^", "-."), "numpy.var two pass": ("d", (0, (1, 1)))}
    for k, s in df.groupby("method", sort=False):
        ax.plot(s.log10_kappa, np.clip(s.rel_error, 1e-17, 10), marker=sty[k][0], ls=sty[k][1], color="black", ms=3, lw=1, label=k)
    ax.set_yscale("log"); ax.set_xlabel("log10 of condition number, mean squared / variance"); ax.set_ylabel("Relative error of variance")
    for x, lab in [(math.log10(310150 ** 2 / 300 ** 2), "temp. in mK"), (math.log10(8.64e10 ** 2 / 1e3 ** 2), "time in µs")]:
        ax.axvline(x, color="grey", lw=0.6, ls=":"); ax.text(x, 3, lab, fontsize=6.5, ha="center", rotation=90, va="top")
    ax.legend(fontsize=6); fig.tight_layout(); fig.savefig(f"{OUT}/py_fig_variance.png", dpi=300); plt.close(fig)
    print("P2 done", flush=True)
    return df

# ------------------------------------------------------------------ P3 rounding control
def cg(age, wt, scr, female):
    v = (140.0 - age) * wt / (72.0 * scr)
    return v * 0.85 if female else v

def cg_exact(age, wt, scr, female):
    v = (Fraction(140) - Fraction(age)) * Fraction(wt) / (Fraction(72) * Fraction(scr))
    return v * Fraction(0.85) if female else v

def bsa(h, w): return math.sqrt(h * w / 3600.0)

def cg_interval(age, wt, scr, female):
    """Correct enclosure: every operation rounded in the direction that keeps the bound."""
    with F.rounding(F.ROUND_DOWN):
        num_lo = (140.0 - age) * wt
    with F.rounding(F.ROUND_UP):
        num_hi = (140.0 - age) * wt; den_hi = 72.0 * scr
    with F.rounding(F.ROUND_DOWN):
        den_lo = 72.0 * scr; lo = num_lo / den_hi
        if female: lo = lo * 0.85
    with F.rounding(F.ROUND_UP):
        hi = num_hi / den_lo
        if female: hi = hi * 0.85
    return lo, hi

def p3():
    n = 100_000
    age = rng.integers(18, 95, n).astype(float); wt = np.round(rng.normal(72, 15, n).clip(35, 180), 1)
    scr = np.round(rng.lognormal(0.0, 0.35, n).clip(0.3, 8), 2); fem = rng.random(n) < 0.5; ht = np.round(rng.normal(168, 10, n).clip(140, 205), 1)
    A, W, S, G, H = age.tolist(), wt.tolist(), scr.tolist(), fem.tolist(), ht.tolist()
    res = {}
    for mode, name in ((F.ROUND_NEAREST, "nearest"), (F.ROUND_DOWN, "down"), (F.ROUND_UP, "up")):
        with F.rounding(mode):
            c = [cg(A[i], W[i], S[i], G[i]) for i in range(n)]
            b = [bsa(H[i], W[i]) for i in range(n)]
            nb_ = np.sqrt(ht * wt / 3600.0)
        res[name] = (c, b, nb_)
    iv = [cg_interval(A[i], W[i], S[i], G[i]) for i in range(n)]
    enc_iv = sum(Fraction(iv[i][0]) <= cg_exact(A[i], W[i], S[i], G[i]) <= Fraction(iv[i][1]) for i in range(2000))
    width_iv = [(iv[i][1] - iv[i][0]) / math.ulp(res["nearest"][0][i]) for i in range(n)]
    t_near = best_time(lambda: [cg(A[i], W[i], S[i], G[i]) for i in range(n)], 3)
    t_iv = best_time(lambda: [cg_interval(A[i], W[i], S[i], G[i]) for i in range(n)], 3)
    enc_cg = sum(Fraction(res["down"][0][i]) <= cg_exact(A[i], W[i], S[i], G[i]) <= Fraction(res["up"][0][i]) for i in range(2000))
    mpmath.mp.prec = 200
    enc_b = sum(mpmath.mpf(res["down"][1][i]) <= mpmath.sqrt(mpmath.mpf(H[i]) * mpmath.mpf(W[i]) / 3600) <= mpmath.mpf(res["up"][1][i]) for i in range(2000))
    width_cg = [ (res["up"][0][i] - res["down"][0][i]) / math.ulp(res["nearest"][0][i]) for i in range(n)]
    width_b = [ (res["up"][1][i] - res["down"][1][i]) / math.ulp(res["nearest"][1][i]) for i in range(n)]
    np_changes = float(np.mean(res["up"][2] != res["down"][2]))
    # compile time constant folding versus run time evaluation
    def folded(): return 1.0 / 3.0
    x, y = 1.0, 3.0
    with F.rounding(F.ROUND_UP):
        rt_up = x / y; ct_up = folded(); ev_up = eval("1.0/3.0"); s_up = math.sqrt(2.0)
    with F.rounding(F.ROUND_DOWN):
        rt_dn = x / y; ct_dn = folded(); s_dn = math.sqrt(2.0)
    buf = io.StringIO(); dis.dis(folded, file=buf)
    out = dict(n=n, cg_enclosed_of_2000=int(enc_cg), cg_interval_enclosed_of_2000=int(enc_iv),
               cg_interval_width_ulps_mean=float(np.mean(width_iv)), cg_interval_width_ulps_max=float(np.max(width_iv)),
               time_nearest_us_per_patient=1e6 * t_near / n, time_interval_us_per_patient=1e6 * t_iv / n, bsa_enclosed_of_2000=int(enc_b),
               cg_width_ulps_mean=float(np.mean(width_cg)), cg_width_ulps_max=float(np.max(width_cg)),
               bsa_width_ulps_mean=float(np.mean(width_b)), bsa_width_ulps_max=float(np.max(width_b)),
               numpy_sqrt_differs_up_vs_down_share=np_changes,
               runtime_up=rt_up.hex(), runtime_down=rt_dn.hex(), folded_up=ct_up.hex(), folded_down=ct_dn.hex(), eval_up=ev_up.hex(),
               sqrt2_up=s_up.hex(), sqrt2_down=s_dn.hex(), dis_folded=buf.getvalue(),
               cg_share_up_differs=float(np.mean(np.array(res["up"][0]) != np.array(res["down"][0]))),
               mxcsr_after=hex(F.get_mxcsr()))
    R["p3"] = out; print("P3 done", out["cg_enclosed_of_2000"], out["bsa_enclosed_of_2000"], flush=True)
    return out

# ------------------------------------------------------------------ P4 exception flags
def p4():
    rows = []
    def probe(label, py_fn, np_fn, direct_fn):
        def run(fn):
            if fn is None: return "n/a", ""
            F.clear_all_flags()
            try:
                with np.errstate(all="ignore"):
                    v = fn()
                res = repr(v)
            except Exception as e:
                res = type(e).__name__
            fl = ", ".join(f for f in F.raised_flags() if f != "inexact")
            return res, fl
        for path, fn in (("Python float", py_fn), ("NumPy", np_fn), ("direct SSE2", direct_fn)):
            r, fl = run(fn)
            rows.append(dict(case=label, path=path, result=r, hardware_flags=fl or "none"))
    w0, h = 0.0, 1.7
    probe("BMI with weight recorded as 0 kg, divided the wrong way: height / weight", lambda: h / w0, lambda: np.float64(h) / np.float64(w0), lambda: F.sse_div(h, w0))
    probe("0 / 0 (missing value coded as zero)", lambda: w0 / w0, lambda: np.float64(w0) / np.float64(w0), lambda: F.sse_div(w0, w0))
    big = 1e200
    tiny = 1e-200
    probe("Overflow: product of two large intermediate values", lambda: big * big, lambda: np.float64(big) * np.float64(big), lambda: F.sse_mul(big, big))
    probe("Underflow: product of two tiny likelihoods", lambda: tiny * tiny, lambda: np.float64(tiny) * np.float64(tiny), lambda: F.sse_mul(tiny, tiny))
    probe("Underflow, constants folded by the compiler: 1e-200 * 1e-200", lambda: 1e-200 * 1e-200, None, None)
    probe("Square root of a negative corrected value", lambda: math.sqrt(-4.0), lambda: np.sqrt(np.float64(-4.0)), lambda: F.x87_fsqrt(-4.0))
    probe("exp(1000) in a logistic risk model", lambda: math.exp(1000.0), lambda: np.exp(np.float64(1000.0)), None)
    import pandas as pd
    df = pd.DataFrame(rows); df.to_csv(f"{OUT}/py_p4_flags.csv", index=False); print("P4 done", flush=True)
    return df

# ------------------------------------------------------------------ P5 hardware transcendental accuracy
def p5():
    mpmath.mp.prec = 300; rows = []
    xs = [("pi", math.pi), ("2 pi", 2 * math.pi), ("10 pi", 10 * math.pi), ("1000 pi", 1000 * math.pi), ("1e6", 1e6), ("1e15", 1e15),
          ("0.5", 0.5), ("1", 1.0), ("100", 100.0)]
    for lab, x in xs:
        tr = mpmath.sin(mpmath.mpf(x)); u = math.ulp(float(tr))
        e_hw = float(abs(mpmath.mpf(F.x87_fsin(x)) - tr) / u); e_lib = float(abs(mpmath.mpf(math.sin(x)) - tr) / u)
        rows.append(dict(x_label=lab, x=x, true_sin=float(tr), x87_fsin=F.x87_fsin(x), libm_sin=math.sin(x), x87_ulp_error=e_hw, libm_ulp_error=e_lib))
    # sweep near pi
    ks = np.linspace(1, 400, 400); sweep = []
    for k in ks:
        x = float(k) * math.pi; tr = mpmath.sin(mpmath.mpf(x)); u = math.ulp(float(tr))
        sweep.append((x, float(abs(mpmath.mpf(F.x87_fsin(x)) - tr) / u), float(abs(mpmath.mpf(math.sin(x)) - tr) / u)))
    sw = np.array(sweep)
    vs = rng.uniform(0, 1e6, 1_000_000); bad = sum(F.x87_fsqrt(v) != math.sqrt(v) for v in vs.tolist())
    R["fsqrt_mismatch_of_1e6"] = int(bad)
    sq = max(float(abs(mpmath.mpf(F.x87_fsqrt(v)) - mpmath.sqrt(mpmath.mpf(v))) / math.ulp(math.sqrt(v))) for v in rng.uniform(0, 1e6, 2000))
    fig, ax = plt.subplots(figsize=(4.4, 2.8))
    ax.semilogy(sw[:, 0], np.maximum(sw[:, 1], 1e-2), ".", color="black", ms=2.5, label="x87 FSIN instruction")
    ax.semilogy(sw[:, 0], np.maximum(sw[:, 2], 1e-2), "x", color="grey", ms=2.5, label="math.sin (libm)")
    ax.set_xlabel("x, nearest double to k times pi"); ax.set_ylabel("Error in units in the last place"); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(f"{OUT}/py_fig_fsin.png", dpi=300); plt.close(fig)
    import pandas as pd
    df = pd.DataFrame(rows); df.to_csv(f"{OUT}/py_p5_fsin.csv", index=False)
    R["p5"] = dict(fsin_sweep_max_ulp=float(sw[:, 1].max()), fsin_sweep_median_ulp=float(np.median(sw[:, 1])), libm_sweep_max_ulp=float(sw[:, 2].max()), fsqrt_max_ulp=sq)
    print("P5 done", R["p5"], flush=True)
    return df

# ------------------------------------------------------------------ P6 call overhead and batching
def p6():
    x = 2.5; N = 200_000; rows = []
    nb_nop = numba.njit(lambda v: v); nb_nop(1.0)
    cands = [("math.fabs (built in C function)", lambda: math.fabs(x)), ("ctypes, injected machine code", lambda: F.nop_ret(x)),
             ("ctypes, shared library", lambda: C.c_nop(x)), ("cffi ABI mode, shared library", lambda: CF.c_nop(x)),
             ("Numba compiled function", lambda: nb_nop(x))]
    for name, fn in cands:
        t = best_time(fn, 5, N); rows.append(dict(path=name, ns_per_call=1e9 * t))
    import pandas as pd
    calls = pd.DataFrame(rows); calls.to_csv(f"{OUT}/py_p6_calls.csv", index=False)
    # elementwise sqrt over n patients: per element call versus one batch call
    brow = []
    for n in (10, 100, 1000, 10_000, 100_000, 1_000_000):
        a = rng.uniform(1, 4, n); lst = a.tolist()
        t1 = best_time(lambda: [F.x87_fsqrt(v) for v in lst], 3)
        t2 = best_time(lambda: [math.sqrt(v) for v in lst], 3)
        t3 = best_time(lambda: np.sqrt(a), 5)
        brow.append(dict(n=n, per_call_direct_ns=1e9 * t1 / n, math_sqrt_loop_ns=1e9 * t2 / n, numpy_batch_ns=1e9 * t3 / n))
    B = pd.DataFrame(brow); B.to_csv(f"{OUT}/py_p6_batch.csv", index=False)
    fig, ax = plt.subplots(figsize=(4.4, 2.8))
    ax.loglog(B.n, B.per_call_direct_ns, "o--", color="black", ms=3, label="direct FSQRT, one ctypes call per value")
    ax.loglog(B.n, B.math_sqrt_loop_ns, "s:", color="black", ms=3, label="math.sqrt in a Python loop")
    ax.loglog(B.n, B.numpy_batch_ns, "^-", color="black", ms=3, label="numpy.sqrt on the whole array")
    ax.set_xlabel("Number of patients"); ax.set_ylabel("Time per value (ns)"); ax.legend(fontsize=6.5)
    fig.tight_layout(); fig.savefig(f"{OUT}/py_fig_batch.png", dpi=300); plt.close(fig)
    print("P6 done", flush=True)
    return calls, B

if __name__ == "__main__":
    t0 = time.time()
    env = dict(python=sys.version.split()[0], numpy=np.__version__, numba=numba.__version__, cffi=cffi.__version__,
               cpu=[l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0], machine=platform.machine())
    p1(); p2(); p3(); p4(); p5(); p6()
    R["env"] = env; R["runtime_s"] = time.time() - t0
    json.dump(R, open(f"{OUT}/py_summary.json", "w"), indent=1, default=str)
    print("DONE", R["runtime_s"])

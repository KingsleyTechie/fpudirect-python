/* fpumed.c: native helpers called from Python (ctypes, cffi) and Java (FFM, JNI).
   Build: gcc -O2 -fPIC -shared -o libfpumed.so fpumed.c -lm */
#include <fenv.h>
#include <math.h>

double c_sum(const double *a, long n) {            /* double accumulator (SSE2) */
    double s = 0.0;
    for (long i = 0; i < n; i++) s += a[i];
    return s;
}
double c_sum_ld(const double *a, long n) {         /* long double: x87 80-bit on x86-64 */
    long double s = 0.0L;
    for (long i = 0; i < n; i++) s += a[i];
    return (double)s;
}
double c_var_naive(const double *a, long n) {      /* one pass textbook variance, double */
    double s = 0.0, q = 0.0;
    for (long i = 0; i < n; i++) { s += a[i]; q += a[i] * a[i]; }
    return (q - s * s / n) / (n - 1);
}
double c_var_naive_ld(const double *a, long n) {   /* same formula, long double */
    long double s = 0.0L, q = 0.0L;
    for (long i = 0; i < n; i++) { long double x = a[i]; s += x; q += x * x; }
    return (double)((q - s * s / n) / (n - 1));
}
int  c_set_round(int mode) { return fesetround(mode); }   /* FE_TONEAREST=0, FE_DOWNWARD=0x400, FE_UPWARD=0x800, FE_TOWARDZERO=0xc00 */
int  c_get_round(void)     { return fegetround(); }
int  c_test_except(void)   { return fetestexcept(FE_ALL_EXCEPT); }  /* FE_INVALID=1, FE_DIVBYZERO=4, FE_OVERFLOW=8, FE_UNDERFLOW=16, FE_INEXACT=32 */
void c_clear_except(void)  { feclearexcept(FE_ALL_EXCEPT); }
double c_nop(double x)     { return x; }

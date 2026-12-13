"""Beta-posterior scoring from the building-blocks spec (stdlib only).

score = (a0 + s) / (a0 + b0 + s + f); rank = Beta^-1(0.10; a0 + s, b0 + f)
with a0 = k*P, b0 = k*(1-P), P = public-evidence prior, k = 10.
"""
import math

K_PRIOR = 10.0
RANK_QUANTILE = 0.10


def _betacf(a, b, x, itmax=200, eps=3e-14):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    bt = math.exp(lbt)
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1 - x) / b


def betaincinv(a, b, p, tol=1e-9):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if betainc(a, b, mid) < p:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def posterior(prior_p, s=0.0, f=0.0, k=K_PRIOR, q=RANK_QUANTILE):
    """Return (alpha0, beta0, score, rank_lower_bound)."""
    p = min(max(prior_p, 0.01), 0.99)
    a0, b0 = k * p, k * (1 - p)
    score = (a0 + s) / (a0 + b0 + s + f)
    return a0, b0, score, betaincinv(a0 + s, b0 + f, q)

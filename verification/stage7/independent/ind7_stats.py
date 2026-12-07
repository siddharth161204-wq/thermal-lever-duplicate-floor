"""Independent checker of Stage 7: this checker's own implementations of the registered statistical functions.

- lognormal_shape(m, q): D61's log-normal for |e| with the floor's mean m and 95th percentile q (smaller root).
- power_t(df, nc): two-sided 5 % power of a t test with df degrees of freedom at noncentrality nc, computed by
  quadrature over the chi distribution of the standard deviation (not scipy's noncentral t), and the normal test
  for df = inf.
- power_n(n, delta, sd): Stage 4's paired t-test power at n pairs (df n - 1, nc sqrt(n) delta / sd).
- n_required(delta, sd): the smallest n >= 2 with power >= 0.80 (None when delta <= 0).
- nc_needed(df): the noncentrality at which power_t(df, nc) = 0.80.
The study's own functions (src/stage4/experiment.py, src/stage5/s5_power.py) are compared with these in
ind7_selfcheck.py, run in a separate process; they are not used here.
"""
import math

import numpy as np
from scipy import integrate, optimize, special, stats

ALPHA, POWER = 0.05, 0.80
Z95 = float(special.ndtri(0.95))
Z975 = float(special.ndtri(1.0 - ALPHA / 2.0))


def lognormal_shape(m, q):
    """|e| log-normal with mean m and 95th percentile q: sigma^2 / 2 - z sigma + ln(q / m) = 0, smaller root;
    mu = ln m - sigma^2 / 2; sd(e) = sqrt(E e^2) = exp(mu + sigma^2)."""
    L = math.log(q / m)
    disc = Z95 * Z95 - 2.0 * L
    if disc < 0:
        raise ValueError("no log-normal has this mean and 95th percentile")
    sigma = Z95 - math.sqrt(disc)
    mu = math.log(m) - 0.5 * sigma * sigma
    return {"mu": mu, "sigma": sigma, "sd_e": math.exp(mu + sigma * sigma),
            "mean_check": math.exp(mu + 0.5 * sigma * sigma), "p95_check": math.exp(mu + Z95 * sigma)}


def _t_crit(df):
    return float(stats.t.isf(ALPHA / 2.0, df))


def power_normal(nc):
    nc = abs(nc)
    return float(special.ndtr(nc - Z975) + special.ndtr(-nc - Z975))


def power_t(df, nc):
    """Two-sided power: E_U[Phi(nc - tc U) + Phi(-nc - tc U)], U = sqrt(V / df), V chi-square with df degrees of
    freedom. The density of U is proportional to exp(g(u)), g(u) = (df - 1) ln u - df (u^2 - 1) / 2 (referred to
    u = 1 so that it stays of order one near its peak at every df); the expectation is the ratio of two quadratures,
    so the normalising constant, which loses precision at large df, never enters."""
    if math.isinf(df):
        return power_normal(nc)
    nc = abs(nc)
    tc = _t_crit(df)

    def g(u):
        if df == 1:
            return -0.5 * (u - 1.0) * (u + 1.0)
        return (df - 1.0) * math.log1p(u - 1.0) - 0.5 * df * (u - 1.0) * (u + 1.0)

    def dens(u):
        if u <= 0.0:
            return 0.0
        return math.exp(g(u))

    def num(u):
        d = dens(u)
        if d == 0.0:
            return 0.0
        return d * (special.ndtr(nc - tc * u) + special.ndtr(-nc - tc * u))

    if df <= 200:
        mode = math.sqrt((df - 1.0) / df) if df > 1 else 0.0
        pieces = [(0.0, mode), (mode, mode + 4.0), (mode + 4.0, np.inf)] if mode > 0 else [(0.0, 4.0), (4.0, np.inf)]
    else:
        sd = 1.0 / math.sqrt(2.0 * df)
        lo, hi = max(1e-12, 1.0 - 60.0 * sd), 1.0 + 60.0 * sd
        grid = [lo] + [1.0 + k * sd for k in (-20, -8, -3, 0, 3, 8, 20)] + [hi]
        grid = sorted(set(min(max(x, lo), hi) for x in grid))
        pieces = list(zip(grid[:-1], grid[1:]))
    tn = td = 0.0
    for a, b in pieces:
        tn += integrate.quad(num, a, b, epsabs=1e-18, epsrel=2e-14, limit=400)[0]
        td += integrate.quad(dens, a, b, epsabs=1e-18, epsrel=2e-14, limit=400)[0]
    return float(tn / td)


def power_n(n, delta, sd):
    return power_t(n - 1, math.sqrt(n) * delta / sd)


def n_required(delta, sd):
    """Smallest integer n >= 2 with power_n(n) >= 0.80 (power rises with n); None if delta <= 0."""
    if not (delta > 0) or not math.isfinite(delta):
        return None
    if power_n(2, delta, sd) >= POWER:
        return 2
    lo, hi = 2, 4
    while power_n(hi, delta, sd) < POWER:
        lo, hi = hi, hi * 2
        if hi > 2 ** 62:
            raise ValueError("n_required: no n found")
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if power_n(mid, delta, sd) >= POWER:
            hi = mid
        else:
            lo = mid
    return hi


_NC_CACHE = {}


def nc_needed(df):
    """Noncentrality at which the two-sided 5 % test with df degrees of freedom has power 0.80."""
    if df in _NC_CACHE:
        return _NC_CACHE[df]
    g = lambda nc: power_t(df, nc) - POWER
    hi = 3.0
    while g(hi) < 0:
        hi *= 2.0
    root = optimize.brentq(g, 0.0, hi, xtol=1e-15, rtol=1e-15, maxiter=500)
    _NC_CACHE[df] = root
    return root


def detectable_within(sd_e, dT, df):
    """Detectable |s| of the slope through the origin of d on dT: nc_needed(df) sd(e) / sqrt(sum dT^2) (D105 (1))."""
    S = float(np.dot(dT, dT))
    return nc_needed(df) * sd_e / math.sqrt(S)


def detectable_between(sd_e, dT, df):
    """Detectable |s| of a between-pack lever over dT with two cells a pack: nc_needed(df) (sd(e) / sqrt 2) / dT (D105 (2))."""
    return nc_needed(df) * (sd_e / math.sqrt(2.0)) / dT


class WithinSim:
    """10,000 synthetic datasets at the three held-apart packs' dT (25, 25, 12.5 K), e drawn from Stage 4's
    log-normal shape with a random sign; the least-squares slope through the origin, t with n - 1 = 2 degrees of
    freedom, two-sided at 5 %. The residual part of the statistic does not depend on s, so one set of draws serves
    every s; the simulated detectable |s| is found by bisection (this checker's own code, D105 (1))."""

    def __init__(self, dT, mu, sigma, rng, n_sets=10_000):
        dT = np.asarray(dT, dtype=float)
        n = len(dT)
        mag = np.exp(mu + sigma * rng.standard_normal((n_sets, n)))
        sign = np.where(rng.random((n_sets, n)) < 0.5, -1.0, 1.0)
        e = sign * mag
        S = float(dT @ dT)
        self.b_e = e @ dT / S                         # slope of the noise alone
        resid = e - self.b_e[:, None] * dT[None, :]   # residuals do not depend on s
        s_r = np.sqrt((resid ** 2).sum(axis=1) / (n - 1))
        self.crit = _t_crit(n - 1) * s_r / math.sqrt(S)

    def power(self, s):
        b = s + self.b_e
        return float(np.mean(np.abs(b) > self.crit))

    def detectable(self, s_hi):
        lo, hi = 0.0, s_hi
        while self.power(hi) < POWER:
            lo, hi = hi, 2.0 * hi
        while hi - lo > 1e-7 * hi:
            mid = 0.5 * (lo + hi)
            if self.power(mid) >= POWER:
                hi = mid
            else:
                lo = mid
        return hi

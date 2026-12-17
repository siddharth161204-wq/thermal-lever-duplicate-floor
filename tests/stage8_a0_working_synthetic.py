#!/usr/bin/env python3
"""Stage 8, Part A0: checks of the working values' own arithmetic (src/stage8/a0_working.py), on made-up numbers.

Usage: python3 tests/stage8_a0_working_synthetic.py     (prints one line a check and ALL OK, or stops)
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src", "stage8"))
import a0_working as W  # noqa: E402


def near(a, b, tol=1e-12):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def main():
    # 1. the mean of 1 - exp(-t / tau) over a discharge of length T
    assert near(W.transient_factor(1000.0, 1e-9), 1.0, 1e-9)
    assert near(W.transient_factor(1000.0, 1000.0), 1.0 - (1.0 - math.exp(-1.0)))
    assert W.transient_factor(1000.0, 1e9) < 1e-5
    n, s = 200000, 0.0
    for k in range(n):
        s += 1.0 - math.exp(-(k + 0.5) * 3000.0 / n / 700.0)
    assert near(W.transient_factor(3000.0, 700.0), s / n, 1e-9)
    print("1 transient factor: ok")

    # 2. the binomial tail and the smallest count that chance reaches with probability below 5 %
    assert near(W.binom_tail(4, 0.5, 0), 1.0) and near(W.binom_tail(4, 0.5, 4), 1 / 16) and near(W.binom_tail(4, 0.5, 3), 5 / 16)
    assert near(W.binom_tail(3, 0.25, 2), 3 * 0.25 ** 2 * 0.75 + 0.25 ** 3)
    assert W.chance_count(4, 0.5) is None                      # even 4 of 4 has probability 1/16 > 5 %
    assert W.chance_count(5, 0.5) == 5                         # 1/32 < 5 %, 6/32 is not
    k = W.chance_count(54, 0.25)
    assert W.binom_tail(54, 0.25, k) < 0.05 <= W.binom_tail(54, 0.25, k - 1)
    print("2 binomial tail and chance count: ok")

    # 3. range over the sample standard deviation of four values, three patterns
    r = W.range_over_sd()
    assert near(r["two_and_two"], math.sqrt(3.0)) and near(r["ends_and_two_at_the_mean"], math.sqrt(6.0))
    assert near(r["evenly_spaced"], 6.0 / math.sqrt(20.0 / 3.0))
    print("3 range over standard deviation: ok")

    # 4. the thermal share and the spread at which it reaches a level
    sd_e = 0.0445
    v = 0.030811
    sh = W.share(-3.58, v, sd_e)
    assert near(sh, (0.0358 ** 2 * v) / (0.0358 ** 2 * v + sd_e ** 2 / 2))
    sd_T = W.sd_T_at_share(-3.58, sd_e, 0.05)
    assert near(W.share(-3.58, sd_T ** 2, sd_e), 0.05)
    assert near(W.population_sd_over_range()["evenly_spaced"], math.sqrt(5.0) / 6.0)
    assert near(W.population_sd_over_range()["two_and_two"], 0.5)
    off = W.offsets_even(0.471)
    assert near(off[0], -0.2355) and near(off[1], -0.0785) and near(sum(off), 0.0) and near(max(off) - min(off), 0.471)
    print("4 thermal share and offsets: ok")

    # 5. the response of the four-cell row to one cell's heat: symmetric in position, and the row sums give the
    #    rise under equal heat
    G = W.row_response(25.0, 10.0, 0.35)
    assert len(G) == 4 and all(len(g) == 4 for g in G)
    assert near(G[0][0], G[3][3], 1e-6) and near(G[1][1], G[2][2], 1e-6) and near(G[0][1], G[3][2], 1e-6)
    assert G[0][0] > G[0][1] > G[0][2] > G[0][3] > 0.0
    print("5 response of the row: ok")
    print("ALL OK")


if __name__ == "__main__":
    main()

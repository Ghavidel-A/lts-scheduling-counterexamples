#!/usr/bin/env python3
"""
LTS (Linear Task Scheduling) simulator + falsification search.

Model: m identical processors, synchronous periodic tasks, implicit deadlines,
integer time, preemption/migration free. Task = (C, T), D = T.

Priority (paper Eq. 8, verified against the paper's worked numbers):
    P_i(t) = u + u(1-u)*s - k*(1-u),   s = t mod T,  k = units executed in current job
           = u + (1-u) * (u*s - k)      <- u + (1-u)*lag, lag = fluid share - actual
Zero-laxity (time-to-deadline - remaining == 0) => P = +inf.
Exact integer arithmetic: P = (C*T + (T-C)*(C*s - k*T)) / T^2.

Usage:
    python3 lts_sim.py exhaustive --m 2 --maxT 8 --n 3 4
    python3 lts_sim.py random --m 4 --trials 200000 --maxT 20
    python3 lts_sim.py check "(1,3),(3,4),(5,6)" --m 2
"""
import sys, argparse, random, itertools
from fractions import Fraction
from math import gcd
from functools import reduce


def lcm(a, b):
    return a * b // gcd(a, b)


INF = None  # sentinel handled in sort key


def simulate(tasks, m, tie="index", rng=None, trace=False):
    """Return None if schedulable over one hyperperiod, else (time, task_index).
    tie: 'index' | 'rev' | 'rand' | 'lowT' | 'highT' | 'running' (prefer running task)."""
    n = len(tasks)
    H = reduce(lcm, (T for _, T in tasks))
    rem = [0] * n
    done = [0] * n  # k: units executed in current job
    prev = set()
    log = []
    for t in range(H + 1):
        for i, (C, T) in enumerate(tasks):
            if t % T == 0:
                if rem[i] > 0:
                    return (t, i, log)
                rem[i] = C
                done[i] = 0
        if t == H:
            break
        keyed = []
        for i, (C, T) in enumerate(tasks):
            if rem[i] == 0:
                continue
            s = t % T
            lax = (T - s) - rem[i]
            if lax < 0:
                return (t, i, log)  # already infeasible for this task
            if lax == 0:
                p = Fraction(10 ** 9)  # +infinity
            else:
                p = Fraction(C * T + (T - C) * (C * s - done[i] * T), T * T)
            if tie == "index":
                tb = i
            elif tie == "rev":
                tb = -i
            elif tie == "rand":
                tb = rng.random()
            elif tie == "lowT":
                tb = (T, i)
            elif tie == "highT":
                tb = (-T, i)
            elif tie == "running":
                tb = (0 if i in prev else 1, i)
            else:
                raise ValueError(tie)
            keyed.append((-p, tb, i))
        keyed.sort()
        chosen = [i for _, _, i in keyed[:m]]
        if trace:
            log.append((t, chosen))
        for i in chosen:
            rem[i] -= 1
            done[i] += 1
        prev = set(chosen)
    return None


TIES = ["index", "rev", "lowT", "highT", "running"]


def fails_any_tie(tasks, m, extra_rand=3, seed=0):
    rng = random.Random(seed)
    for tie in TIES:
        r = simulate(tasks, m, tie)
        if r:
            return tie, r
    for _ in range(extra_rand):
        r = simulate(tasks, m, "rand", rng)
        if r:
            return "rand", r
    return None


def util(tasks):
    return sum(Fraction(C, T) for C, T in tasks)


def exhaustive(m, maxT, ns, minU_frac=Fraction(0), include_tiebreak=True, limit_print=10):
    task_pool = [(C, T) for T in range(2, maxT + 1) for C in range(1, T + 1)]
    total = fails = 0
    shown = 0
    for n in ns:
        for combo in itertools.combinations_with_replacement(task_pool, n):
            U = util(combo)
            if U > m or U < minU_frac * m:
                continue
            total += 1
            res = fails_any_tie(list(combo), m) if include_tiebreak else simulate(list(combo), m)
            if res:
                fails += 1
                if shown < limit_print:
                    shown += 1
                    print(f"MISS  m={m} U={float(U):.4f} tasks={list(combo)} -> {res[0] if include_tiebreak else ''} {res[1][:2] if include_tiebreak else res[:2]}")
    print(f"[exhaustive m={m} maxT={maxT} n={ns}] tested={total} missed={fails}")
    return total, fails


def uunifast_discard(n, U, maxT, rng, exact_full=False):
    """Random integer taskset with total utilisation <= U (=U when exact_full and achievable)."""
    for _ in range(1000):
        us = []
        s = U
        for i in range(1, n):
            nxt = s * rng.random() ** (1.0 / (n - i))
            us.append(s - nxt)
            s = nxt
        us.append(s)
        if any(u > 1 for u in us):
            continue
        tasks = []
        for u in us:
            T = rng.choice([p for p in (2,3,4,5,6,8,9,10,12,15,16,18,20,24,30,36,40,48,60) if p <= maxT])
            C = max(1, min(T, round(u * T)))
            tasks.append((C, T))
        return tasks
    return None


def random_search(m, trials, maxT, seed=1, nmax=None):
    rng = random.Random(seed)
    nmax = nmax or 3 * m + 2
    tested = fails = 0
    for _ in range(trials):
        n = rng.randint(m + 1, nmax)
        tasks = uunifast_discard(n, m, maxT, rng)
        if not tasks:
            continue
        if reduce(lcm, (T for _, T in tasks)) > 720:
            continue
        U = util(tasks)
        # keep only U in (m - 0.5, m]  : the hard region
        if U > m or U < m - Fraction(1, 2):
            continue
        tested += 1
        r = fails_any_tie(tasks, m)
        if r:
            fails += 1
            if fails <= 10:
                print(f"MISS m={m} U={float(U):.4f} tasks={tasks} tie={r[0]} at t={r[1][0]} task={r[1][1]}")
    print(f"[random m={m} maxT={maxT}] tested={tested} missed={fails}")


def parse_tasks(s):
    s = s.replace(" ", "")
    return [tuple(map(int, x.strip("()").split(","))) for x in s.split("),(")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("exhaustive")
    a.add_argument("--m", type=int, default=2)
    a.add_argument("--maxT", type=int, default=6)
    a.add_argument("--n", type=int, nargs="+", default=[3, 4])
    a.add_argument("--minU", type=float, default=0.0, help="min U/m as fraction")
    a.add_argument("--notie", action="store_true", help="index tie-break only")
    r = sub.add_parser("random")
    r.add_argument("--m", type=int, default=2)
    r.add_argument("--trials", type=int, default=20000)
    r.add_argument("--maxT", type=int, default=20)
    r.add_argument("--seed", type=int, default=1)
    c = sub.add_parser("check")
    c.add_argument("tasks")
    c.add_argument("--m", type=int, default=2)
    args = ap.parse_args()
    if args.cmd == "exhaustive":
        exhaustive(args.m, args.maxT, args.n, Fraction(args.minU).limit_denominator(1000), not args.notie)
    elif args.cmd == "random":
        random_search(args.m, args.trials, args.maxT, args.seed)
    else:
        ts = parse_tasks(args.tasks)
        print("U =", float(util(ts)))
        for tie in TIES:
            print(tie, simulate(ts, args.m, tie, trace=False))

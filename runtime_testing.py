"""
Runtime testing: measured time vs the time the theory formula predicts for the same data.

For each function, the formula's constant c is taken from the smallest input:
    c = measured time / formula value   (smallest input)
    predicted time = c * formula value   (every input)
If the formula is right, measured / predicted stays close to 1.0 as the input grows.

Run from the repo root:  python3 runtime_testing.py
"""
import math
import sys
import timeit

sys.dont_write_bytecode = True
from graph import build_graph, topological_sort
from loader import Program, read_program_file
from planner import Student, check_rank, needed_courses, plan_semesters


def best(fn):
    """Fastest time of one call, in seconds."""
    t = timeit.Timer(fn)
    n, _ = t.autorange()
    return min(t.repeat(repeat=3, number=n)) / n


def copies(courses, pairs, m):
    """m separate copies of a course map: a bigger input with the same shape."""
    cs = [f"{c}#{i}" for i in range(m) for c in courses]
    ps = [[f"{a}#{i}", f"{b}#{i}"] for i in range(m) for a, b in pairs]
    return cs, ps


def report(name, formula, rows):
    """rows = [(V, E, S, measured seconds, formula value)]"""
    c = rows[0][3] / rows[0][4]
    print(f"\n{name}   theory: {formula}")
    print(f"{'V':>7} {'E':>7} {'S':>6} {'measured ms':>12} {'theory ms':>10} {'measured/theory':>16}")
    for v, e, s, t, f in rows:
        print(f"{v:>7} {e:>7} {s:>6} {t * 1e3:>12.3f} {c * f * 1e3:>10.3f} {t / (c * f):>16.2f}")


_, base_courses, base_pairs = read_program_file("programs/cs_course_map.json")

# Graph stages: theory O(V + E)
stages = {"build_graph": [], "topological_sort": [], "needed_courses": [], "check_rank": []}
for m in [8, 16, 32, 64, 128]:
    courses, pairs = copies(base_courses, base_pairs, m)
    unlocks, prereqs = build_graph(courses, pairs)
    order = topological_sort(courses, unlocks)
    v, e = len(courses), len(pairs)
    timed = {"build_graph": lambda: build_graph(courses, pairs),
             "topological_sort": lambda: topological_sort(courses, unlocks),
             "needed_courses": lambda: needed_courses(courses, prereqs, courses, set()),
             "check_rank": lambda: check_rank(order, prereqs, courses)}
    for name, fn in timed.items():
        stages[name].append((v, e, "-", best(fn), v + e))
for name, rows in stages.items():
    report(name, "O(V + E)", rows)

# Planner: theory O(S * (V log V + E)), S = semesters in the plan
for label, k_for in [("K = 3", lambda m: 3), ("K grows with V, S fixed", lambda m: 3 * m)]:
    rows = []
    for m in [2, 4, 8, 16, 32]:
        courses, pairs = copies(base_courses, base_pairs, m)
        unlocks, prereqs = build_graph(courses, pairs)
        order = topological_sort(courses, unlocks)
        program = Program("test", "TEST", courses, {c: c for c in courses}, unlocks, prereqs, order, 3)
        needed = needed_courses(courses, prereqs, courses, set())
        k = k_for(m)
        run = lambda: plan_semesters(Student("t", program, [], needed, needed), k, order)
        v, e, s = len(courses), len(pairs), len(run())
        rows.append((v, e, s, best(run), s * (v * math.log2(v) + e)))
    report(f"plan_semesters ({label})", "O(S * (V log V + E))", rows)

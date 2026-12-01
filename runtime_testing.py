"""
Runtime testing: measured time vs the time the theory formula predicts for the same data.

Contributor : Suharrsh

Note for instructor : Added appropriate docstrings for logic and explanation Inputs are built
by copying the real CS course map m times, so bigger inputs keep the same shape as real data.

For each function, the formula's constant c is taken from the smallest input:
    c = measured time / formula value   (smallest input)
    predicted time = c * formula value   (every input)
If the formula is right, measured / predicted stays close to 1.0 as the input grows.
"""

import math
import sys
import timeit

sys.dont_write_bytecode = True                  # Keep __pycache__ out of the repo
from graph import build_graph, topological_sort
from loader import Program, read_program_file
from planner import Student, check_rank, needed_courses, plan_semesters


"""
Function to time a single call

Input : Function with no arguments
Output : Fastest time of one call, in seconds (best of 3 repeats)
"""
def best(fn):
    t = timeit.Timer(fn)
    n, _ = t.autorange()                        # Number of calls needed for a measurable total time
    return min(t.repeat(repeat=3, number=n)) / n  # Minimum reduces noise from other processes


"""
Function to make a bigger input with the same shape as a real course map

Input : List of courses, list of pairs ([A,B] denotes A comes before B), number of copies m
Output : m separate copies of the courses and pairs (course IDs suffixed with #i so copies don't overlap)
"""
def copies(courses, pairs, m):
    cs = [f"{c}#{i}" for i in range(m) for c in courses]
    ps = [[f"{a}#{i}", f"{b}#{i}"] for i in range(m) for a, b in pairs]
    return cs, ps


"""
Function to print a results table for one function

Input : Function name, theory formula (text), rows = [(V, E, S, measured seconds, formula value)]
Output : None (table printed with measured time, predicted time and their ratio)
"""
def report(name, formula, rows):
    c = rows[0][3] / rows[0][4]                 # Constant c fitted on the smallest input
    print(f"\n{name}   theory: {formula}")
    print(f"{'V':>7} {'E':>7} {'S':>6} {'measured ms':>12} {'theory ms':>10} {'measured/theory':>16}")
    for v, e, s, t, f in rows:
        print(f"{v:>7} {e:>7} {s:>6} {t * 1e3:>12.3f} {c * f * 1e3:>10.3f} {t / (c * f):>16.2f}")


_, base_courses, base_pairs = read_program_file("programs/cs_course_map.json")   # Real course map used as the base shape

# Graph stages: theory O(V + E)
stages = {"build_graph": [], "topological_sort": [], "needed_courses": [], "check_rank": []}
for m in [8, 16, 32, 64, 128]:                  # Input size doubles each step
    courses, pairs = copies(base_courses, base_pairs, m)
    unlocks, prereqs = build_graph(courses, pairs)
    order = topological_sort(courses, unlocks)
    v, e = len(courses), len(pairs)
    timed = {"build_graph": lambda: build_graph(courses, pairs),
             "topological_sort": lambda: topological_sort(courses, unlocks),
             "needed_courses": lambda: needed_courses(courses, prereqs, courses, set()),   # All courses as targets, none completed
             "check_rank": lambda: check_rank(order, prereqs, courses)}
    for name, fn in timed.items():
        stages[name].append((v, e, "-", best(fn), v + e))   # S not used for graph stages
for name, rows in stages.items():
    report(name, "O(V + E)", rows)

# Planner: theory O(S * (V log V + E)), S = semesters in the plan
# Case 1: K = 3 courses per semester, so S grows with V
# Case 2: K = 3 * m, so S stays fixed while V grows
for label, k_for in [("K = 3", lambda m: 3), ("K grows with V, S fixed", lambda m: 3 * m)]:
    rows = []
    for m in [2, 4, 8, 16, 32]:
        courses, pairs = copies(base_courses, base_pairs, m)
        unlocks, prereqs = build_graph(courses, pairs)
        order = topological_sort(courses, unlocks)
        program = Program("test", "TEST", courses, {c: c for c in courses}, unlocks, prereqs, order, 3)
        needed = needed_courses(courses, prereqs, courses, set())
        k = k_for(m)
        run = lambda: plan_semesters(Student("t", program, [], needed, needed), k, order)   # Fresh student each call
        v, e, s = len(courses), len(pairs), len(run())
        rows.append((v, e, s, best(run), s * (v * math.log2(v) + e)))
    report(f"plan_semesters ({label})", "O(S * (V log V + E))", rows)

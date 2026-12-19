#!/usr/bin/env python3
"""Units 2 to 6 of the seven core math courses, with every answer checked by sympy.

  uv run -q --with sympy python scripts/build-math-courses.py          write content/courses/*.json
  uv run -q --with sympy python scripts/build-math-courses.py --check  check only, write nothing

Each question carries a `check`: an expression that works the answer out again from the numbers in
the question. The run stops if the answer differs, or if any wrong choice turns out to be right.
FACT marks a definition that has nothing to compute; `--facts` lists them for a person to read.
Unit 1 is the original hand-written unit. Its exercise ids never change, so saved progress holds.
"""
import itertools, json, math, random, sys
from pathlib import Path

import sympy as sp
from sympy import *  # noqa: F403 -- the checks below are written in plain sympy
import re  # noqa: E402 -- after sympy, which has its own `re` (real part)
from sympy.parsing.sympy_parser import (convert_xor, implicit_multiplication_application,
                                        parse_expr, standard_transformations)

ROOT = Path(__file__).resolve().parent.parent
FACT = None
x, y, n, t, theta = symbols("x y n t theta", real=True)
TRANSFORMS = standard_transformations + (convert_xor, implicit_multiplication_application)


# helpers the checks use
def d(deg):
    return Integer(deg) * pi / 180 if isinstance(deg, int) else deg * pi / 180


def rnd(value, places=0):
    q = Integer(10) ** places
    v = sp.nsimplify(value) if not isinstance(value, sp.Basic) else value
    return floor(v * q + Rational(1, 2)) / q


def mean(v):
    return Rational(sum(map(Rational, v)), len(v))


def median(v):
    v = sorted(map(Rational, v))
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def pvar(v):
    return sum((Rational(i) - mean(v)) ** 2 for i in v) / Integer(len(v))


def svar(v):
    return sum((Rational(i) - mean(v)) ** 2 for i in v) / Integer(len(v) - 1)


def solset(*eqs, unknown=x, domain=S.Reals):
    out = domain
    for e in eqs:
        out = out.intersect(solveset(e, unknown, domain))
    return set(out)


def where(rel):
    return rel.as_set()


def trig_solutions(expr, low=0, high=360):
    """Whole-degree solutions of expr(theta) = 0 on [low, high)."""
    return {k for k in range(low, high) if sp.simplify(expr.subs(theta, d(k))) == 0}


def equiv(f, g, k=2):
    return all(bool(f(*r)) == bool(g(*r)) for r in itertools.product([True, False], repeat=k))


def valid(premises, conclusion, k=2):
    return all(conclusion(*r) for r in itertools.product([True, False], repeat=k) if all(p(*r) for p in premises))


def rows(f, k=2):
    return sum(bool(f(*r)) for r in itertools.product([True, False], repeat=k))


def imp(a, b):
    return (not a) or b


def parse(text):
    """A written answer as a sympy value, or None when it is plain words."""
    s = str(text).strip()
    if s in ("TRUE", "FALSE"):
        return s == "TRUE"
    s = re.sub(r"^(x|y|f\(x\)|f\^-1\(x\)) = (?!.* or )", "", s)
    if " or " in s and re.fullmatch(r"(x = )?[-\d./]+ or (x = )?[-\d./]+", s):
        return {parse(p.replace("x = ", "")) for p in s.split(" or ")}
    s = s.replace("degrees", "").strip()
    if re.search(r"[a-zA-Z]{2,}", re.sub(r"sqrt|sin|cos|tan|pi|log", "", s)):
        return None
    try:
        if re.search(r"[<>]", s):
            return where(parse_expr(s, {"x": x}, TRANSFORMS))
        v = parse_expr(s, {"x": x, "y": y, "n": n}, TRANSFORMS)
        return Matrix(v) if isinstance(v, list) else v
    except Exception:
        return None


def same(a, b):
    if a is None or b is None or isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (set, sp.Set)) or isinstance(b, (set, sp.Set)):
        return a == b or (isinstance(a, set) and isinstance(b, set) and {sympify(i) for i in a} == {sympify(i) for i in b})
    if isinstance(a, MatrixBase) or isinstance(b, MatrixBase):
        return isinstance(a, MatrixBase) and isinstance(b, MatrixBase) and a.shape == b.shape and a == b
    if isinstance(a, (tuple, Tuple)) or isinstance(b, (tuple, Tuple)):
        return isinstance(a, (tuple, Tuple)) and isinstance(b, (tuple, Tuple)) and len(a) == len(b) and all(same(sympify(i), sympify(j)) for i, j in zip(a, b))
    return sp.simplify(sympify(a) - sympify(b)) == 0


COURSES = {}


def course(cid, level, first, units):
    COURSES[cid] = {"level": level, "first": first, "units": units}


def typed(q, a, why, check):
    return {"type": "math", "q": q, "a": a, "why": why, "check": check}


def pick(q, a, wrong, why, check=FACT):
    return {"type": "mathChoice", "q": q, "a": a, "wrong": wrong, "why": why, "check": check}


def pairs(rows_, why, check=FACT):
    """Tap the matching pairs. `check` is a list of expressions, one per pair, matching the right side."""
    return {"type": "match", "pairs": rows_, "why": why, "check": check}



course("arithmetic", "Basics to Ratios", [
    typed("48 + 36", "84", "48 + 36 = 48 + 30 + 6 = 84.", "48 + 36"),
    typed("9 x 12", "108", "9 x 12 = 9 x 10 + 9 x 2 = 90 + 18 = 108.", "9 * 12"),
    pick("What is the remainder when 29 is divided by 4?", "1", ["0", "2", "3"], "4 x 7 = 28, and 29 - 28 leaves 1.", "Mod(29, 4)"),
    pick("Round 4763 to the nearest hundred", "4800", ["4700", "4760", "5000"], "The tens digit is 6, so the hundreds round up.", "rnd(Rational(4763, 100)) * 100"),
], [
    ("Fractions", "To add fractions, give them the same bottom number first: 1/2 + 1/3 = 3/6 + 2/6 = 5/6.", [
        ("Same value, new look", [
            pick("Simplify 18/24", "3/4", ["2/3", "9/8", "6/7"], "Divide top and bottom by 6: 18/24 = 3/4.", "Rational(18, 24)"),
            pick("Which fraction is the largest?", "3/4", ["2/3", "5/8", "1/2"], "Over 24 they are 18/24, 16/24, 15/24 and 12/24, so 3/4 wins.", "Max(Rational(3, 4), Rational(2, 3), Rational(5, 8), Rational(1, 2))"),
            typed("Write 2 1/3 as a single fraction", "7/3", "2 wholes are 6/3, and 6/3 + 1/3 = 7/3.", "2 + Rational(1, 3)"),
            typed("Fill in the top number: 3/5 = ?/20", "12", "5 became 20 by multiplying by 4, so 3 becomes 12.", "Rational(3, 5) * 20"),
            pairs([["1/2", "0.5"], ["1/4", "0.25"], ["1/5", "0.2"], ["1/8", "0.125"]], "Divide the top by the bottom to turn a fraction into a decimal.", ["Rational(1, 2)", "Rational(1, 4)", "Rational(1, 5)", "Rational(1, 8)"]),
        ]),
        ("Add, subtract, multiply, divide", [
            typed("1/2 + 1/3", "5/6", "3/6 + 2/6 = 5/6.", "Rational(1, 2) + Rational(1, 3)"),
            typed("3/4 - 1/6", "7/12", "9/12 - 2/12 = 7/12.", "Rational(3, 4) - Rational(1, 6)"),
            typed("2/3 x 3/5", "2/5", "Multiply across: 6/15, which simplifies to 2/5.", "Rational(2, 3) * Rational(3, 5)"),
            typed("Divide 3/4 by 1/2", "3/2", "Dividing by 1/2 is multiplying by 2: 3/4 x 2 = 6/4 = 3/2.", "Rational(3, 4) / Rational(1, 2)"),
            pick("A recipe needs 2/3 cup of milk. How much for half the recipe?", "1/3 cup", ["1/6 cup", "4/3 cup", "1/2 cup"], "Half of 2/3 is 2/3 x 1/2 = 1/3.", "Rational(2, 3) / 2"),
        ]),
    ]),
    ("Decimals & Percents", "Percent means out of 100. 35% of a number is 0.35 times that number.", [
        ("Decimals", [
            typed("0.6 + 0.75", "1.35", "Line up the points: 0.60 + 0.75 = 1.35.", "Rational('0.6') + Rational('0.75')"),
            typed("0.3 x 0.4", "0.12", "3 x 4 = 12, then move the point two places: 0.12.", "Rational('0.3') * Rational('0.4')"),
            typed("4.5 / 0.5", "9", "Multiply both by 10: 45 / 5 = 9.", "Rational('4.5') / Rational('0.5')"),
            pick("Which number is the smallest?", "0.09", ["0.1", "0.19", "0.9"], "0.09 is 9 hundredths. 0.1 is 10 hundredths.", "Min(Rational('0.09'), Rational('0.1'), Rational('0.19'), Rational('0.9'))"),
            typed("Round 3.847 to one decimal place", "3.8", "The next digit is 4, so 3.8 stays as it is.", "rnd(Rational('3.847'), 1)"),
        ]),
        ("Percents", [
            typed("What is 20% of 85?", "17", "10% of 85 is 8.5, and twice that is 17.", "Rational(20, 100) * 85"),
            typed("A $60 jacket is 25% off. What is the sale price in dollars?", "45", "25% of 60 is 15, and 60 - 15 = 45.", "60 * (1 - Rational(25, 100))"),
            pick("18 is what percent of 72?", "25%", ["18%", "20%", "40%"], "18/72 = 1/4, which is 25%.", "Rational(18, 72) * 100"),
            typed("A price rises from $40 to $50. What is the percent increase?", "25", "The rise is 10, and 10/40 = 0.25, or 25%.", "Rational(50 - 40, 40) * 100"),
            pairs([["10% of 90", "9"], ["50% of 14", "7"], ["25% of 48", "12"], ["75% of 20", "15"]], "10%, 25%, 50% and 75% are 1/10, 1/4, 1/2 and 3/4.", ["Rational(10, 100) * 90", "Rational(50, 100) * 14", "Rational(25, 100) * 48", "Rational(75, 100) * 20"]),
        ]),
    ]),
    ("Negatives & Order", "Brackets first, then powers, then multiply and divide from left to right, then add and subtract from left to right.", [
        ("Negative numbers", [
            typed("-7 + 12", "5", "Start at -7 and move 12 to the right: 5.", "-7 + 12"),
            typed("-4 - 9", "-13", "Start at -4 and move 9 to the left: -13.", "-4 - 9"),
            typed("5 - (-8)", "13", "Taking away a negative adds: 5 + 8 = 13.", "5 - (-8)"),
            typed("-6 x -7", "42", "A negative times a negative is positive.", "-6 * -7"),
            pick("It was -3 degrees and dropped 5 more. What is it now?", "-8 degrees", ["2 degrees", "-2 degrees", "8 degrees"], "-3 - 5 = -8.", "-3 - 5"),
        ]),
        ("Order of operations", [
            typed("3 + 4 x 5", "23", "Multiply first: 4 x 5 = 20, then 3 + 20 = 23.", "3 + 4 * 5"),
            typed("(3 + 4) x 5", "35", "Brackets first: 7 x 5 = 35.", "(3 + 4) * 5"),
            typed("20 - 12 / 4", "17", "Divide first: 12 / 4 = 3, then 20 - 3 = 17.", "20 - Integer(12) / 4"),
            typed("24 / 4 x 2", "12", "Left to right: 24 / 4 = 6, then 6 x 2 = 12.", "Integer(24) / 4 * 2"),
            typed("2 x 3^2 + 1", "19", "Power first: 9. Then 2 x 9 + 1 = 19.", "2 * 3**2 + 1"),
        ]),
    ]),
    ("Factors, Primes & Powers", "A prime has exactly two factors, 1 and itself. 2 is the only even prime, and 1 is not prime.", [
        ("Factors and primes", [
            pick("Which number is prime?", "29", ["21", "27", "39"], "21 = 3 x 7, 27 = 3 x 9 and 39 = 3 x 13.", "[k for k in (29, 21, 27, 39) if isprime(k)][0]"),
            pick("What is the prime factorization of 60?", "2^2 x 3 x 5", ["2 x 3 x 10", "2 x 3^2 x 5", "4 x 15"], "60 = 4 x 15 = 2 x 2 x 3 x 5.", "factorint(60) == {2: 2, 3: 1, 5: 1}"),
            typed("How many factors does 12 have?", "6", "1, 2, 3, 4, 6 and 12.", "divisor_count(12)"),
            typed("Greatest common factor of 24 and 36", "12", "24 = 12 x 2 and 36 = 12 x 3.", "gcd(24, 36)"),
            typed("Least common multiple of 6 and 8", "24", "Multiples of 8 are 8, 16, 24. 24 is the first that 6 divides.", "lcm(6, 8)"),
        ]),
        ("Powers and roots", [
            typed("5^3", "125", "5 x 5 x 5 = 125.", "5**3"),
            typed("sqrt(169)", "13", "13 x 13 = 169.", "sqrt(169)"),
            typed("10^4", "10000", "A 1 followed by four zeros.", "10**4"),
            pick("sqrt(50) is between which two whole numbers?", "7 and 8", ["5 and 6", "6 and 7", "8 and 9"], "7^2 = 49 and 8^2 = 64, so sqrt(50) is just over 7.", "7 < sqrt(50) < 8"),
            pairs([["2^3", "8"], ["3^2", "9"], ["2^5", "32"], ["4^3", "64"]], "The small number says how many copies to multiply.", ["2**3", "3**2", "2**5", "4**3"]),
        ]),
    ]),
    ("Ratios & Rates", "A rate compares two different things, like km per hour. Divide to find the amount for one.", [
        ("Ratios", [
            pick("Simplify the ratio 12 : 18", "2 : 3", ["3 : 2", "4 : 9", "6 : 12"], "Divide both by 6.", "Rational(12, 18) == Rational(2, 3)"),
            typed("Paint is mixed 2 parts blue to 3 parts white. How many litres of white go with 8 litres of blue?", "12", "8 is 4 times 2, so white is 4 x 3 = 12.", "Rational(3, 2) * 8"),
            typed("Share $40 in the ratio 3 : 5. How many dollars is the smaller share?", "15", "There are 8 parts of $5 each, and 3 x 5 = 15.", "40 * Rational(3, 3 + 5)"),
            typed("Solve for x: x/6 = 10/15", "4", "10/15 = 2/3, and 2/3 of 6 is 4.", "6 * Rational(10, 15)"),
            pick("A map uses 1 cm for 5 km. Two towns are 7 cm apart on it. How far is that really?", "35 km", ["12 km", "7 km", "30 km"], "7 x 5 = 35.", "7 * 5 * 1"),
        ]),
        ("Rates and everyday sums", [
            typed("A car goes 240 km in 3 hours. What is its average speed in km per hour?", "80", "240 / 3 = 80.", "Rational(240, 3)"),
            typed("6 pens cost $9. How many dollars do 10 pens cost?", "15", "One pen is $1.50, so ten are $15.", "Rational(9, 6) * 10"),
            pick("Which is the best price per 100 g?", "500 g for $4", ["200 g for $2", "300 g for $3", "100 g for $1.10"], "$4 for 500 g is 80 cents per 100 g. The others are $1 or more.", "Rational(4, 5) < Min(Rational(2, 2), Rational(3, 3), Rational('1.10'))"),
            typed("A film starts at 18:45 and runs 95 minutes. How many minutes past 20:00 does it end?", "20", "18:45 plus 95 minutes is 20:20.", "18 * 60 + 45 + 95 - 20 * 60"),
            typed("A $50 meal has 5% tax added. What is the total in dollars?", "52.5", "5% of 50 is 2.50, so the total is 52.50.", "50 * (1 + Rational(5, 100))"),
        ]),
    ]),
])

course("algebra", "Equations to Quadratics", [
    typed("Solve for x: x + 9 = 4", "-5", "Take 9 from both sides: x = 4 - 9 = -5.", "solset(Eq(x + 9, 4))"),
    typed("Evaluate 4x - 1 when x = 6", "23", "4 x 6 = 24, and 24 - 1 = 23.", "4 * 6 - 1"),
    pick("Which is the same as 5x + 2x?", "7x", ["10x", "7x^2", "10x^2"], "Like terms add: 5 of them and 2 more make 7.", "5*x + 2*x"),
    pick("How do you write \"3 less than twice x\"?", "2x - 3", ["3 - 2x", "2(x - 3)", "3x - 2"], "Twice x is 2x, then take 3 away.", "2*x - 3"),
], [
    ("Linear Equations", "Do the same thing to both sides. Clear brackets first, then move every x to one side.", [
        ("Both sides", [
            typed("Solve for x: 4(x - 1) = 20", "6", "Divide by 4: x - 1 = 5, so x = 6.", "solset(Eq(4*(x - 1), 20))"),
            typed("Solve for x: 7x - 5 = 3x + 11", "4", "4x = 16, so x = 4.", "solset(Eq(7*x - 5, 3*x + 11))"),
            typed("Solve for x: x/3 + 2 = 6", "12", "x/3 = 4, so x = 12.", "solset(Eq(x/3 + 2, 6))"),
            typed("Solve for x: 9 - 2x = 15", "-3", "-2x = 6, so x = -3.", "solset(Eq(9 - 2*x, 15))"),
            pick("How many solutions does 2(x + 3) = 2x + 6 have?", "Every number works", ["None", "Exactly one", "Exactly two"], "Both sides are 2x + 6, so any x makes it true.", "expand(2*(x + 3) - (2*x + 6)) == 0"),
        ]),
        ("Word problems", [
            typed("Three more than twice a number is 17. What is the number?", "7", "2n + 3 = 17, so 2n = 14 and n = 7.", "solset(Eq(2*x + 3, 17))"),
            typed("A taxi costs $4 plus $2 per km. The fare is $18. How many km was the ride?", "7", "4 + 2k = 18, so 2k = 14 and k = 7.", "solset(Eq(4 + 2*x, 18))"),
            typed("Two numbers in a row add up to 41. What is the smaller one?", "20", "n + n + 1 = 41, so 2n = 40 and n = 20.", "solset(Eq(x + x + 1, 41))"),
            typed("A rectangle is 3 cm longer than it is wide. Its perimeter is 26 cm. What is its width in cm?", "5", "2w + 2(w + 3) = 26 gives 4w = 20, so w = 5.", "solset(Eq(2*x + 2*(x + 3), 26))"),
            pick("Solve A = bh/2 for h", "h = 2A/b", ["h = A/(2b)", "h = Ab/2", "h = 2b/A"], "Multiply both sides by 2, then divide by b.", "solve(Eq(Symbol('A'), Symbol('b')*Symbol('h')/2), Symbol('h')) == [2*Symbol('A')/Symbol('b')]"),
        ]),
    ]),
    ("Lines & Slope", "Slope is rise over run. In y = mx + b, m is the slope and b is where the line crosses the y-axis.", [
        ("Slope", [
            typed("Slope of the line through (1, 2) and (4, 11)", "3", "Rise 9 over run 3 is 3.", "Rational(11 - 2, 4 - 1)"),
            typed("Slope of the line through (0, 5) and (2, 1)", "-2", "It falls 4 while going 2 right: -4/2 = -2.", "Rational(1 - 5, 2 - 0)"),
            typed("y-intercept of y = 3x - 7", "-7", "Put x = 0: y = -7.", "(3*x - 7).subs(x, 0)"),
            pick("The slope of a horizontal line is", "0", ["1", "undefined", "-1"], "It never rises, and 0 over any run is 0.", "Rational(0, 5)"),
            pairs([["y = 2x + 1", "slope 2"], ["y = -x + 4", "slope -1"], ["y = 5", "slope 0"], ["y = x/2", "slope 1/2"]], "The slope is the number multiplying x.", ["diff(2*x + 1, x)", "diff(-x + 4, x)", "diff(5 + 0*x, x)", "diff(x/2, x)"]),
        ]),
        ("Equations of lines", [
            pick("Line with slope 2 through (0, -3)", "y = 2x - 3", ["y = -3x + 2", "y = 2x + 3", "y = -2x - 3"], "b is -3 because the line crosses the y-axis there.", "2*(x - 0) - 3"),
            pick("Line with slope 3 through (1, 5)", "y = 3x + 2", ["y = 3x + 5", "y = 3x - 2", "y = 5x + 3"], "5 = 3(1) + b, so b = 2.", "3*(x - 1) + 5"),
            typed("Which slope is parallel to y = 4x + 9?", "4", "Parallel lines have equal slopes.", "diff(4*x + 9, x)"),
            typed("Which slope is perpendicular to y = 2x?", "-1/2", "Flip the slope and change its sign: 2 becomes -1/2.", "-1 / diff(2*x, x)"),
            typed("x-intercept of y = 2x - 8", "4", "Put y = 0: 2x = 8, so x = 4.", "solset(Eq(2*x - 8, 0))"),
        ]),
    ]),
    ("Inequalities & Systems", "Flip the sign of an inequality when you multiply or divide by a negative number.", [
        ("Inequalities", [
            pick("Solve 2x + 1 > 7", "x > 3", ["x < 3", "x > 4", "x > 8"], "2x > 6, so x > 3.", "where(2*x + 1 > 7)"),
            pick("Solve -3x < 12", "x > -4", ["x < -4", "x > 4", "x < 4"], "Dividing by -3 flips the sign.", "where(-3*x < 12)"),
            pick("Solve x/2 - 1 <= 3", "x <= 8", ["x <= 4", "x >= 8", "x <= 2"], "x/2 <= 4, so x <= 8.", "where(x/2 - 1 <= 3)"),
            typed("What is the largest whole number that fits 3x < 20?", "6", "20/3 is about 6.67, and the largest whole number below it is 6.", "Max(*[k for k in range(50) if 3*k < 20])"),
            pick("Which number fits both x > 2 and x <= 5?", "5", ["2", "6", "1"], "5 is allowed because the second sign includes it. 2 is not more than 2.", "[k for k in (5, 2, 6, 1) if 2 < k <= 5][0]"),
        ]),
        ("Two equations at once", [
            typed("x + y = 10 and x - y = 4. What is x?", "7", "Add them: 2x = 14, so x = 7.", "solve([Eq(x + y, 10), Eq(x - y, 4)], [x, y])[x]"),
            typed("y = 2x and x + y = 12. What is x?", "4", "x + 2x = 12, so x = 4.", "solve([Eq(y, 2*x), Eq(x + y, 12)], [x, y])[x]"),
            typed("2x + y = 11 and x = 3. What is y?", "5", "6 + y = 11, so y = 5.", "solve([Eq(2*x + y, 11), Eq(x, 3)], [x, y])[y]"),
            typed("2 teas and 1 cake cost $11. 1 tea and 1 cake cost $8. How many dollars is a cake?", "5", "The difference is one tea, $3, so a cake is 8 - 3 = 5.", "solve([Eq(2*x + 1*y, 11), Eq(1*x + 1*y, 8)], [x, y])[y]"),
            pick("Two different lines with the same slope have how many points in common?", "None", ["One", "Two", "Infinitely many"], "They are parallel, so they never meet.", FACT),
        ]),
    ]),
    ("Exponents & Polynomials", "Multiply powers of the same base by adding exponents: x^2 * x^3 = x^5.", [
        ("Exponent rules", [
            pick("Simplify x^3 * x^4", "x^7", ["x^12", "2x^7", "x^1"], "Add the exponents: 3 + 4 = 7.", "x**3 * x**4"),
            pick("Simplify (x^2)^5", "x^10", ["x^7", "x^25", "5x^2"], "A power of a power multiplies: 2 x 5 = 10.", "(x**2)**5"),
            typed("2^-3 = ?", "1/8", "A negative exponent means one over: 1/2^3 = 1/8.", "Integer(2)**-3"),
            typed("7^0", "1", "Any number except 0, raised to the power 0, is 1.", "7**0"),
            pairs([["x^6/x^2", "x^4"], ["(2x)^2", "4x^2"], ["x * x^2", "x^3"], ["2x^2 + 3x^2", "5x^2"]], "Dividing subtracts exponents, and adding like terms leaves the exponent alone.", ["x**6/x**2", "(2*x)**2", "x*x**2", "2*x**2 + 3*x**2"]),
        ]),
        ("Expanding", [
            pick("Expand 3(2x - 5)", "6x - 15", ["6x - 5", "5x - 15", "6x + 15"], "3 multiplies both terms.", "expand(3*(2*x - 5))"),
            pick("Expand (x + 2)(x + 5)", "x^2 + 7x + 10", ["x^2 + 10x + 7", "x^2 + 10", "x^2 + 7x + 7"], "The middle term is 5x + 2x = 7x and the last is 2 x 5 = 10.", "expand((x + 2)*(x + 5))"),
            pick("Expand (x - 3)^2", "x^2 - 6x + 9", ["x^2 + 9", "x^2 - 9", "x^2 - 3x + 9"], "(x - 3)(x - 3) gives -3x twice.", "expand((x - 3)**2)"),
            pick("Expand (x + 4)(x - 4)", "x^2 - 16", ["x^2 + 16", "x^2 - 8x + 16", "x^2 - 8"], "The middle terms cancel, leaving a difference of squares.", "expand((x + 4)*(x - 4))"),
            pick("Simplify (3x^2 + x) - (x^2 - 4x)", "2x^2 + 5x", ["2x^2 - 3x", "4x^2 - 3x", "2x^2 + 3x"], "Minus a minus adds: x + 4x = 5x.", "expand((3*x**2 + x) - (x**2 - 4*x))"),
        ]),
    ]),
    ("Factoring & Quadratics", "To factor x^2 + bx + c, find two numbers that multiply to c and add to b.", [
        ("Factoring", [
            typed("Factor x^2 + 5x + 6", "(x + 2)(x + 3)", "2 x 3 = 6 and 2 + 3 = 5.", "x**2 + 5*x + 6"),
            typed("Factor x^2 - 9", "(x - 3)(x + 3)", "A difference of squares: 9 = 3^2.", "x**2 - 9"),
            pick("Factor x^2 - x - 12", "(x - 4)(x + 3)", ["(x + 4)(x - 3)", "(x - 6)(x + 2)", "(x - 12)(x + 1)"], "-4 x 3 = -12 and -4 + 3 = -1.", "x**2 - x - 12"),
            pick("Take out the greatest common factor: 6x^2 + 9x", "3x(2x + 3)", ["3(2x + 3)", "3x(2x + 9)", "6x(x + 3)"], "3x divides both terms.", "6*x**2 + 9*x"),
            pick("Factor 2x^2 + 7x + 3", "(2x + 1)(x + 3)", ["(2x + 3)(x + 1)", "(2x + 7)(x + 3)", "(x + 1)(x + 3)"], "Check the middle: 6x + x = 7x.", "2*x**2 + 7*x + 3"),
        ]),
        ("Solving quadratics", [
            typed("Solve x^2 - 5x + 6 = 0", "x = 2 or x = 3", "(x - 2)(x - 3) = 0, so either bracket can be zero.", "solset(Eq(x**2 - 5*x + 6, 0))"),
            typed("Solve x^2 + 2x - 15 = 0", "x = 3 or x = -5", "(x - 3)(x + 5) = 0.", "solset(Eq(x**2 + 2*x - 15, 0))"),
            typed("What is the positive solution of 2x^2 = 98?", "7", "x^2 = 49, so x = 7 or x = -7.", "Max(*solset(Eq(2*x**2, 98)))"),
            typed("What is the discriminant of x^2 + 4x + 1 = 0?", "12", "b^2 - 4ac = 16 - 4 = 12.", "discriminant(x**2 + 4*x + 1, x)"),
            pick("How many real solutions does x^2 + 2x + 5 = 0 have?", "None", ["One", "Two", "Three"], "The discriminant is 4 - 20 = -16, which is negative.", "solveset(x**2 + 2*x + 5, x, S.Reals) == S.EmptySet"),
        ]),
    ]),
])

course("geometry", "Angles to Coordinates", [
    typed("Area of a parallelogram: base 12, height 5", "60", "Base times height: 12 x 5 = 60.", "12 * 5"),
    typed("Perimeter of a rectangle: length 9, width 4", "26", "2 x 9 + 2 x 4 = 26.", "2 * 9 + 2 * 4"),
    typed("Area of a trapezoid: parallel sides 6 and 10, height 4", "32", "The average of the sides is 8, and 8 x 4 = 32.", "Rational(6 + 10, 2) * 4"),
    pick("A triangle with all three sides different is called", "Scalene", ["Isosceles", "Equilateral", "Right"], "Isosceles has two equal sides and equilateral has three."),
], [
    ("Angles", "Angles on a straight line add to 180 degrees, and angles around a point add to 360.", [
        ("Lines and angles", [
            typed("Two angles on a straight line. One is 65 degrees. What is the other, in degrees?", "115", "180 - 65 = 115.", "180 - 65"),
            typed("What is the complement of a 38 degree angle, in degrees?", "52", "Complementary angles add to 90: 90 - 38 = 52.", "90 - 38"),
            pick("Two straight lines cross. The angles opposite each other are", "Equal", ["Complementary", "Always 90 degrees", "Different sizes"], "Opposite angles at a crossing are always equal."),
            typed("Parallel lines are cut by a third line. One angle is 70 degrees. What is its corresponding angle, in degrees?", "70", "Corresponding angles on parallel lines are equal.", "70"),
            pairs([["Acute", "40 degrees"], ["Right", "90 degrees"], ["Obtuse", "130 degrees"], ["Straight", "180 degrees"]], "Acute is under 90, obtuse is between 90 and 180."),
        ]),
        ("Angles in polygons", [
            typed("Two angles of a triangle are 50 and 60 degrees. What is the third, in degrees?", "70", "180 - 50 - 60 = 70.", "180 - 50 - 60"),
            typed("An isosceles triangle has a 40 degree angle between its equal sides. How many degrees is each other angle?", "70", "(180 - 40) / 2 = 70.", "Rational(180 - 40, 2)"),
            typed("Sum of the interior angles of a pentagon, in degrees", "540", "(5 - 2) x 180 = 540.", "(5 - 2) * 180"),
            typed("Each interior angle of a regular octagon, in degrees", "135", "The sum is 6 x 180 = 1080, and 1080 / 8 = 135.", "Rational((8 - 2) * 180, 8)"),
            typed("A regular polygon has exterior angles of 30 degrees. How many sides does it have?", "12", "Exterior angles add to 360, and 360 / 30 = 12.", "Rational(360, 30)"),
        ]),
    ]),
    ("Triangles", "In a right triangle, a^2 + b^2 = c^2, where c is the side across from the right angle.", [
        ("The Pythagorean theorem", [
            typed("Hypotenuse of a right triangle with legs 5 and 12", "13", "25 + 144 = 169, and sqrt(169) = 13.", "sqrt(5**2 + 12**2)"),
            typed("A right triangle has hypotenuse 10 and one leg 6. How long is the other leg?", "8", "100 - 36 = 64, and sqrt(64) = 8.", "sqrt(10**2 - 6**2)"),
            pick("Which side lengths make a right triangle?", "8, 15, 17", ["4, 5, 6", "5, 10, 12", "7, 8, 9"], "64 + 225 = 289 = 17^2.", "8**2 + 15**2 == 17**2 and 4**2 + 5**2 != 6**2 and 5**2 + 10**2 != 12**2 and 7**2 + 8**2 != 9**2"),
            typed("A 13 m ladder stands 5 m from a wall. How many metres up does it reach?", "12", "169 - 25 = 144, and sqrt(144) = 12.", "sqrt(13**2 - 5**2)"),
            pick("Diagonal of a square with side 4", "4sqrt(2)", ["8", "2sqrt(2)", "16"], "sqrt(16 + 16) = sqrt(32) = 4sqrt(2).", "sqrt(4**2 + 4**2)"),
        ]),
        ("Similar and congruent", [
            pick("Similar triangles always have", "The same angles", ["The same area", "The same side lengths", "The same perimeter"], "Similar means the same shape, not the same size."),
            typed("Similar triangles have matching sides 4 and 10. Another side of the small one is 6. What is the matching side of the big one?", "15", "The scale factor is 10/4 = 2.5, and 6 x 2.5 = 15.", "6 * Rational(10, 4)"),
            typed("A shape is enlarged by scale factor 3. Its area is multiplied by what?", "9", "Area grows with the square: 3^2 = 9.", "3**2"),
            pick("Which of these does NOT prove two triangles congruent?", "AAA", ["SSS", "SAS", "ASA"], "Equal angles only prove the same shape. The size can differ."),
            typed("A 2 m pole casts a 3 m shadow. A tree casts a 12 m shadow. How many metres tall is the tree?", "8", "12 is 4 times 3, so the tree is 4 x 2 = 8.", "Rational(2, 3) * 12"),
        ]),
    ]),
    ("Circles", "Circumference is 2 * pi * r and area is pi * r^2. The diameter is twice the radius.", [
        ("Around and inside", [
            pick("Area of a circle with radius 5", "25pi", ["10pi", "5pi", "100pi"], "pi * 5^2 = 25pi.", "pi * 5**2"),
            pick("Circumference of a circle with diameter 12", "12pi", ["24pi", "6pi", "36pi"], "pi times the diameter.", "pi * 12"),
            typed("A circle has area 49pi. What is its radius?", "7", "r^2 = 49, so r = 7.", "sqrt(49*pi/pi)"),
            typed("A circle has circumference 18pi. What is its radius?", "9", "2r = 18, so r = 9.", "18*pi/(2*pi)"),
            pick("The area between circles of radius 3 and radius 5 with the same centre", "16pi", ["4pi", "2pi", "34pi"], "25pi - 9pi = 16pi.", "pi*5**2 - pi*3**2"),
        ]),
        ("Arcs, sectors and angles", [
            pick("Area of a 90 degree sector of a circle with radius 4", "4pi", ["16pi", "8pi", "2pi"], "A quarter of 16pi is 4pi.", "Rational(90, 360) * pi * 4**2"),
            pick("Arc length for 60 degrees in a circle with radius 9", "3pi", ["6pi", "9pi", "18pi"], "60/360 is a sixth, and a sixth of 18pi is 3pi.", "Rational(60, 360) * 2*pi*9"),
            typed("An angle drawn inside a semicircle, standing on the diameter, is how many degrees?", "90", "The diameter spans 180 degrees, and the angle at the edge is half of that.", "Rational(180, 2)"),
            typed("A central angle is 80 degrees. An inscribed angle stands on the same arc. How many degrees is it?", "40", "An inscribed angle is half the central angle.", "Rational(80, 2)"),
            pairs([["Chord", "joins two points on the circle"], ["Tangent", "touches the circle once"], ["Radius", "centre to edge"], ["Diameter", "chord through the centre"]], "A diameter is the longest chord."),
        ]),
    ]),
    ("Solids", "The volume of a prism or cylinder is the area of its base times its height. A cone or pyramid holds a third of that.", [
        ("Volume", [
            pick("Volume of a cylinder with radius 3 and height 10", "90pi", ["30pi", "60pi", "900pi"], "pi * 3^2 * 10 = 90pi.", "pi * 3**2 * 10"),
            pick("Volume of a cone with radius 3 and height 10", "30pi", ["90pi", "45pi", "10pi"], "A third of the cylinder: 90pi / 3.", "pi * 3**2 * 10 / 3"),
            pick("Volume of a sphere with radius 3", "36pi", ["27pi", "12pi", "108pi"], "4/3 * pi * 27 = 36pi.", "Rational(4, 3) * pi * 3**3"),
            typed("Volume of a square pyramid: base side 6, height 4", "48", "36 x 4 / 3 = 48.", "Rational(6**2 * 4, 3)"),
            typed("Volume of a triangular prism: the triangle has area 15 and the length is 8", "120", "Base area times length: 15 x 8 = 120.", "15 * 8"),
        ]),
        ("Surface area", [
            typed("Surface area of a cube with side 5", "150", "Six faces of 25 make 150.", "6 * 5**2"),
            typed("Surface area of a 2 by 3 by 4 box", "52", "2(6 + 8 + 12) = 52.", "2 * (2*3 + 2*4 + 3*4)"),
            pick("Surface area of a sphere with radius 2", "16pi", ["8pi", "4pi", "32pi"], "4 * pi * 2^2 = 16pi.", "4 * pi * 2**2"),
            pick("Surface area of a closed cylinder with radius 2 and height 5", "28pi", ["20pi", "24pi", "14pi"], "Two ends are 8pi and the side is 2 * pi * 2 * 5 = 20pi.", "2*pi*2**2 + 2*pi*2*5"),
            typed("Every side of a box is doubled. Its volume is multiplied by what?", "8", "2 x 2 x 2 = 8.", "2**3"),
        ]),
    ]),
    ("Coordinates & Transformations", "The midpoint averages the coordinates. The distance is the Pythagorean theorem on the gaps in x and y.", [
        ("Distance and midpoint", [
            typed("Distance between (1, 2) and (4, 6)", "5", "The gaps are 3 and 4, so the distance is sqrt(9 + 16) = 5.", "sqrt((4 - 1)**2 + (6 - 2)**2)"),
            typed("Midpoint of (2, 3) and (8, 7)", "(5, 5)", "Average each coordinate: (2 + 8)/2 = 5 and (3 + 7)/2 = 5.", "(Rational(2 + 8, 2), Rational(3 + 7, 2))"),
            pick("Distance from (0, 0) to (2, 2)", "2sqrt(2)", ["2", "4", "sqrt(2)"], "sqrt(4 + 4) = sqrt(8) = 2sqrt(2).", "sqrt((2 - 0)**2 + (2 - 0)**2)"),
            pick("Circle with centre (0, 0) and radius 6", "x^2 + y^2 = 36", ["x^2 + y^2 = 6", "x^2 + y^2 = 12", "(x - 6)^2 + y^2 = 0"], "The right side is the radius squared.", "6**2 == 36"),
            typed("(1, 4) is the midpoint of (-2, 1) and which point?", "(4, 7)", "Move the same step again: 3 right and 3 up.", "(2*1 - (-2), 2*4 - 1)"),
        ]),
        ("Moves and flips", [
            typed("Reflect (3, 5) over the x-axis", "(3, -5)", "The x stays and the y changes sign.", "(3, -5)"),
            typed("Reflect (-2, 4) over the y-axis", "(2, 4)", "The y stays and the x changes sign.", "(-(-2), 4)"),
            typed("Move (1, -1) by 4 right and 3 up", "(5, 2)", "1 + 4 = 5 and -1 + 3 = 2.", "(1 + 4, -1 + 3)"),
            typed("Rotate (2, 0) by 90 degrees counterclockwise about the origin", "(0, 2)", "(x, y) goes to (-y, x).", "(2*cos(d(90)), 2*sin(d(90)))"),
            pick("Which move changes the size of a shape?", "Dilation", ["Rotation", "Reflection", "Translation"], "The other three keep every length the same."),
        ]),
    ]),
])

course("trigonometry", "Triangles to Equations", [
    typed("sin(0)", "0", "At 0 degrees the point on the unit circle has height 0.", "sin(d(0))"),
    typed("cos(90)", "0", "At 90 degrees the point is straight up, so its x is 0.", "cos(d(90))"),
    pick("How many radians are in a full turn?", "2pi", ["pi", "4pi", "360"], "The circumference of a circle with radius 1 is 2pi.", "d(360)"),
    pick("In a right triangle, which side is the hypotenuse?", "The side across from the right angle", ["The shortest side", "The side along the bottom", "Either side touching the right angle"], "It is always the longest side."),
], [
    ("Right Triangles", "SOH CAH TOA: sine is opposite over hypotenuse, cosine is adjacent over hypotenuse, tangent is opposite over adjacent. Angles here are in degrees.", [
        ("The three ratios", [
            typed("A right triangle has opposite 3, adjacent 4 and hypotenuse 5. What is sin of the angle?", "3/5", "Opposite over hypotenuse.", "Rational(3, 5) if 3**2 + 4**2 == 5**2 else None"),
            typed("A right triangle has opposite 5 and adjacent 12. What is tan of the angle?", "5/12", "Opposite over adjacent.", "Rational(5, 12)"),
            typed("A right triangle has opposite 5 and adjacent 12. What is cos of the angle?", "12/13", "The hypotenuse is sqrt(25 + 144) = 13.", "12 / sqrt(5**2 + 12**2)"),
            typed("sin(A) = 4/5 and A is acute. What is cos(A)?", "3/5", "cos(A) = sqrt(1 - 16/25) = 3/5.", "sqrt(1 - Rational(4, 5)**2)"),
            pairs([["sin(30)", "1/2"], ["sin(60)", "sqrt(3)/2"], ["tan(45)", "1"], ["cos(90)", "0"]], "These come from the half square and the half equilateral triangle.", ["sin(d(30))", "sin(d(60))", "tan(d(45))", "cos(d(90))"]),
        ]),
        ("Finding sides and angles", [
            typed("The hypotenuse is 10 and an angle is 30 degrees. How long is the opposite side?", "5", "10 x sin(30) = 10 x 0.5 = 5.", "10 * sin(d(30))"),
            typed("The hypotenuse is 8 and an angle is 60 degrees. How long is the adjacent side?", "4", "8 x cos(60) = 4.", "8 * cos(d(60))"),
            typed("Opposite and adjacent sides are both 7. How many degrees is the angle?", "45", "tan of the angle is 7/7 = 1, so it is 45 degrees.", "atan(Rational(7, 7)) * 180 / pi"),
            pick("A 6 m ladder leans at 60 degrees to the ground. How high up the wall does it reach?", "3sqrt(3) m", ["3 m", "6sqrt(3) m", "2sqrt(3) m"], "6 x sin(60) = 6 x sqrt(3)/2 = 3sqrt(3).", "simplify(6 * sin(d(60)) - 3*sqrt(3)) == 0"),
            typed("From 20 m away, the top of a tree is at 45 degrees from the ground. How many metres tall is the tree?", "20", "tan(45) = 1, so the height equals the distance.", "20 * tan(d(45))"),
        ]),
    ]),
    ("The Unit Circle", "180 degrees is pi radians. On the unit circle, cos is the x coordinate and sin is the y coordinate.", [
        ("Radians", [
            pick("Convert 60 degrees to radians", "pi/3", ["pi/6", "pi/4", "2pi/3"], "60/180 = 1/3.", "d(60)"),
            pick("Convert 135 degrees to radians", "3pi/4", ["2pi/3", "5pi/4", "4pi/3"], "135/180 = 3/4.", "d(135)"),
            typed("Convert pi/6 to degrees", "30", "180 / 6 = 30.", "pi/6 * 180/pi"),
            typed("Convert 3pi/2 to degrees", "270", "3 x 180 / 2 = 270.", "3*pi/2 * 180/pi"),
            typed("A circle has radius 5. How long is the arc for an angle of 2 radians?", "10", "Arc length is radius times angle: 5 x 2 = 10.", "5 * 2"),
        ]),
        ("All four quadrants", [
            pick("In which quadrant is sine positive and cosine negative?", "Quadrant 2", ["Quadrant 1", "Quadrant 3", "Quadrant 4"], "Top left: y is up and x is left.", "sin(d(120)) > 0 and cos(d(120)) < 0"),
            typed("sin(150 degrees)", "1/2", "150 has reference angle 30, and sine is positive in quadrant 2.", "sin(d(150))"),
            typed("cos(240 degrees)", "-1/2", "240 has reference angle 60, and cosine is negative in quadrant 3.", "cos(d(240))"),
            typed("tan(315 degrees)", "-1", "315 has reference angle 45, and tangent is negative in quadrant 4.", "tan(d(315))"),
            pick("Which angle points the same way as 400 degrees?", "40 degrees", ["80 degrees", "140 degrees", "320 degrees"], "400 - 360 = 40.", "Mod(400, 360)"),
        ]),
    ]),
    ("Graphs", "In y = a sin(bx) + c, the amplitude is |a|, the period is 2pi/b and the middle line is y = c.", [
        ("Amplitude and period", [
            typed("Amplitude of y = 4sin(x)", "4", "The graph reaches 4 above and 4 below the middle.", "maximum(4*sin(x), x)"),
            pick("Period of y = sin(2x)", "pi", ["2pi", "4pi", "pi/2"], "2pi / 2 = pi.", "periodicity(sin(2*x), x)"),
            pick("Period of y = tan(x)", "pi", ["2pi", "pi/2", "3pi"], "Tangent repeats every half turn.", "periodicity(tan(x), x)"),
            typed("Largest value of y = 3cos(x) + 2", "5", "Cosine tops out at 1, so 3 + 2 = 5.", "maximum(3*cos(x) + 2, x)"),
            pick("Period of y = cos(x/2)", "4pi", ["pi", "2pi", "pi/2"], "2pi divided by 1/2 is 4pi.", "periodicity(cos(x/2), x)"),
        ]),
        ("Shifts and shapes", [
            pick("y = sin(x - pi/2) is the sine graph moved", "Right by pi/2", ["Left by pi/2", "Up by pi/2", "Down by pi/2"], "Subtracting inside the bracket moves the graph right.", "sin(x - pi/2).subs(x, pi/2) == 0"),
            typed("What is the middle line of y = 2sin(x) - 3? y = ?", "-3", "The graph swings 2 above and below y = -3.", "(maximum(2*sin(x) - 3, x) + minimum(2*sin(x) - 3, x)) / 2"),
            typed("What is y = cos(x) at x = 0?", "1", "The cosine graph starts at its highest point.", "cos(0)"),
            pick("Where does tan(x) have no value?", "x = pi/2", ["x = 0", "x = pi", "x = pi/4"], "cos(pi/2) = 0, and you cannot divide by 0.", "cos(pi/2) == 0 and all(cos(v) != 0 for v in (0, pi, pi/4))"),
            pairs([["y = 2sin(x)", "amplitude 2"], ["y = sin(4x)", "period pi/2"], ["y = sin(x) + 2", "up 2"], ["y = -sin(x)", "flipped over the x-axis"]], "Outside numbers change heights, inside numbers change the period."),
        ]),
    ]),
    ("Identities", "sin^2(x) + cos^2(x) = 1 is the parent identity. Divide it by cos^2(x) to get tan^2(x) + 1 = sec^2(x).", [
        ("Basic identities", [
            pick("Which is equal to 1 - sin^2(x)?", "cos^2(x)", ["tan^2(x)", "-cos^2(x)", "1 + cos^2(x)"], "Move sin^2(x) to the other side of sin^2(x) + cos^2(x) = 1.", "simplify(1 - sin(x)**2 - cos(x)**2) == 0"),
            pick("sec(x) is the same as", "1/cos(x)", ["1/sin(x)", "cos(x)/sin(x)", "1/tan(x)"], "Secant goes with cosine, cosecant goes with sine.", "simplify(sec(x) - 1/cos(x)) == 0"),
            pick("Simplify tan(x) * cos(x)", "sin(x)", ["cos(x)", "1", "1/sin(x)"], "tan(x) = sin(x)/cos(x), so the cosines cancel.", "simplify(tan(x)*cos(x) - sin(x)) == 0"),
            pick("sin(-x) is equal to", "-sin(x)", ["sin(x)", "cos(x)", "-cos(x)"], "Sine is an odd function.", "sin(-x) == -sin(x)"),
            pick("cos(90 - x), in degrees, is equal to", "sin(x)", ["cos(x)", "-sin(x)", "tan(x)"], "The two acute angles of a right triangle swap sine and cosine.", "simplify(cos(pi/2 - x) - sin(x)) == 0 and d(90) == pi/2"),
        ]),
        ("Sums and double angles", [
            pick("sin(2x) is equal to", "2sin(x)cos(x)", ["2sin(x)", "sin^2(x) + cos^2(x)", "sin(x)cos(x)"], "Put A = B = x into the sine sum formula.", "simplify(sin(2*x) - 2*sin(x)*cos(x)) == 0"),
            pick("cos(2x) is equal to", "1 - 2sin^2(x)", ["2cos(x)", "1 - sin^2(x)", "1 + 2sin^2(x)"], "cos^2(x) - sin^2(x) with cos^2(x) = 1 - sin^2(x).", "simplify(cos(2*x) - (1 - 2*sin(x)**2)) == 0"),
            pick("sin(A + B) is equal to", "sin(A)cos(B) + cos(A)sin(B)", ["sin(A) + sin(B)", "sin(A)cos(B) - cos(A)sin(B)", "cos(A)cos(B) - sin(A)sin(B)"], "Sine mixes: sin cos plus cos sin.", "simplify(expand_trig(sin(x + y)) - (sin(x)*cos(y) + cos(x)*sin(y))) == 0"),
            typed("sin(x) = 3/5 and cos(x) = 4/5. What is sin(2x)?", "24/25", "2 x 3/5 x 4/5 = 24/25.", "2 * Rational(3, 5) * Rational(4, 5)"),
            typed("cos(x) = 1/3. What is cos(2x)?", "-7/9", "2cos^2(x) - 1 = 2/9 - 1 = -7/9.", "2 * Rational(1, 3)**2 - 1"),
        ]),
    ]),
    ("Equations & Laws", "Sine law: a/sin(A) = b/sin(B). Cosine law: c^2 = a^2 + b^2 - 2ab cos(C).", [
        ("Solving equations", [
            typed("Solve sin(x) = 1/2 for 0 to 360 degrees. Type both angles", "30, 150", "Sine is positive in quadrants 1 and 2: 30 and 180 - 30.", "trig_solutions(sin(theta) - Rational(1, 2), 0, 360)"),
            typed("Solve cos(x) = -1 for 0 to 360 degrees", "180", "The point on the unit circle is at the far left.", "trig_solutions(cos(theta) + 1, 0, 360)"),
            typed("Solve tan(x) = 1 for 0 to 360 degrees. Type both angles", "45, 225", "Tangent repeats every 180 degrees.", "trig_solutions(tan(theta) - 1, 0, 360)"),
            typed("How many solutions does sin(x) = 0.3 have from 0 to 360 degrees?", "2", "The line y = 0.3 crosses one arch of the sine graph twice.", "len([1 for k in range(360) if (math.sin(math.radians(k)) - 0.3) * (math.sin(math.radians(k + 1)) - 0.3) < 0])"),
            pick("Which equation has no solution?", "cos(x) = 2", ["cos(x) = 0", "sin(x) = -1", "tan(x) = 2"], "Sine and cosine never go above 1. Tangent can be anything.", "2 > maximum(cos(x), x)"),
        ]),
        ("Any triangle", [
            typed("A triangle has sides 5 and 8 with a 60 degree angle between them. How long is the third side?", "7", "25 + 64 - 2 x 5 x 8 x 0.5 = 49, and sqrt(49) = 7.", "sqrt(5**2 + 8**2 - 2*5*8*cos(d(60)))"),
            typed("A = 30 degrees, a = 6 and B = 90 degrees. What is b?", "12", "6/sin(30) = 12, and sin(90) = 1.", "6 / sin(d(30)) * sin(d(90))"),
            typed("Area of a triangle with sides 10 and 6 and a 30 degree angle between them", "15", "1/2 x 10 x 6 x sin(30) = 15.", "Rational(1, 2) * 10 * 6 * sin(d(30))"),
            pick("You know all three sides of a triangle and want an angle. Which tool do you start with?", "Cosine law", ["Sine law", "Pythagorean theorem", "SOH CAH TOA"], "The sine law needs an angle to start from, and the others need a right angle."),
            typed("A triangle has sides 3, 5 and 7. How many degrees is the angle across from the 7?", "120", "cos(C) = (9 + 25 - 49)/30 = -1/2, so C = 120.", "acos(Rational(3**2 + 5**2 - 7**2, 2*3*5)) * 180 / pi"),
        ]),
    ]),
])

course("statistics", "Averages to Testing", [
    pick("Which average does one huge value change the most?", "Mean", ["Median", "Mode", "None of them"], "The median only cares about the middle, but the mean uses every value."),
    typed("Mean of 3, 5 and 10", "6", "18 / 3 = 6.", "mean([3, 5, 10])"),
    typed("Probability of rolling a 4 on a fair six-sided die", "1/6", "One face out of six.", "Rational(len([k for k in range(1, 7) if k == 4]), 6)"),
    pick("Eye colour is which kind of data?", "Categorical", ["Continuous", "Discrete numbers", "Ordinal"], "It is a label with no order and no arithmetic."),
], [
    ("Centre & Spread", "The mean is the balance point. The standard deviation says how far values usually sit from it.", [
        ("Averages", [
            typed("The mean of 4 numbers is 9. What is their sum?", "36", "Mean times count: 9 x 4 = 36.", "4 * 9"),
            typed("Median of 4, 9, 1, 7, 6", "6", "In order: 1, 4, 6, 7, 9. The middle is 6.", "median([4, 9, 1, 7, 6])"),
            typed("Four quizzes average 80. What score on a fifth quiz makes the average 82?", "90", "5 x 82 = 410, and 410 - 4 x 80 = 90.", "5*82 - 4*80"),
            typed("A test is worth 60% and homework 40%. You got 70 and 95. What is your final mark?", "80", "0.6 x 70 + 0.4 x 95 = 42 + 38 = 80.", "Rational(60, 100)*70 + Rational(40, 100)*95"),
            pick("House prices: most are near $500k and a few are over $5M. Which average describes a typical house best?", "Median", ["Mean", "Range", "Maximum"], "A few huge prices pull the mean up, but barely move the median."),
        ]),
        ("Spread", [
            typed("Interquartile range when Q1 = 12 and Q3 = 30", "18", "Q3 - Q1 = 18.", "30 - 12"),
            typed("Population variance of 1, 3, 5, 7", "5", "The mean is 4. Squared gaps 9, 1, 1, 9 average to 5.", "pvar([1, 3, 5, 7])"),
            typed("Sample variance of 2, 4, 6", "4", "Squared gaps 4, 0, 4 add to 8. Divide by n - 1 = 2.", "svar([2, 4, 6])"),
            typed("Every value in a list goes up by 10. How much does the standard deviation change?", "0", "The values all move together, so the gaps stay the same.", "pvar([1 + 10, 3 + 10, 8 + 10]) - pvar([1, 3, 8])"),
            pick("Which list has the largest standard deviation?", "1, 1, 9, 9", ["4, 5, 5, 6", "5, 5, 5, 5", "3, 4, 6, 7"], "Its values sit farthest from the mean of 5.", "pvar([1, 1, 9, 9]) > max(pvar([4, 5, 5, 6]), pvar([5, 5, 5, 5]), pvar([3, 4, 6, 7]))"),
        ]),
    ]),
    ("Probability", "For independent events, multiply to get \"and\". For events that cannot both happen, add to get \"or\".", [
        ("One and two events", [
            typed("Two fair coins are tossed. What is the probability of two heads?", "1/4", "1/2 x 1/2 = 1/4.", "Rational(1, 2)**2"),
            typed("A bag has 3 red and 5 blue balls. What is the probability of red?", "3/8", "3 of the 8 balls are red.", "Rational(3, 3 + 5)"),
            typed("Two dice are rolled. What is the probability that the sum is 7?", "1/6", "6 of the 36 outcomes add to 7.", "Rational(len([1 for a in range(1, 7) for b in range(1, 7) if a + b == 7]), 36)"),
            typed("The chance of rain is 0.35. What is the chance of no rain?", "0.65", "1 - 0.35 = 0.65.", "1 - Rational('0.35')"),
            typed("Probability of at least one head in three coin tosses", "7/8", "Only one of the 8 outcomes has no heads.", "1 - Rational(1, 2)**3"),
        ]),
        ("Conditional probability", [
            typed("A bag has 4 red and 6 blue balls. You draw two without putting back. What is the probability both are red?", "2/15", "4/10 x 3/9 = 12/90 = 2/15.", "Rational(4, 4 + 6) * Rational(4 - 1, 4 + 6 - 1)"),
            typed("P(A and B) = 0.12 and P(B) = 0.4. What is P(A given B)?", "0.3", "0.12 / 0.4 = 0.3.", "Rational('0.12') / Rational('0.4')"),
            typed("P(A) = 0.5, P(B) = 0.3 and P(A and B) = 0.1. What is P(A or B)?", "0.7", "0.5 + 0.3 - 0.1 = 0.7. Take away the overlap once.", "Rational('0.5') + Rational('0.3') - Rational('0.1')"),
            pick("A card is a face card. What is the probability it is a king?", "1/3", ["1/13", "1/12", "1/4"], "12 face cards, and 4 of them are kings.", "Rational(4, 12)"),
            pick("A and B are independent. P(A given B) is", "P(A)", ["P(B)", "P(A) + P(B)", "0"], "Knowing B tells you nothing about A."),
        ]),
    ]),
    ("Counting & Distributions", "Order matters in a permutation and does not in a combination.", [
        ("Counting", [
            typed("How many ways can 4 people stand in a line?", "24", "4 x 3 x 2 x 1 = 24.", "factorial(4)"),
            typed("How many ways can you pick 2 people from 6 for a team?", "15", "6 x 5 / 2 = 15.", "binomial(6, 2)"),
            typed("Gold, silver and bronze go to 3 of 5 runners. How many results are possible?", "60", "Order matters: 5 x 4 x 3 = 60.", "ff(5, 3)"),
            typed("3 shirts, 4 trousers and 2 pairs of shoes. How many outfits?", "24", "3 x 4 x 2 = 24.", "3 * 4 * 2"),
            pairs([["5!", "120"], ["C(4, 2)", "6"], ["P(5, 2)", "20"], ["C(7, 1)", "7"]], "C ignores order and P counts it.", ["factorial(5)", "binomial(4, 2)", "ff(5, 2)", "binomial(7, 1)"]),
        ]),
        ("Expected value and binomial", [
            typed("Expected value of one roll of a fair six-sided die", "3.5", "(1 + 2 + 3 + 4 + 5 + 6) / 6 = 21/6 = 3.5.", "mean(range(1, 6 + 1))"),
            typed("A ticket pays $100 with probability 0.02 and nothing otherwise. What is its expected value in dollars?", "2", "100 x 0.02 = 2.", "100 * Rational('0.02')"),
            typed("Probability of exactly 2 heads in 4 tosses of a fair coin", "3/8", "C(4, 2) = 6 ways out of 16.", "binomial(4, 2) * Rational(1, 2)**4"),
            typed("20 shots, each with a 0.7 chance of going in. How many do you expect to go in?", "14", "n times p: 20 x 0.7 = 14.", "20 * Rational('0.7')"),
            typed("Variance of a binomial with n = 100 and p = 0.5", "25", "np(1 - p) = 100 x 0.5 x 0.5 = 25.", "100 * Rational('0.5') * (1 - Rational('0.5'))"),
        ]),
    ]),
    ("The Normal Curve", "A z-score counts standard deviations from the mean: z = (value - mean) / standard deviation.", [
        ("z-scores", [
            typed("Mean 70, standard deviation 8. What is the z-score of 86?", "2", "(86 - 70) / 8 = 2.", "Rational(86 - 70, 8)"),
            typed("Mean 50, standard deviation 10. What is the z-score of 35?", "-1.5", "(35 - 50) / 10 = -1.5.", "Rational(35 - 50, 10)"),
            typed("Mean 100, standard deviation 15. Which score has z = 2?", "130", "100 + 2 x 15 = 130.", "100 + 2*15"),
            pick("You got 80 in maths (mean 70, SD 10) and 75 in art (mean 60, SD 5). Which is better compared with the class?", "Art", ["Maths", "They are equal", "Not enough information"], "Art has z = 3 and maths has z = 1.", "Rational(75 - 60, 5) > Rational(80 - 70, 10)"),
            pick("A z-score of 0 means the value is", "Equal to the mean", ["Impossible", "The smallest value", "One SD below the mean"], "It is zero standard deviations away from the mean."),
        ]),
        ("The 68-95-99.7 rule", [
            pick("About what share of a normal distribution is within 1 standard deviation of the mean?", "68%", ["50%", "95%", "99.7%"], "The rule is 68, 95, 99.7 for 1, 2 and 3 standard deviations.", "rnd(Rational(str(math.erf(1 / math.sqrt(2)))) * 100)"),
            pick("Heights have mean 170 cm and SD 10 cm. About 95% of people are between", "150 and 190 cm", ["160 and 180 cm", "140 and 200 cm", "165 and 175 cm"], "Two standard deviations each way: 170 - 20 and 170 + 20.", "(170 - 2*10, 170 + 2*10) == (150, 190) and round(100 * math.erf(2 / math.sqrt(2))) == 95"),
            typed("About what percent of a normal distribution is above the mean?", "50", "The curve is symmetric about the mean.", "Rational(100, 2)"),
            pick("About what percent of a normal distribution is more than 2 standard deviations above the mean?", "2.5%", ["5%", "16%", "0.15%"], "About 5% is outside 2 SD, and half of that is on the high side.", "rnd(Rational(100 - 95, 2), 1)"),
            pick("Means of many large random samples form a shape close to", "A normal curve", ["A flat line", "Whatever shape the population has", "A U shape"], "That is the central limit theorem."),
        ]),
    ]),
    ("Samples & Testing", "A p-value is the chance of data at least this extreme if the null hypothesis were true. It is not the chance that the null is true.", [
        ("Sampling and relationships", [
            pick("A radio show asks listeners to call in with their opinion. This sample is", "Voluntary response", ["Simple random", "Stratified", "Systematic"], "People choose themselves, so strong opinions are overrepresented."),
            pick("Ice cream sales and drownings rise together. The best explanation is", "Hot weather raises both", ["Ice cream causes drowning", "Drowning causes ice cream sales", "The data must be wrong"], "A third factor can drive both. Correlation is not causation."),
            pick("Which correlation is the strongest?", "-0.9", ["0.7", "0.2", "-0.4"], "Strength is the distance from 0. The sign only gives the direction.", "max((Rational('-0.9'), Rational('0.7'), Rational('0.2'), Rational('-0.4')), key=abs)"),
            typed("A line of best fit is y = 3x + 10. What does it predict for x = 5?", "25", "3 x 5 + 10 = 25.", "3*5 + 10"),
            typed("The standard deviation is 12 and the sample size is 36. What is the standard error of the mean?", "2", "12 / sqrt(36) = 2.", "12 / sqrt(36)"),
        ]),
        ("Testing an idea", [
            pick("The null hypothesis usually says", "There is no effect", ["There is a big effect", "The sample is too small", "The test is wrong"], "The test asks whether the data would be surprising if nothing were going on."),
            pick("p = 0.03 and the cutoff is 0.05. You should", "Reject the null hypothesis", ["Accept the null as proven", "Fail to reject the null", "Change the cutoff to 0.01"], "0.03 is below 0.05, so the result is statistically significant.", "Rational('0.03') < Rational('0.05')"),
            pick("Rejecting a null hypothesis that is actually true is called", "A type I error", ["A type II error", "Sampling error", "Bias"], "Type I is a false alarm. Type II is a miss."),
            pick("Four times the sample size makes the standard error", "Half as big", ["A quarter as big", "Twice as big", "The same"], "It shrinks with the square root: sqrt(4) = 2.", "1 / sqrt(4) == Rational(1, 2)"),
            pick("A 95% confidence interval for a mean is 40 to 50. The sample mean is", "45", ["40", "50", "95"], "The interval is centred on the sample mean.", "Rational(40 + 50, 2)"),
        ]),
    ]),
])

M = Matrix
course("linear_algebra", "Vectors to Eigenvalues", [
    typed("Subtract vectors [5,7] - [2,3]", "[3,4]", "Subtract each part: 5 - 2 and 7 - 3.", "M([5, 7]) - M([2, 3])"),
    typed("Dot product of [2,0] and [0,5]", "0", "2 x 0 + 0 x 5 = 0, so they are perpendicular.", "M([2, 0]).dot(M([0, 5]))"),
    pick("A matrix with 2 rows and 3 columns has how many entries?", "6", ["5", "8", "9"], "2 x 3 = 6.", "zeros(2, 3).shape[0] * zeros(2, 3).shape[1]"),
    pick("A square matrix that equals its own transpose is called", "Symmetric", ["Singular", "Diagonal", "Triangular"], "It mirrors across the main diagonal."),
], [
    ("Vectors", "The dot product multiplies matching parts and adds. It is zero exactly when the vectors are perpendicular.", [
        ("Length and combinations", [
            typed("Length of [6,8]", "10", "sqrt(36 + 64) = 10.", "M([6, 8]).norm()"),
            typed("Length of [1,2,2]", "3", "sqrt(1 + 4 + 4) = 3.", "M([1, 2, 2]).norm()"),
            typed("2[1,3] + 3[2,0]", "[8,6]", "[2,6] + [6,0] = [8,6].", "2*M([1, 3]) + 3*M([2, 0])"),
            pick("Unit vector in the direction of [3,4]", "[3/5, 4/5]", ["[1, 1]", "[3, 4]", "[4/5, 3/5]"], "Divide by the length, which is 5.", "M([3, 4]) / M([3, 4]).norm()"),
            pick("[2,1] + c[1,-1] = [5,-2]. What is c?", "3", ["-3", "2", "1"], "2 + c = 5 gives c = 3, and 1 - 3 = -2 agrees.", "solve(list(M([2, 1]) + x*M([1, -1]) - M([5, -2])), x)[x]"),
        ]),
        ("Dot and cross products", [
            typed("Dot product of [1,2,3] and [4,5,6]", "32", "4 + 10 + 18 = 32.", "M([1, 2, 3]).dot(M([4, 5, 6]))"),
            pick("Which vector is perpendicular to [2,3]?", "[-3, 2]", ["[3, 2]", "[2, -3]", "[-2, -3]"], "2 x (-3) + 3 x 2 = 0.", "M([2, 3]).dot(M([-3, 2])) == 0 and all(M([2, 3]).dot(M(v)) != 0 for v in ([3, 2], [2, -3], [-2, -3]))"),
            typed("What value of k makes [1,k] perpendicular to [4,2]?", "-2", "4 + 2k = 0, so k = -2.", "solset(M([1, x]).dot(M([4, 2])))"),
            typed("Cross product of [1,0,0] and [0,1,0]", "[0,0,1]", "x cross y is z.", "M([1, 0, 0]).cross(M([0, 1, 0]))"),
            typed("Two unit vectors have dot product 1/2. How many degrees is the angle between them?", "60", "cos(60) = 1/2.", "acos(Rational(1, 2)) * 180 / pi"),
        ]),
    ]),
    ("Matrix Arithmetic", "To multiply matrices, take rows of the first times columns of the second. The inside sizes must match.", [
        ("Multiplying", [
            pick("[[1,2],[3,4]] times [[0,1],[1,0]]", "[[2,1],[4,3]]", ["[[3,4],[1,2]]", "[[0,2],[3,0]]", "[[1,2],[3,4]]"], "Multiplying on the right by this matrix swaps the columns.", "M([[1, 2], [3, 4]]) * M([[0, 1], [1, 0]])"),
            typed("[[2,1],[0,3]] times the column [4,5]", "[13,15]", "2 x 4 + 1 x 5 = 13 and 0 x 4 + 3 x 5 = 15.", "M([[2, 1], [0, 3]]) * M([4, 5])"),
            pick("A is 2 by 3 and B is 3 by 4. What size is AB?", "2 by 4", ["3 by 3", "4 by 2", "AB does not exist"], "The inside 3s match, and the outside sizes remain.", "(zeros(2, 3) * zeros(3, 4)).shape == (2, 4)"),
            pick("For most square matrices A and B, AB and BA are", "Different", ["Equal", "Both zero", "Inverses"], "Matrix multiplication does not commute.", "M([[1, 2], [3, 4]]) * M([[0, 1], [1, 0]]) != M([[0, 1], [1, 0]]) * M([[1, 2], [3, 4]])"),
            pick("(AB)^T is equal to", "B^T A^T", ["A^T B^T", "AB", "BA"], "The order flips when you transpose a product.", "(M([[1, 2], [3, 4]]) * M([[0, 5], [1, 7]])).T == M([[0, 5], [1, 7]]).T * M([[1, 2], [3, 4]]).T"),
        ]),
        ("Determinants", [
            typed("Determinant of [[3,1],[4,2]]", "2", "3 x 2 - 1 x 4 = 2.", "M([[3, 1], [4, 2]]).det()"),
            typed("Determinant of [[2,6],[1,3]]", "0", "2 x 3 - 6 x 1 = 0, because the first row is twice the second.", "M([[2, 6], [1, 3]]).det()"),
            typed("Determinant of [[2,5,7],[0,3,1],[0,0,4]]", "24", "The matrix is triangular, so multiply the diagonal: 2 x 3 x 4.", "M([[2, 5, 7], [0, 3, 1], [0, 0, 4]]).det()"),
            typed("det(A) = 3 and det(B) = 5. What is det(AB)?", "15", "Determinants multiply.", "3 * 5"),
            typed("A is 2 by 2 with det(A) = 4. What is det(3A)?", "36", "Each of the 2 rows is scaled by 3: 9 x 4 = 36.", "3**2 * 4"),
        ]),
    ]),
    ("Systems & Inverses", "The inverse of [[a,b],[c,d]] is 1/(ad - bc) times [[d,-b],[-c,a]].", [
        ("Solving systems", [
            typed("x + 2y = 8 and 3x - 2y = 0. What is x?", "2", "Add the equations: 4x = 8.", "solve([Eq(x + 2*y, 8), Eq(3*x - 2*y, 0)], [x, y])[x]"),
            pick("Which is an allowed row operation?", "Add twice one row to another", ["Multiply a row by 0", "Square every entry", "Swap a row with a column"], "You may swap rows, scale a row by a nonzero number, or add a multiple of one row to another."),
            pick("Row reduction ends with the row [0 0 | 5]. The system has", "No solution", ["One solution", "Infinitely many solutions", "Two solutions"], "The row says 0 = 5, which is impossible.", "Eq(0, 5) == False"),
            pick("x + y = 3 and 2x + 2y = 6 have", "Infinitely many solutions", ["No solution", "One solution", "Two solutions"], "The second equation is twice the first, so they are the same line.", "M([[1, 1, 3], [2, 2, 6]]).rank() == 1"),
            typed("3 unknowns and a coefficient matrix of rank 2. The system has solutions. How many free variables?", "1", "Unknowns minus rank: 3 - 2 = 1.", "3 - 2"),
        ]),
        ("Inverses", [
            pick("Inverse of [[2,0],[0,4]]", "[[1/2,0],[0,1/4]]", ["[[-2,0],[0,-4]]", "[[4,0],[0,2]]", "[[0,1/2],[1/4,0]]"], "Flip each diagonal entry.", "M([[2, 0], [0, 4]]).inv()"),
            pick("Inverse of [[2,1],[1,1]]", "[[1,-1],[-1,2]]", ["[[1,1],[1,2]]", "[[-2,-1],[-1,-1]]", "[[2,-1],[-1,1]]"], "The determinant is 1, so swap the diagonal and change the other two signs.", "M([[2, 1], [1, 1]]).inv()"),
            typed("det(A) = 5. What is det(A^-1)?", "1/5", "det(A) times det(A^-1) must be 1.", "Rational(1, 5)"),
            pick("Which matrix has no inverse?", "[[1,2],[2,4]]", ["[[1,0],[0,1]]", "[[1,2],[3,4]]", "[[0,1],[1,0]]"], "Its determinant is 4 - 4 = 0.", "M([[1, 2], [2, 4]]).det() == 0 and all(M(v).det() != 0 for v in ([[1, 0], [0, 1]], [[1, 2], [3, 4]], [[0, 1], [1, 0]]))"),
            pick("(AB)^-1 is equal to", "B^-1 A^-1", ["A^-1 B^-1", "AB", "BA"], "Undo the last step first, like taking off shoes before socks.", "(M([[1, 2], [3, 4]]) * M([[2, 5], [1, 3]])).inv() == M([[2, 5], [1, 3]]).inv() * M([[1, 2], [3, 4]]).inv()"),
        ]),
    ]),
    ("Spaces & Maps", "Rank plus nullity equals the number of columns. Rank counts the independent directions.", [
        ("Independence and dimension", [
            pick("Which pair of vectors is linearly dependent?", "[1,2] and [3,6]", ["[1,0] and [0,1]", "[1,2] and [2,1]", "[1,1] and [1,-1]"], "[3,6] is 3 times [1,2].", "M([[1, 2], [3, 6]]).rank() == 1 and all(M(v).rank() == 2 for v in ([[1, 0], [0, 1]], [[1, 2], [2, 1]], [[1, 1], [1, -1]]))"),
            typed("Rank of [[1,2,3],[2,4,6]]", "1", "The second row is twice the first.", "M([[1, 2, 3], [2, 4, 6]]).rank()"),
            typed("A matrix has 5 columns and rank 3. What is the dimension of its null space?", "2", "5 - 3 = 2.", "5 - 3"),
            pick("How many vectors are in a basis of 3D space?", "3", ["2", "1", "6"], "Every basis of a space has the same size, its dimension.", "eye(3).rank()"),
            pick("Which set is a subspace of the plane?", "The line y = 2x", ["The line y = 2x + 1", "The circle x^2 + y^2 = 1", "The points with x > 0"], "A subspace must contain the zero vector and be closed under adding and scaling."),
        ]),
        ("Linear maps", [
            pick("What does [[0,-1],[1,0]] do to the plane?", "Rotates it 90 degrees counterclockwise", ["Rotates it 90 degrees clockwise", "Reflects it over the x-axis", "Doubles every length"], "[1,0] goes to [0,1].", "M([[0, -1], [1, 0]]) == M([[cos(d(90)), -sin(d(90))], [sin(d(90)), cos(d(90))]])"),
            pick("Which matrix reflects over the x-axis?", "[[1,0],[0,-1]]", ["[[-1,0],[0,1]]", "[[0,1],[1,0]]", "[[-1,0],[0,-1]]"], "It keeps x and flips the sign of y.", "M([[1, 0], [0, -1]])"),
            typed("A map has matrix [[2,0],[0,3]]. A shape with area 5 becomes what area?", "30", "Area scales by the determinant: 6 x 5 = 30.", "M([[2, 0], [0, 3]]).det() * 5"),
            pick("T is linear, T([1,0]) = [2,1] and T([0,1]) = [0,3]. What is T([1,1])?", "[2,4]", ["[2,3]", "[3,4]", "[0,3]"], "Add the two outputs: [2,1] + [0,3].", "M([[2, 0], [1, 3]]) * M([1, 1])"),
            pick("Which map is linear?", "T(x, y) = (2x, x + y)", ["T(x, y) = (x + 1, y)", "T(x, y) = (xy, y)", "T(x, y) = (x^2, y)"], "Linear maps send zero to zero and have no products or powers of the variables."),
        ]),
    ]),
    ("Eigenvalues & Orthogonality", "An eigenvector keeps its direction: Av = kv. The eigenvalues add up to the trace and multiply to the determinant.", [
        ("Eigenvalues", [
            typed("Larger eigenvalue of [[2,1],[1,2]]", "3", "(2 - k)^2 = 1 gives k = 1 or k = 3.", "Max(*M([[2, 1], [1, 2]]).eigenvals())"),
            typed("Both eigenvalues of [[4,1],[2,3]]", "2, 5", "They add to 7 and multiply to 10.", "set(M([[4, 1], [2, 3]]).eigenvals())"),
            pick("Which is an eigenvector of [[2,1],[1,2]]?", "[1, 1]", ["[1, 0]", "[2, 1]", "[0, 1]"], "The matrix sends [1,1] to [3,3], which is 3 times [1,1].", "M([[2, 1], [1, 2]]) * M([1, 1]) == 3*M([1, 1]) and all(M.hstack(M([[2, 1], [1, 2]]) * M(v), M(v)).rank() == 2 for v in ([1, 0], [2, 1], [0, 1]))"),
            typed("A 2 by 2 matrix has trace 9 and one eigenvalue 4. What is the other?", "5", "The eigenvalues add to the trace: 9 - 4 = 5.", "9 - 4"),
            pick("A matrix has 0 as an eigenvalue. Then it is", "Singular", ["Invertible", "Symmetric", "The identity"], "The determinant is the product of the eigenvalues, so it is 0."),
        ]),
        ("Projections and orthogonality", [
            typed("Project [3,4] onto [1,0]", "[3,0]", "Keep the part along the x-axis.", "M([3, 4]).project(M([1, 0]))"),
            typed("Project [2,4] onto [1,1]", "[3,3]", "The dot product is 6 and [1,1] has squared length 2, so take 3 copies.", "M([2, 4]).project(M([1, 1]))"),
            pick("An orthogonal matrix Q satisfies", "Q^T Q = I", ["Q^2 = Q", "Q^T = Q", "det(Q) = 0"], "Its columns are perpendicular unit vectors, so its inverse is its transpose."),
            pick("Eigenvectors of a real symmetric matrix with different eigenvalues are", "Perpendicular", ["Parallel", "Equal", "Always unit length"], "This is part of the spectral theorem."),
            pairs([["trace of [[1,2],[3,5]]", "6"], ["det of [[1,2],[3,5]]", "-1"], ["rank of [[1,2],[2,4]]", "1"], ["length of [0,5]", "5"]], "Trace adds the diagonal, and a determinant can be negative.", ["M([[1, 2], [3, 5]]).trace()", "M([[1, 2], [3, 5]]).det()", "M([[1, 2], [2, 4]]).rank()", "M([0, 5]).norm()"]),
        ]),
    ]),
])

course("logic", "Connectives to Proof", [
    typed("FALSE XOR TRUE", "TRUE", "XOR is true when exactly one side is true.", "False ^ True"),
    typed("NOT FALSE AND TRUE", "TRUE", "NOT goes first: TRUE AND TRUE.", "(not False) and True"),
    pick("What does OR mean in logic?", "At least one is true", ["Exactly one is true", "Both are true", "Neither is true"], "Logical OR includes the case where both are true."),
    pick("The converse of \"If P then Q\" is", "If Q then P", ["If NOT Q then NOT P", "If NOT P then NOT Q", "P and NOT Q"], "Swap the two halves. The converse does not have to be true."),
], [
    ("Truth Tables", "With n variables a truth table has 2^n rows. NOT is done first, then AND, then OR.", [
        ("Working out values", [
            typed("(TRUE AND FALSE) OR TRUE", "TRUE", "FALSE OR TRUE is TRUE.", "(True and False) or True"),
            typed("NOT (TRUE OR FALSE)", "FALSE", "TRUE OR FALSE is TRUE, and NOT flips it.", "not (True or False)"),
            typed("(TRUE XOR FALSE) AND (FALSE OR FALSE)", "FALSE", "TRUE AND FALSE is FALSE.", "(True ^ False) and (False or False)"),
            typed("How many rows does a truth table for 4 variables need?", "16", "2^4 = 16.", "2**4"),
            typed("In how many of the 4 rows is P OR Q true?", "3", "It fails only when both are false.", "rows(lambda p, q: p or q, 2) if 2**2 == 4 else None"),
        ]),
        ("Same meaning", [
            pick("NOT (P OR Q) means the same as", "NOT P AND NOT Q", ["NOT P OR NOT Q", "P AND Q", "NOT P OR Q"], "De Morgan: the NOT goes to both parts and OR becomes AND.", "equiv(lambda p, q: not (p or q), lambda p, q: not p and not q) and not equiv(lambda p, q: not (p or q), lambda p, q: not p or not q) and not equiv(lambda p, q: not (p or q), lambda p, q: p and q) and not equiv(lambda p, q: not (p or q), lambda p, q: not p or q)"),
            pick("Which statement is always true?", "P OR NOT P", ["P AND NOT P", "P OR Q", "P AND Q"], "P is either true or false, so one half always holds.", "rows(lambda p: p or not p, 1) == 2 and rows(lambda p: p and not p, 1) < 2 and rows(lambda p, q: p or q) < 4 and rows(lambda p, q: p and q) < 4"),
            pick("P AND (Q OR R) means the same as", "(P AND Q) OR (P AND R)", ["(P OR Q) AND (P OR R)", "(P AND Q) OR R", "P OR (Q AND R)"], "AND spreads over OR, like multiplying over adding.", "equiv(lambda p, q, r: p and (q or r), lambda p, q, r: (p and q) or (p and r), 3) and not equiv(lambda p, q, r: p and (q or r), lambda p, q, r: (p or q) and (p or r), 3) and not equiv(lambda p, q, r: p and (q or r), lambda p, q, r: (p and q) or r, 3) and not equiv(lambda p, q, r: p and (q or r), lambda p, q, r: p or (q and r), 3)"),
            pick("P XOR Q means the same as", "(P OR Q) AND NOT (P AND Q)", ["P OR Q", "NOT P AND NOT Q", "P AND NOT Q"], "One or the other, but not both.", "equiv(lambda p, q: p ^ q, lambda p, q: (p or q) and not (p and q)) and not equiv(lambda p, q: p ^ q, lambda p, q: p or q) and not equiv(lambda p, q: p ^ q, lambda p, q: not p and not q) and not equiv(lambda p, q: p ^ q, lambda p, q: p and not q)"),
            pairs([["P AND Q", "true in 1 of 4 rows"], ["P XOR Q", "true in 2 of 4 rows"], ["P OR Q", "true in 3 of 4 rows"], ["P AND NOT P", "never true"]], "Counting the true rows tells the connectives apart.", ["rows(lambda p, q: p and q) == 1", "rows(lambda p, q: p ^ q) == 2", "rows(lambda p, q: p or q) == 3", "rows(lambda p: p and not p, 1) == 0"]),
        ]),
    ]),
    ("If and Then", "\"If P then Q\" is false in one case only: P is true and Q is false.", [
        ("When is it true?", [
            typed("IF TRUE THEN FALSE", "FALSE", "The promise was broken: P happened and Q did not.", "imp(True, False)"),
            typed("IF FALSE THEN TRUE", "TRUE", "P never happened, so the promise was not broken.", "imp(False, True)"),
            typed("IF FALSE THEN FALSE", "TRUE", "P never happened, so the statement holds.", "imp(False, False)"),
            pick("\"If P then Q\" means the same as", "NOT P OR Q", ["P AND Q", "P OR NOT Q", "NOT P AND Q"], "Either P fails, or Q holds.", "equiv(imp, lambda p, q: not p or q) and not equiv(imp, lambda p, q: p and q) and not equiv(imp, lambda p, q: p or not q) and not equiv(imp, lambda p, q: not p and q)"),
            pick("The opposite (negation) of \"If P then Q\" is", "P AND NOT Q", ["If P then NOT Q", "If NOT P then NOT Q", "NOT P AND Q"], "It is false exactly when P is true and Q is false.", "equiv(lambda p, q: not imp(p, q), lambda p, q: p and not q) and not equiv(lambda p, q: not imp(p, q), lambda p, q: imp(p, not q)) and not equiv(lambda p, q: not imp(p, q), lambda p, q: imp(not p, not q)) and not equiv(lambda p, q: not imp(p, q), lambda p, q: not p and q)"),
        ]),
        ("Converse and contrapositive", [
            pick("Which is always equivalent to \"If it rains, the street is wet\"?", "If the street is dry, it is not raining", ["If the street is wet, it is raining", "If it is not raining, the street is dry", "It is raining and the street is wet"], "The contrapositive swaps the halves and negates both.", "equiv(imp, lambda p, q: imp(not q, not p)) and not equiv(imp, lambda p, q: imp(q, p)) and not equiv(imp, lambda p, q: imp(not p, not q)) and not equiv(imp, lambda p, q: p and q)"),
            pick("\"P if and only if Q\" is true when", "P and Q have the same value", ["P is true", "At least one is true", "P and Q differ"], "Both true or both false.", "equiv(lambda p, q: imp(p, q) and imp(q, p), lambda p, q: p == q)"),
            pick("\"P only if Q\" means", "If P then Q", ["If Q then P", "P and Q", "If NOT P then Q"], "P cannot happen without Q, so P guarantees Q."),
            pick("Being a square is ___ for being a rectangle", "Sufficient", ["Necessary", "Necessary and sufficient", "Neither"], "Every square is a rectangle, but a rectangle need not be a square."),
            pairs([["Statement", "If P then Q"], ["Converse", "If Q then P"], ["Inverse", "If NOT P then NOT Q"], ["Contrapositive", "If NOT Q then NOT P"]], "Only the contrapositive always matches the original."),
        ]),
    ]),
    ("Arguments", "An argument is valid when the conclusion must be true if the premises are. Valid does not mean the premises are true.", [
        ("Valid forms", [
            pick("If P then Q. Q is false. What follows?", "P is false", ["P is true", "Q is true", "Nothing"], "This is modus tollens. If P were true, Q would be too.", "valid([imp, lambda p, q: not q], lambda p, q: not p) and not valid([imp, lambda p, q: not q], lambda p, q: p)"),
            pick("P or Q. P is false. What follows?", "Q is true", ["Q is false", "P is true", "Nothing"], "One of them must hold, and it is not P.", "valid([lambda p, q: p or q, lambda p, q: not p], lambda p, q: q) and not valid([lambda p, q: p or q, lambda p, q: not p], lambda p, q: not q)"),
            pick("If P then Q. If Q then R. What follows?", "If P then R", ["If R then P", "P and R", "If Q then P"], "Chain the two steps together.", "valid([lambda p, q, r: imp(p, q), lambda p, q, r: imp(q, r)], lambda p, q, r: imp(p, r), 3) and not valid([lambda p, q, r: imp(p, q), lambda p, q, r: imp(q, r)], lambda p, q, r: imp(r, p), 3) and not valid([lambda p, q, r: imp(p, q), lambda p, q, r: imp(q, r)], lambda p, q, r: p and r, 3) and not valid([lambda p, q, r: imp(p, q), lambda p, q, r: imp(q, r)], lambda p, q, r: imp(q, p), 3)"),
            pick("All cats are mammals. Tom is a cat. So Tom is a mammal. This argument is", "Valid", ["Invalid", "Circular", "A guess"], "If both premises hold, the conclusion cannot fail."),
            pick("All fish can fly. Nemo is a fish. So Nemo can fly. This argument is", "Valid, but a premise is false", ["Invalid", "Valid and sound", "Invalid, but the conclusion is true"], "The form is fine. It is not sound, because not all fish can fly."),
        ]),
        ("Spot the mistake", [
            pick("If it rained, the grass is wet. The grass is wet. So it rained. What is wrong?", "The grass could be wet for another reason", ["Nothing, it is valid", "Rain does not wet grass", "The grass is not wet"], "This is affirming the consequent. A sprinkler would do it too.", "not valid([imp, lambda p, q: q], lambda p, q: p)"),
            pick("\"You are wrong because you are always late.\" This is", "Ad hominem", ["Straw man", "Circular reasoning", "False dilemma"], "It attacks the person and not the claim."),
            pick("\"Either you agree with me or you hate this town.\" This is", "False dilemma", ["Ad hominem", "Slippery slope", "Appeal to authority"], "It pretends there are only two options."),
            pick("\"This book is true because it says so.\" This is", "Circular reasoning", ["Straw man", "False dilemma", "Ad hominem"], "The conclusion is used as its own proof."),
            pick("If P then Q. P is false. What follows about Q?", "Nothing", ["Q is false", "Q is true", "P is true"], "Q could still be true for another reason.", "not valid([imp, lambda p, q: not p], lambda p, q: q) and not valid([imp, lambda p, q: not p], lambda p, q: not q)"),
        ]),
    ]),
    ("All and Some", "To disprove \"all\", find one exception. The opposite of \"all are\" is \"at least one is not\".", [
        ("Quantifiers", [
            pick("The negation of \"All birds can fly\" is", "At least one bird cannot fly", ["No birds can fly", "Most birds can fly", "All birds cannot fly"], "One exception is enough to break \"all\"."),
            pick("The negation of \"Some student passed\" is", "No student passed", ["Some student failed", "All students passed", "Not all students passed"], "If it is false that even one passed, none did."),
            pick("Which number disproves \"Every prime is odd\"?", "2", ["9", "3", "1"], "2 is prime and even.", "[k for k in (2, 9, 3, 1) if isprime(k) and k % 2 == 0][0]"),
            pick("\"For every whole number n, n^2 >= n\" is", "True", ["False", "True only for n > 1", "Neither"], "It holds for 0 and 1, and from there n x n is at least n.", "all(k**2 >= k for k in range(1000))"),
            pick("\"There is a real number whose square is negative\" is", "False", ["True", "True for fractions", "True for negative numbers"], "A real number times itself is never below 0.", "solveset(x**2 < 0, x, S.Reals) == S.EmptySet"),
        ]),
        ("Sets", [
            pick("{1, 2, 3} and {3, 4}: what is their intersection?", "{3}", ["{1, 2, 3, 4}", "{1, 2}", "{4}"], "The intersection holds what is in both.", "{1, 2, 3} & {3, 4} == {3}"),
            typed("How many elements are in the union of {1, 2, 3} and {3, 4, 5}?", "5", "{1, 2, 3, 4, 5}. The 3 is counted once.", "len({1, 2, 3} | {3, 4, 5})"),
            typed("How many subsets does a set with 3 elements have?", "8", "Each element is in or out: 2^3 = 8.", "2**3"),
            typed("20 people like tea, 15 like coffee and 5 like both. How many like at least one?", "30", "20 + 15 - 5 = 30, so nobody is counted twice.", "20 + 15 - 5"),
            pick("Some A are B. All B are C. What follows?", "Some A are C", ["All A are C", "All C are A", "No A are C"], "The As that are B are also C.", FACT),
        ]),
    ]),
    ("Puzzles & Proof", "To prove something by contradiction, assume it is false and show that this cannot work.", [
        ("Knights and knaves", [
            pick("Knights always tell the truth and knaves always lie. Ann says \"We are both knaves.\" What are Ann and Bob?", "Ann is a knave, Bob is a knight", ["Both knaves", "Both knights", "Ann is a knight, Bob is a knave"], "A knight could not say it, so Ann lies, and then they are not both knaves.", "[r for r in itertools.product([True, False], repeat=2) if r[0] == (not r[0] and not r[1])] == [(False, True)]"),
            pick("Ann says \"Bob is a knave.\" Bob says \"We are the same kind.\" Who is the knight?", "Ann", ["Bob", "Both", "Neither"], "If Bob were a knight they would be the same kind, making Ann a knight who called him a knave.", "[r for r in itertools.product([True, False], repeat=2) if r[0] == (not r[1]) and r[1] == (r[0] == r[1])] == [(True, False)]"),
            pick("Someone on the island says \"I am a knave.\" This is", "Impossible", ["Said by a knight", "Said by a knave", "Said by either"], "A knight would be lying and a knave would be telling the truth.", "[r for r in (True, False) if r == (not r)] == []"),
            pick("One of three boxes holds a prize. A: \"It is here.\" B: \"It is not here.\" C: \"It is not in A.\" Only one label is true. Where is the prize?", "Box B", ["Box A", "Box C", "It cannot be known"], "In B, only label C is true. In A, labels A and B are true. In C, labels B and C are true.", "[k for k in 'ABC' if [k == 'A', k != 'B', k != 'A'].count(True) == 1] == ['B']"),
            pick("Cy is taller than Di. Di is taller than Ed. Flo is shorter than Ed. Who is the second tallest?", "Di", ["Cy", "Ed", "Flo"], "In order: Cy, Di, Ed, Flo.", "{o[1] for o in itertools.permutations('CDEF') if o.index('C') < o.index('D') < o.index('E') < o.index('F')} == {'D'}"),
        ]),
        ("Patterns and proof", [
            typed("Next number: 2, 6, 12, 20, 30, ?", "42", "The steps grow by 2: 4, 6, 8, 10, so add 12.", "[k*(k + 1) for k in range(1, 7)][-1] if [k*(k + 1) for k in range(1, 6)] == [2, 6, 12, 20, 30] else None"),
            typed("Next number: 1, 1, 2, 3, 5, 8, ?", "13", "Each number is the sum of the two before it: 5 + 8.", "fibonacci(7) if [fibonacci(k) for k in range(1, 7)] == [1, 1, 2, 3, 5, 8] else None"),
            pick("The sum of two odd numbers is always", "Even", ["Odd", "Prime", "A multiple of 4"], "(2a + 1) + (2b + 1) = 2(a + b + 1).", "all((a + b) % 2 == 0 for a in range(1, 50, 2) for b in range(1, 50, 2)) and (1 + 5) % 4 != 0"),
            pick("13 people are in a room. What must be true?", "Two share a birth month", ["Two share a birthday", "Every month has a birthday", "One was born in January"], "12 months cannot hold 13 people without a repeat. This is the pigeonhole principle.", "13 > 12"),
            pick("Proof by induction needs a first case and", "A step from n to n + 1", ["A contradiction", "Ten examples", "A picture"], "The first domino falls, and each one knocks over the next."),
        ]),
    ]),
])


TITLES = {  # unit 1 was called "All" with lessons "Lesson 1" to "Lesson 3"
    "arithmetic": ("The Basics", ["Four operations", "Parts and factors", "Mixed practice"]),
    "algebra": ("The Basics", ["First equations", "Functions and forms", "Mixed practice"]),
    "geometry": ("The Basics", ["Area and perimeter", "Shapes and formulas", "Mixed practice"]),
    "trigonometry": ("The Basics", ["First values", "Names and formulas", "Mixed practice"]),
    "statistics": ("The Basics", ["Averages", "Counting and curves", "Mixed practice"]),
    "linear_algebra": ("The Basics", ["Vectors and determinants", "Words to know", "Mixed practice"]),
    "logic": ("The Basics", ["AND, OR, NOT", "Laws and arguments", "Mixed practice"]),
}


def run(code):
    try:
        return eval(code)
    except Exception as e:
        return f"{type(e).__name__}: {e} in {code}"


def verify(q, where_):
    """Every problem with one question, as a list of strings."""
    out = []
    text = json.dumps(q)
    if "\u2014" in text or "\u2013" in text:
        out.append("long dash")
    if q["type"] == "match":
        left, right = [p[0] for p in q["pairs"]], [p[1] for p in q["pairs"]]
        if len(set(left)) != 4 or len(set(right)) != 4:
            out.append("match sides are not distinct")
        for (_, r), c in zip(q["pairs"], q["check"] or []):
            got = run(c)
            want = parse(re.sub(r"^slope ", "", r))
            if not (got is True or same(want, got)):
                out.append(f"pair {r!r}: worked out {got}")
        return [f"{where_}: {m}" for m in out]
    if q["type"] == "mathChoice" and len({q["a"], *q["wrong"]}) != 4:
        out.append("needs four different choices")
    if q["check"] is FACT:
        return [f"{where_}: {m}" for m in out]
    got = run(q["check"])
    strip = lambda s: re.sub(r"(?<=[\d)]) ?(%|cup|km|m|cm)$", "", s)
    ans = parse(strip(q["a"]))
    if isinstance(got, (bool, sp.logic.boolalg.BooleanAtom)):
        got = bool(got)
    if got is None:
        out.append("the check worked out nothing")
    elif got is True and not isinstance(ans, bool) and q["type"] == "mathChoice":
        pass  # the check proves the statement, wrong choices included
    else:
        if "," in q["a"] and isinstance(got, set):
            ans = {parse(p) for p in q["a"].split(",")}
        if isinstance(got, set) and len(got) == 1 and not isinstance(ans, set):
            got = next(iter(got))
        if not same(ans, got):
            out.append(f"answer {q['a']!r} but worked out {got}")
        for w in q.get("wrong", []):
            if same(parse(strip(w)), got):
                out.append(f"wrong choice {w!r} is also right")
    asked = set(re.findall(r"\d+(?:\.\d+)?", q["q"]))
    used = set(re.findall(r"\d+(?:\.\d+)?", q["check"]))
    if asked - used and got is not True:
        NOTES.append(f"{where_}: {q['q']!r} numbers {sorted(asked - used)} are not in the check")
    return [f"{where_}: {m}" for m in out]


NOTES = []


def exercise(q, eid, slot):
    if q["type"] == "match":
        return {"type": "match", "question": "Tap the matching pairs", "answer": "matched", "pairs": q["pairs"], "explain": q["why"], "id": eid}
    ex = {"type": q["type"], "question": q["q"], "answer": q["a"]}
    if q["type"] == "mathChoice":
        wrong = list(q["wrong"])
        random.Random(eid).shuffle(wrong)
        ex["choices"] = wrong[:slot] + [q["a"]] + wrong[slot:]
    return {**ex, "explain": q["why"], "id": eid}


def build(cid, spec):
    path = ROOT / "content" / "courses" / f"{cid}.json"
    pack = json.loads(path.read_text())
    problems, slots = [], itertools.count()
    deal = random.Random(cid)
    order = []

    def lesson(qs, prefix, offset=0):
        out = []
        for i, q in enumerate(qs, offset):
            eid = f"{prefix}_{i}"
            problems.extend(verify(q, eid))
            slot = 0
            if q["type"] == "mathChoice":  # deal answer slots in shuffled rounds of four
                if not next(slots) % 4:
                    order[:] = deal.sample(range(4), 4)
                slot = order.pop()
            out.append(exercise(q, eid, slot))
        return out

    first = pack["units"][0]
    first["title"], names = TITLES[cid]
    for l, name in zip(first["lessons"], names):
        l["title"] = name
    last = first["lessons"][-1]["exercises"]
    last[1:] = lesson(spec["first"], cid, 15)
    units = [first]
    for ui, (title, tip, lessons) in enumerate(spec["units"], 2):
        assert len(lessons) == 2 and all(len(qs) == 5 for _, qs in lessons), f"{cid} u{ui}"
        units.append({"id": f"u{ui}", "title": title, "tip": tip, "lessons": [
            {"id": f"u{ui}l{li}", "title": name, "exercises": lesson(qs, f"{cid}_u{ui}_l{li}")}
            for li, (name, qs) in enumerate(lessons, 1)]})
    pack.update(level=spec["level"], version=2, units=units)
    return path, pack, problems


def main():
    check_only, bad, total, facts = "--check" in sys.argv, [], 0, []
    catalog_path = ROOT / "content" / "catalog.json"
    catalog = json.loads(catalog_path.read_text())
    for cid, spec in COURSES.items():
        path, pack, problems = build(cid, spec)
        bad += problems
        asked = spec["first"] + [q for _, _, ls in spec["units"] for _, qs in ls for q in qs]
        total += len(asked)
        facts += [(cid, q.get("q") or q["pairs"], q.get("a"), q.get("wrong")) for q in asked if q["check"] is FACT]
        next(s for s in catalog["categories"]["math"]["subjects"] if s["id"] == cid)["level"] = spec["level"]
        if check_only:
            if json.loads(path.read_text()) != pack:
                bad.append(f"{cid}: content/courses/{cid}.json does not match this script")
        elif not problems:
            path.write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n")
    if "--facts" in sys.argv:
        for f in facts:
            print(*f, sep=" | ")
    if "--notes" in sys.argv:
        print(*NOTES, sep="\n")
    if bad:
        print(*bad, sep="\n")
        sys.exit(1)
    if not check_only:
        catalog_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")
    print(f"PASS: {total} questions, {total - len(facts)} worked out by code, {len(facts)} definitions")


if __name__ == "__main__":
    main()

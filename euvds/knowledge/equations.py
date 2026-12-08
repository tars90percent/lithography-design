"""Safe evaluation of the formulas in equations.yaml.

An expression is a plain arithmetic string over the variables declared by its entry.  For
example the Rayleigh criterion is stored as "k1 * lambda / NA" with the variables k1, lambda
and NA.  Only numbers, the declared names, + - * / ** and a short list of mathematical
functions are evaluated; nothing else is accepted.
"""
import ast
import math
import re

FUNCTIONS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
             "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
             "exp": math.exp, "log": math.log, "log10": math.log10, "abs": abs,
             "radians": math.radians, "degrees": math.degrees}
CONSTANTS = {"pi": math.pi, "e": math.e}
_NODES = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Constant,
          ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Load)
# lambda is the usual symbol for a wavelength and a Python keyword: it is renamed before parsing
_KEYWORD = re.compile(r"\blambda\b")
NAN = float("nan")


def _source(expr):
    return _KEYWORD.sub("lam_", expr)


def parse(expr):
    """The parsed expression; raises ValueError when it uses anything that is not allowed."""
    try:
        tree = ast.parse(_source(expr), mode="eval")
    except SyntaxError as exc:
        raise ValueError("not an arithmetic expression: %s" % exc.msg)
    for node in ast.walk(tree):
        if not isinstance(node, _NODES):
            raise ValueError("not allowed in an expression: %s" % type(node).__name__)
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS or node.keywords:
                raise ValueError("only the built-in functions %s may be called" % ", ".join(sorted(FUNCTIONS)))
    return tree


def names(expr):
    """The variable names an expression reads (constants and function names excluded)."""
    tree = parse(expr)
    return {("lambda" if n.id == "lam_" else n.id) for n in ast.walk(tree) if isinstance(n, ast.Name)
            and n.id not in FUNCTIONS and n.id not in CONSTANTS}


def check(expr, declared):
    """Problems with an expression against the declared variable names (empty list: fine)."""
    try:
        used = names(expr)
    except ValueError as exc:
        return [str(exc)]
    out = ["variable %s is used but not declared" % n for n in sorted(used - set(declared))]
    out += ["variable %s is declared but not used" % n for n in sorted(set(declared) - used)]
    return out


def check_subset(expr, declared):
    """Problems with an expression that may use only some of the declared names (empty list: fine)."""
    try:
        used = names(expr)
    except ValueError as exc:
        return [str(exc)]
    return ["variable %s is used but not declared" % n for n in sorted(used - set(declared))]


def evaluate(expr, env):
    """The value of an expression for the values in env (a dict name -> number)."""
    tree = parse(expr)
    missing = names(expr) - set(env)
    if missing:
        raise ValueError("no value for %s" % ", ".join(sorted(missing)))
    scope = dict(FUNCTIONS)
    scope.update(CONSTANTS)
    scope.update({"lam_" if k == "lambda" else k: v for k, v in env.items()})
    return float(eval(compile(tree, "<equation>", "eval"), {"__builtins__": {}}, scope))


def check_domain(domain):
    """Problems with a declared domain (empty list: fine).  A domain is None, "positive",
    "negative" or a list of two numbers [lo, hi]."""
    if domain is None or domain in ("positive", "negative"):
        return []
    if isinstance(domain, (list, tuple)) and len(domain) == 2 and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in domain) \
            and domain[0] < domain[1]:
        return []
    return ["domain %r is not None, 'positive', 'negative' or [lo, hi] with lo < hi" % (domain,)]


def domain_text(domain):
    """The domain as it is stated to a solver."""
    if domain is None:
        return ""
    if domain == "positive":
        return "the solution must be positive"
    if domain == "negative":
        return "the solution must be negative"
    return "the solution must lie between %s and %s" % (domain[0], domain[1])


def _scale(env, value):
    """A magnitude that a residual of the expression can be compared with."""
    mags = [abs(float(v)) for v in env.values() if isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(v)]
    mags.append(abs(float(value)))
    return max(mags + [1e-300])


def _grid(guess, scale, domain):
    """Candidate values of the unknown inside the domain: powers of two around the guess and a
    log grid, plus the ends of an interval domain."""
    pts = set()
    if math.isfinite(guess) and guess != 0.0:
        for k in range(-50, 51):
            x = guess * (2.0 ** k)
            if math.isfinite(x):
                pts.add(x)
    for j in range(-40, 41):
        x = scale * (10.0 ** (j / 8.0))
        if math.isfinite(x):
            pts.add(x)
            pts.add(-x)
    pts.add(0.0)
    if isinstance(domain, (list, tuple)):
        lo, hi = float(domain[0]), float(domain[1])
        pts.add(lo)
        pts.add(hi)
        n = 400
        for i in range(1, n):
            pts.add(lo + (hi - lo) * i / n)
    out = sorted(x for x in pts if _in_domain(x, domain))
    return out


def _in_domain(x, domain):
    if domain is None:
        return True
    if domain == "positive":
        return x > 0.0
    if domain == "negative":
        return x < 0.0
    return float(domain[0]) <= x <= float(domain[1])


def solve_for(expr, env, target, value, guess, tol=1e-9, steps=400, domain=None):
    """Values of the variable named target that make the expression equal value.

    The other variables are taken from env.  The search scans a wide grid (inside the domain,
    when one is given) for sign changes of (expression - value), refines every bracket by
    bisection and keeps the roots that reproduce the wanted value.  The result is a sorted list
    of roots; it is empty when no root is found and holds more than one entry when the equation
    is ambiguous for these inputs.  Callers that need a single answer should treat anything but
    a one-element list as "no task".

    A relation between two sides is stored as their difference, so the wanted value is 0.  A
    root is then accepted when the difference is a small fraction (tol x 1e-3) of the magnitude
    of the inputs, which is what rounding of the root itself leaves behind.
    """
    if target in env:
        raise ValueError("the target variable %s must not be in env" % target)
    base = {k: v for k, v in env.items() if k != target}
    scale = _scale(base, value)

    def f(x):
        e = dict(base)
        e[target] = x
        try:
            v = evaluate(expr, e)
        except (ValueError, ArithmeticError, OverflowError, TypeError):
            return NAN
        return v if math.isfinite(v) else NAN

    def residual(x):
        v = f(x)
        return NAN if v != v else v - value

    def add(x):
        if all(abs(x - r) > 1e-9 * max(1e-300, abs(x), abs(r)) for r in roots):
            roots.append(x)

    xs = _grid(float(guess), scale, domain)
    gs = [residual(x) for x in xs]
    roots = []
    for i in range(len(xs) - 1):
        ga, gb = gs[i], gs[i + 1]
        if ga != ga or gb != gb:
            continue
        if ga == 0.0:
            add(xs[i])
            continue
        if ga * gb > 0.0:
            continue
        lo, hi, glo = xs[i], xs[i + 1], ga
        ok = True
        for _ in range(steps):
            mid = 0.5 * (lo + hi)
            if mid == lo or mid == hi:
                break
            gm = residual(mid)
            if gm != gm:
                ok = False
                break
            if gm == 0.0:
                lo = hi = mid
                break
            if glo * gm <= 0.0:
                hi = mid
            else:
                lo, glo = mid, gm
        if not ok:
            continue
        x = 0.5 * (lo + hi)
        fx = f(x)
        if fx != fx:
            continue
        if abs(fx - value) > tol * max(abs(value), abs(fx), scale * (1e-3 if value == 0 else 1e-12), 1e-300):
            continue
        add(x)
    if not roots:
        for x, g in zip(xs, gs):
            if g == 0.0:
                add(x)
    return sorted(roots)


def solve_unique(expr, env, target, value, guess, tol=1e-9, domain=None):
    """The single value of target in the domain that makes the expression equal value, or None.

    None means either that no value reproduces the wanted result or that more than one does,
    so that a task built on it would not have one well-defined answer.
    """
    roots = solve_for(expr, env, target, value, guess, tol=tol, domain=domain)
    return roots[0] if len(roots) == 1 else None

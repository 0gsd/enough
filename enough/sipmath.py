"""SIPmath 3.x libraries and trials, in the standard library alone.

Reads and writes libraries in the SIPmath(TM) 3.x Standard format of ProbabilityManagement.org. Not certified by
anyone. Our own code, written from the published formulas: the HDR generator (Hubbard 2019, `HDR_2_0`), the metalog
(Keelin 2016, the standard's `Metalog_1_0`), the Gaussian copula, and the JSON library. It writes the 3.0 shape
(`libraryType: "SIPmath_3_0"`, `objectType: "sipModel"`) and reads 3.0 and 3.1 libraries that use only what is read
here; everything else is refused by name in a sentence a person can act on (`Refused`).

This file imports nothing outside the standard library and nothing else from enough: it is carried unmodified into
Comprise. Nothing read from a library is ever evaluated as code.

Public: `hdr`, `basis`, `quantile`, `density`, `feasible`, `fit_three`, `fit_data`, `write_library`, `with_arrays`,
`read_library`, `generate`, `calibrated`, `summary`, `fixed`, `fixed_figure`, `same_library`, `same_figures`,
`Library`, `Refused`.

    python -m enough.sipmath check             reproduce the published figures
    python -m enough.sipmath trials FILE [N]   print the first N trials of each SIP in a library (default 3)

Limits: the generator's draws have 32-bit resolution, so nothing rarer than about one in ten billion shows in a tail;
it is a device for repeatable trials, not a strong generator.
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from statistics import NormalDist

_N = NormalDist()
TRIALS = 1000
MAX_TERMS = 16
_K3 = 1.66711  # the three-term feasibility limit on |a3| / a2 (Keelin 2016)
READ_TYPES = ('SIPmath_3_0', 'SIPmath_3_1')


class Refused(ValueError):
    """Something this module will not do, said in a plain sentence a person can act on."""


# ---------------------------------------------------------------------------------------------------- the generator

def hdr(counter: int, entity: int = 0, var_id: int = 0, seed3: int = 0, seed4: int = 0) -> float:
    """HDR_2_0: one uniform draw in (0, 1) for trial `counter` (from 1). Integer arithmetic until the last line.

    `var_id` and `entity` take different primes; swapping them gives other numbers. Entity 0 is free for anyone."""
    x1 = (counter * 2499997 + var_id * 1800451 + entity * 2000371 + seed3 * 1796777 + seed4 * 2299603) % 7450589
    x2 = (counter * 2246527 + var_id * 2399993 + entity * 2100869 + seed3 * 1918303 + seed4 * 1624729) % 7450987
    t1 = ((999999999999989 % (x1 * 4658 + 7450581)) * 383) % 99991
    t2 = ((999999999999989 % (x2 * 7580 + 7560584)) * 17669) % 7440893
    return ((((t1 * 7440893 + t2) * 1343) % 4294967296) + 0.5) / 4294967296


# ---------------------------------------------------------------------------------------------------- the metalog

def basis(j: int, y: float) -> float:
    """The j-th basis function (j from 1) of the 2016 metalog at probability y, 0 < y < 1."""
    if j == 1:
        return 1.0
    L = math.log(y / (1.0 - y))
    d = y - 0.5
    if j == 2:
        return L
    if j == 3:
        return d * L
    if j == 4:
        return d
    if j % 2:
        return d ** ((j - 1) // 2)
    return d ** (j // 2 - 1) * L


def _dbasis(j: int, y: float) -> float:
    """The derivative of `basis(j, y)` with respect to y."""
    if j == 1:
        return 0.0
    L = math.log(y / (1.0 - y))
    dl = 1.0 / (y * (1.0 - y))
    d = y - 0.5
    if j == 2:
        return dl
    if j == 3:
        return L + d * dl
    if j == 4:
        return 1.0
    if j % 2:
        k = (j - 1) // 2
        return k * d ** (k - 1)
    k = j // 2 - 1
    return k * d ** (k - 1) * L + d ** k * dl


def _m(y: float, a: list[float]) -> float:
    return sum(c * basis(j, y) for j, c in enumerate(a, 1))


def _dm(y: float, a: list[float]) -> float:
    return sum(c * _dbasis(j, y) for j, c in enumerate(a, 1))


def quantile(y: float, a: list[float], lower: float | None = None, upper: float | None = None) -> float:
    """The metalog's value at probability y (0 < y < 1), in the form its bounds pick:
    none M; lower only bl + e^M; upper only bu - e^-M; both (bl + bu e^M) / (1 + e^M)."""
    m = _m(y, a)
    if lower is None and upper is None:
        return m
    if upper is None:
        return lower + math.exp(m)
    if lower is None:
        return upper - math.exp(-m)
    if m > 700:
        return upper
    e = math.exp(m)
    return (lower + upper * e) / (1.0 + e)


def density(y: float, a: list[float], lower: float | None = None, upper: float | None = None) -> float:
    """The probability density at the value `quantile(y, ...)`: 1 / (dQ/dy)."""
    m, dm = _m(y, a), _dm(y, a)
    if lower is None and upper is None:
        slope = dm
    elif upper is None:
        slope = dm * math.exp(m)
    elif lower is None:
        slope = dm * math.exp(-m)
    else:
        e = math.exp(-abs(m))
        slope = dm * (upper - lower) * e / (1.0 + e) ** 2
    return 1.0 / slope if slope > 0 else math.inf


_GRID = sorted({10.0 ** -k for k in range(3, 13)} | {1 - 10.0 ** -k for k in range(3, 13)}
               | {i / 1000 for i in range(1, 1000)})


def feasible(a: list[float]) -> bool:
    """True when the quantile function rises everywhere, so the coefficients make a distribution.

    Two terms: a2 > 0. Three terms: a2 > 0 and |a3| / a2 < 1.66711 (closed form, Keelin 2016). Four terms or more:
    the derivative dM/dy is computed exactly and checked to be positive at 1,019 points: every thousandth of the
    range and ten points in each tail down to 1e-12 from the edge. That is a check on a fine grid, not a proof; a
    dip narrower than the grid could pass. The bounds do not change the answer (each form rises with M)."""
    k = len(a)
    if k < 2 or k > MAX_TERMS or not all(math.isfinite(c) for c in a):
        return False
    if k <= 3:
        return a[1] > 0 and (k == 2 or abs(a[2]) / a[1] < _K3)
    return all(_dm(y, a) > 0 for y in _GRID)


def _z(x: float, lower: float | None, upper: float | None) -> float:
    if lower is None and upper is None:
        return x
    if upper is None:
        return math.log(x - lower)
    if lower is None:
        return -math.log(upper - x)
    return math.log((x - lower) / (upper - x))


def _check_bounds(lower: float | None, upper: float | None) -> None:
    if lower is not None and upper is not None and not lower < upper:
        raise Refused(f'The floor {lower} must be below the ceiling {upper}.')


def fit_three(low: float, mid: float, high: float, p: float = 0.1,
              lower: float | None = None, upper: float | None = None) -> list[float]:
    """Three coefficients from a low, a middle and a high figure given at chances p, 0.5 and 1 - p (10/50/90 by
    default), with an optional floor (`lower`) and ceiling (`upper`). Closed form; refuses what cannot be fitted."""
    if not 0 < p < 0.5:
        raise Refused(f'The low figure\'s chance must be between 0 and 50%; it is {p}.')
    _check_bounds(lower, upper)
    if not low < mid < high:
        raise Refused(f'The three figures must rise from low to middle to high: {low}, {mid}, {high}.')
    if lower is not None and not lower < low:
        raise Refused(f'The low figure {low} must be above the floor {lower}.')
    if upper is not None and not high < upper:
        raise Refused(f'The high figure {high} must be below the ceiling {upper}.')
    qa, qm, qb = (_z(q, lower, upper) for q in (low, mid, high))
    w = math.log((1 - p) / p)
    r = (qm - qa) / (qb - qa)
    k = 0.5 * (1 - _K3 * (0.5 - p))
    if not k < r < 1 - k:
        side = 'low' if r < 0.5 else 'high'
        bound = 'floor' if side == 'low' else 'ceiling'
        raise Refused(
            f'The middle figure sits too close to the {side} one for this range: it must lie between {k:.0%} and '
            f'{1 - k:.0%} of the way from low to high, and it is at {r:.0%}. Give a {bound}, or move a figure.')
    return [qm, (qb - qa) / (2 * w), (1 - 2 * r) * (qb - qa) / ((1 - 2 * p) * w)]


def _lstsq(rows: list[list[float]], z: list[float]) -> list[float]:
    """Least squares by modified Gram-Schmidt (better conditioned than the normal equations at many terms)."""
    n, k = len(rows), len(rows[0])
    q = [[rows[i][j] for i in range(n)] for j in range(k)]  # columns
    r = [[0.0] * k for _ in range(k)]
    for j in range(k):
        for i in range(j):
            r[i][j] = sum(q[i][t] * q[j][t] for t in range(n))
            q[j] = [q[j][t] - r[i][j] * q[i][t] for t in range(n)]
        norm = math.sqrt(sum(v * v for v in q[j]))
        if norm < 1e-12 * max(1.0, math.sqrt(sum(rows[t][j] ** 2 for t in range(n)))):
            raise Refused('The figures do not determine a fit with this many terms (too few distinct points).')
        r[j][j] = norm
        q[j] = [v / norm for v in q[j]]
    qz = [sum(q[j][t] * z[t] for t in range(n)) for j in range(k)]
    out = [0.0] * k
    for j in range(k - 1, -1, -1):
        out[j] = (qz[j] - sum(r[j][t] * out[t] for t in range(j + 1, k))) / r[j][j]
    return out


def fit_data(xs: list[float], terms: int = 5, lower: float | None = None,
             upper: float | None = None) -> list[float]:
    """Coefficients by least squares on the quantile function from observations, at chances (i + 0.5) / n.

    Starts at `terms` (2 to 16, no more than the number of observations) and drops one term at a time until the fit
    is feasible; refuses when even two terms are not. Three to five terms suit judgement, eight to twelve data."""
    if not 2 <= terms <= MAX_TERMS:
        raise Refused(f'A fit takes between two and sixteen terms; {terms} were asked for.')
    _check_bounds(lower, upper)
    xs = sorted(float(x) for x in xs)
    n = len(xs)
    if n < 3:
        raise Refused('At least three observations are needed for a fit.')
    if lower is not None and xs[0] <= lower:
        raise Refused(f'An observation, {xs[0]}, is at or below the floor {lower}.')
    if upper is not None and xs[-1] >= upper:
        raise Refused(f'An observation, {xs[-1]}, is at or above the ceiling {upper}.')
    ys = [(i + 0.5) / n for i in range(n)]
    zs = [_z(x, lower, upper) for x in xs]
    for k in range(min(terms, n), 1, -1):
        try:
            a = _lstsq([[basis(j, y) for j in range(1, k + 1)] for y in ys], zs)
        except Refused:
            continue
        if feasible(a):
            return a
    raise Refused('No fit that rises everywhere was found for these observations; give more of them, or a bound.')


# ---------------------------------------------------------------------------------------------------- dependence

def cholesky(m: list[list[float]]) -> list[list[float]]:
    """The lower Cholesky factor of a correlation matrix; refuses one that is not positive definite."""
    n = len(m)
    low = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = m[i][j] - sum(low[i][k] * low[j][k] for k in range(j))
            if i == j:
                if s <= 0:
                    raise Refused('These links cannot all hold at once; weaken one of them.')
                low[i][j] = math.sqrt(s)
            else:
                low[i][j] = s / low[j][j]
    return low


def couple(us: list[float], low: list[list[float]]) -> list[float]:
    """The independent uniforms of one trial to dependent uniforms, through a Gaussian copula."""
    zs = [_N.inv_cdf(u) for u in us]
    return [_N.cdf(sum(low[i][k] * zs[k] for k in range(i + 1))) for i in range(len(zs))]


# ---------------------------------------------------------------------------------------------------- reading

_REFUSED = {
    'Metalog_2_0': 'uses the second metalog (Metalog_2_0), which no official text defines yet; it is not read '
                   'until one does. Ask for the library in Metalog_1_0',
    'GeneralizedMetalog': 'uses the generalized metalog, which its own standard marks as not tested; it is not read',
    'Lookup_Table': 'uses a lookup table (Lookup_Table), whose rule between its points the standard does not give '
                    'us; it is not read. Ask for the library with a metalog or stored trials instead',
    'DIST': 'uses a DIST string from the 1.x standard, which is not read; ask for a 3.x library',
}


def _refuse_function(what: str, name: str, fn: object) -> Refused:
    if isinstance(fn, str) and fn in _REFUSED:
        return Refused(f'The {what} {name!r} {_REFUSED[fn]}.')
    return Refused(f'The {what} {name!r} uses the function {fn!r}, which is not read here; '
                   f'only HDR_2_0, Index, GaussianCopula, Metalog_1_0 and SIP_Array are.')


def _number(v: object, what: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise Refused(f'{what} must be a number; the library gives {v!r}.')
    return float(v)


def _seed(r: dict, key: str) -> int:
    v = r.get('arguments', {}).get(key, 0)
    if isinstance(v, dict):
        raise Refused(f'The seed {key} of the generator {r.get("name")!r} is left for the reader to supply '
                      f'({v.get("name", "a parameter")!r}); write a number there and read it again.')
    f = _number(v, f'The seed {key} of the generator {r.get("name")!r}')
    if f != int(f) or f < 0:
        raise Refused(f'The seed {key} of the generator {r.get("name")!r} must be a whole number of 0 or more.')
    return int(f)


def _matrix(lib: dict, name: str, order: list[str]) -> list[list[float]]:
    """The full correlation matrix named `name`, in the order of the copula's rng list (by position)."""
    for g in lib.get('globalVariables', []) or []:
        if g.get('name') == name:
            val = g.get('value') or {}
            cols, rows = val.get('columns', []), val.get('rows', [])
            if len(cols) != len(order) or len(rows) != len(order):
                raise Refused(f'The matrix {name!r} has {len(cols)} columns for {len(order)} generators.')
            n = len(order)
            full = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
            for cell in val.get('matrix', []):
                if cell.get('row') not in rows or cell.get('col') not in cols:
                    raise Refused(f'The matrix {name!r} has a cell for {cell.get("row")!r} and '
                                  f'{cell.get("col")!r}, which it does not name.')
                i, j = rows.index(cell['row']), cols.index(cell['col'])
                v = _number(cell.get('value'), f'A cell of the matrix {name!r}')
                if (i == j and v != 1.0) or abs(v) > 1:
                    raise Refused(f'The matrix {name!r} has {v} where a link must lie between -1 and 1 '
                                  f'(and 1 on its diagonal).')
                full[i][j] = full[j][i] = v
            return full
    raise Refused(f'The library names a matrix, {name!r}, that it does not hold.')


def _round(x: float, how: object, name: str) -> float:
    """`rounding` to whole numbers, as library 8's calibration trials behave: `up` is away from zero, `down` toward
    zero (like a spreadsheet's ROUNDUP and ROUNDDOWN). `nearest` sends exact halves away from zero (a spreadsheet's
    ROUND); the standard does not say, and no published trial lands on a half."""
    if how is None:
        return x
    if how == 'up':
        return math.copysign(math.ceil(abs(x)), x)
    if how == 'down':
        return math.copysign(math.floor(abs(x)), x)
    if how == 'nearest':
        return math.copysign(math.floor(abs(x) + 0.5), x)
    raise Refused(f'The SIP {name!r} asks for rounding {how!r}; only nearest, up and down are read.')


def _plan(lib: dict) -> tuple[dict, list, list]:
    """Check a library and return its generators, copulas and SIPs in a form `generate` can run; refuse the rest."""
    if not isinstance(lib, dict):
        raise Refused('A library is a JSON object; this is not one.')
    lt = lib.get('libraryType')
    if lt is not None and lt not in READ_TYPES:
        raise Refused(f'This library is of type {lt!r}; only SIPmath 3.0 and 3.1 libraries are read.')
    if lib.get('objectType', 'sipModel') != 'sipModel':
        raise Refused(f'This file holds a {lib.get("objectType")!r}, not a library of SIPs (sipModel).')
    u01 = lib.get('U01') or {}
    rngs: dict[str, tuple | None] = {}
    for r in u01.get('rng', []) or []:
        nm, fn = r.get('name'), r.get('function')
        if fn == 'Index':
            rngs[nm] = None
            continue
        if fn != 'HDR_2_0':
            raise _refuse_function('generator', nm, fn)
        if r.get('arguments', {}).get('counter', 'PM_Index') != 'PM_Index':
            raise Refused(f'The generator {nm!r} counts by {r["arguments"]["counter"]!r}; only PM_Index is read.')
        rngs[nm] = (_seed(r, 'entity'), _seed(r, 'varId'), _seed(r, 'seed3'), _seed(r, 'seed4'))
    copulas = []
    for c in u01.get('copula', []) or []:
        nm, fn = c.get('name'), c.get('function')
        if fn != 'GaussianCopula':
            raise _refuse_function('copula', nm, fn)
        args = c.get('arguments') or {}
        names, layers = args.get('rng') or [], c.get('copulaLayer') or []
        if len(names) != len(layers):
            raise Refused(f'The copula {nm!r} has {len(names)} generators and {len(layers)} layers.')
        for g in names:
            if rngs.get(g, None) is None:
                raise Refused(f'The copula {nm!r} draws on {g!r}, which is not an HDR_2_0 generator here.')
        cm = args.get('correlationMatrix') or {}
        if cm.get('type') != 'globalVariables':
            raise Refused(f'The copula {nm!r} gives its matrix as {cm.get("type")!r}; only globalVariables is read.')
        low = cholesky(_matrix(lib, cm.get('value'), names))
        copulas.append((nm, [rngs[g] for g in names], layers, low))
    layer_names = {(c[0], layer) for c in copulas for layer in c[2]}
    sips = []
    seen = set()
    for s in lib.get('sips', []) or []:
        nm, fn = s.get('name'), s.get('function')
        if not isinstance(nm, str) or not nm or nm in seen:
            raise Refused(f'Every SIP needs a name of its own; {nm!r} is missing or used twice.')
        seen.add(nm)
        ref, args = s.get('ref') or {}, s.get('arguments') or {}
        src = ref.get('source')
        if src == 'rng':
            if ref.get('name') not in rngs:
                raise Refused(f'The SIP {nm!r} draws on a generator, {ref.get("name")!r}, the library lacks.')
            source = ('rng', rngs[ref['name']])
        elif src == 'copula':
            key = (ref.get('name'), ref.get('copulaLayer'))
            if key not in layer_names:
                raise Refused(f'The SIP {nm!r} draws on a copula layer, {key[1]!r}, the library lacks.')
            source = ('copula', key)
        else:
            raise Refused(f'The SIP {nm!r} takes its draws from {src!r}; only a generator or a copula in the '
                          f'library is read (nothing is fetched from a link).')
        _round(0.0, s.get('rounding'), nm)
        if fn == 'Metalog_1_0':
            if source[0] == 'rng' and source[1] is None:
                raise Refused(f'The SIP {nm!r} is a metalog driven by an Index; it needs an HDR_2_0 generator.')
            a = [_number(x, f'A coefficient of {nm!r}') for x in args.get('aCoefficients') or []]
            if not 1 <= len(a) <= MAX_TERMS:
                raise Refused(f'The SIP {nm!r} has {len(a)} coefficients; a metalog has one to sixteen.')
            lo = None if args.get('lowerBound') is None else _number(args['lowerBound'], f'The floor of {nm!r}')
            hi = None if args.get('upperBound') is None else _number(args['upperBound'], f'The ceiling of {nm!r}')
            _check_bounds(lo, hi)
            sips.append((nm, 'metalog', source, (a, lo, hi), s.get('rounding')))
        elif fn == 'SIP_Array':
            if source != ('rng', None):
                raise Refused(f'The SIP {nm!r} stores its trials; it must be read through an Index generator.')
            if args.get('type', 'array') != 'array' or not isinstance(args.get('value'), list):
                raise Refused(f'The SIP {nm!r} must hold its trials in the library as a list; links are not read.')
            vals = [_number(x, f'A stored trial of {nm!r}') for x in args['value']]
            sips.append((nm, 'array', source, vals, s.get('rounding')))
        else:
            raise _refuse_function('SIP', nm, fn)
    return rngs, copulas, sips


def _as_dict(lib: object) -> dict:
    return lib.data if isinstance(lib, Library) else lib  # type: ignore[return-value]


def generate(lib: dict | Library, trials: int = TRIALS, start: int = 1) -> dict[str, list[float]]:
    """Trials `start` .. `start + trials - 1` of every SIP in a library, by name.

    Trial n of every SIP comes from the same n, so the results are coherent: anything computed trial by trial from
    them is itself a SIP, and runs made apart can be added later."""
    if trials < 1 or start < 1:
        raise Refused('Trials are counted from 1, and at least one is needed.')
    _, copulas, sips = _plan(_as_dict(lib))
    ns = range(start, start + trials)
    coupled: dict[tuple, list[float]] = {}
    for nm, seeds, layers, low in copulas:
        cols: list[list[float]] = [[] for _ in layers]
        for n in ns:
            for col, u in zip(cols, couple([hdr(n, *sd) for sd in seeds], low)):
                col.append(u)
        for layer, col in zip(layers, cols):
            coupled[(nm, layer)] = col
    out: dict[str, list[float]] = {}
    for nm, kind, (src, key), spec, rounding in sips:
        if kind == 'array':
            if start + trials - 1 > len(spec):
                raise Refused(f'The SIP {nm!r} stores {len(spec)} trials; {start + trials - 1} were asked for.')
            vals = spec[start - 1:start - 1 + trials]
        else:
            us = coupled[key] if src == 'copula' else [hdr(n, *key) for n in ns]
            a, lo, hi = spec
            vals = [quantile(u, a, lo, hi) for u in us]
        out[nm] = [_round(v, rounding, nm) for v in vals]
    return out


def calibrated(lib: dict | Library, tolerance: float = 1e-9) -> list[str]:
    """Recompute each SIP's published calibration trials (metadata Trial1, Trial2, Trial3); return a sentence for
    each that differs by more than `tolerance`, relative to the figure (absolute below 1). Empty means all agree."""
    data = _as_dict(lib)
    values = generate(data, 3)
    wrong = []
    for s in data.get('sips', []) or []:
        for n in (1, 2, 3):
            said = (s.get('metadata') or {}).get(f'Trial{n}')
            if isinstance(said, bool) or not isinstance(said, (int, float)):
                continue
            got = values[s['name']][n - 1]
            if abs(got - said) > tolerance * max(1.0, abs(said)):
                wrong.append(f'{s["name"]} trial {n}: the library says {said!r}, recomputed {got!r}.')
    return wrong


@dataclass
class Library:
    """A library that has been read and checked: its JSON as `data`, its SIPs' names in order, and any calibration
    trial that did not recompute (`mismatches`, sentences; empty when all agree or none are given)."""
    name: str
    sips: list[str]
    data: dict
    mismatches: list[str] = field(default_factory=list)


def _no_constant(word: str) -> float:
    raise Refused(f'The library holds {word}, which is not a number; it is not read.')


def read_library(source: str | bytes | dict) -> Library:
    """Read a library from its JSON text (str or bytes) or an already parsed object, check everything in it that
    trials depend on, recompute its calibration trials, and return a `Library`. Refuses, in a sentence, anything not
    read here. JSON only: nothing in the file is evaluated as code."""
    if isinstance(source, (bytes, bytearray)):
        try:
            source = bytes(source).decode('utf-8-sig')
        except UnicodeDecodeError:
            raise Refused('The library is not UTF-8 text.') from None
    if isinstance(source, str):
        try:
            data = json.loads(source, parse_constant=_no_constant)
        except json.JSONDecodeError as e:
            raise Refused(f'The library is not valid JSON (line {e.lineno}, column {e.colno}: {e.msg}).') from None
    else:
        data = source
    if not isinstance(data, dict) or not isinstance(data.get('name'), str):
        raise Refused('A library is a JSON object with a name; this one has none.')
    _, _, sips = _plan(data)
    return Library(data['name'], [s[0] for s in sips], data, calibrated(data))


# ---------------------------------------------------------------------------------------------------- writing

def summary(values: list[float]) -> dict[str, float]:
    """The 10th, 50th and 90th percentiles and the mean of a list of trials (percentiles interpolated between the
    sorted trials at positions q * (n - 1))."""
    if not values:
        raise Refused('There are no trials to summarize.')
    xs = sorted(values)

    def at(q: float) -> float:
        pos = q * (len(xs) - 1)
        i = int(pos)
        return xs[i] if i + 1 >= len(xs) else xs[i] + (xs[i + 1] - xs[i]) * (pos - i)
    return {'p10': at(0.1), 'p50': at(0.5), 'p90': at(0.9), 'mean': math.fsum(xs) / len(xs)}


def write_library(name: str, sips: list[dict], provenance: str, date: str, links: list[dict] | None = None,
                  trials: int = TRIALS) -> dict:
    """A library in the 3.0 shape, ready for `json.dumps`, written to a `.SIPmath` file by the caller.

    `sips`: {name, a, lower?, upper?, entity, var_id, seed3?, seed4?, unit?, rounding?}. One real-world uncertainty
    keeps one (entity, var_id) wherever it is used. `links`: {between: [two SIP names], rho} for pairs that move
    together (rho > 0) or apart (rho < 0); linked SIPs draw through one Gaussian copula. `date` comes from the
    caller's clock. Each SIP's metadata gets its unit, three calibration trials (Trial1..3), and the mean, p10, p50
    and p90 of `trials` trials. Refuses coefficients that do not rise everywhere and links that cannot all hold.

    Every computed figure is written to `FIGURES` significant digits (`fixed`, `fixed_figure`), so one problem makes
    the same bytes on every system: the coefficients first, and the trials are drawn from the coefficients as written,
    so the metadata recomputes from the file itself."""
    sips = [dict(s, a=fixed([float(c) for c in s['a']])) for s in sips]
    lib: dict = {'name': name, 'objectType': 'sipModel', 'libraryType': 'SIPmath_3_0', 'dateCreated': date,
                 'provenance': provenance, 'U01': {'rng': []}, 'sips': []}
    names = [s['name'] for s in sips]
    if len(set(names)) != len(names):
        raise Refused('Every SIP in a library needs a name of its own.')
    linked: list[str] = []
    for ln in links or []:
        pair = ln.get('between') or []
        if len(pair) != 2 or pair[0] == pair[1] or any(nm not in names for nm in pair):
            raise Refused(f'A link joins two different quantities of the library; {pair!r} does not.')
        if not -1 < ln.get('rho', 0) < 1:
            raise Refused(f'A link between {pair[0]} and {pair[1]} must lie between -1 and 1.')
        linked += [nm for nm in pair if nm not in linked]
    for s in sips:
        if not feasible(list(s['a'])):
            raise Refused(f'The figures for {s["name"]} do not make a range that rises everywhere; '
                          f'move a figure or give a bound.')
        lib['U01']['rng'].append({'name': 'hdr_' + s['name'], 'function': 'HDR_2_0', 'arguments': {
            'counter': 'PM_Index', 'entity': int(s['entity']), 'varId': int(s['var_id']),
            'seed3': int(s.get('seed3', 0)), 'seed4': int(s.get('seed4', 0))}})
    if linked:
        idx = {nm: i for i, nm in enumerate(linked)}
        cells = [{'row': nm, 'col': nm, 'value': 1.0} for nm in linked]
        full = [[1.0 if i == j else 0.0 for j in range(len(linked))] for i in range(len(linked))]
        for ln in links or []:
            a, b = ln['between']
            full[idx[a]][idx[b]] = full[idx[b]][idx[a]] = float(ln['rho'])
            lo, hi = sorted((a, b), key=lambda nm: idx[nm])
            cells.append({'row': lo, 'col': hi, 'value': float(ln['rho'])})
        cholesky(full)
        lib['globalVariables'] = [{'name': 'links', 'value': {'columns': linked, 'rows': linked, 'matrix': cells}}]
        lib['U01']['copula'] = [{'name': 'together', 'function': 'GaussianCopula', 'arguments': {
            'correlationMatrix': {'type': 'globalVariables', 'value': 'links'},
            'rng': ['hdr_' + nm for nm in linked]}, 'copulaLayer': ['layer_' + nm for nm in linked]}]
    for s in sips:
        args: dict = {'aCoefficients': [float(c) for c in s['a']]}
        if s.get('lower') is not None:
            args['lowerBound'] = s['lower']
        if s.get('upper') is not None:
            args['upperBound'] = s['upper']
        ref = ({'source': 'copula', 'name': 'together', 'copulaLayer': 'layer_' + s['name']} if s['name'] in linked
               else {'source': 'rng', 'name': 'hdr_' + s['name']})
        sip = {'name': s['name'], 'ref': ref, 'function': 'Metalog_1_0', 'arguments': args,
               'metadata': {'unit': s['unit']} if s.get('unit') else {}}
        if s.get('rounding'):
            sip['rounding'] = s['rounding']
        lib['sips'].append(sip)
    values = generate(lib, trials)
    for sip in lib['sips']:
        vals = values[sip['name']]
        sip['metadata'].update({f'Trial{n}': fixed_figure(vals[n - 1]) for n in (1, 2, 3)})
        sip['metadata'].update({k: fixed_figure(v) for k, v in summary(vals).items()})
    return lib


# ---------------------------------------------------------------------------------------------------- precision

#: The significant digits every computed figure is written with. `math.exp` and `math.log` differ in the last bit
#: between systems (macOS, glibc, Windows: about 1e-15 relative), so a figure written whole would differ from system
#: to system; twelve digits hide that while staying well inside what a calibration check asks (1e-9; the canonical
#: libraries print fifteen). The person's own figures (bounds, links' figures, seeds) are written as given.
FIGURES = 12
#: Two figures this close (relative to the larger, or to the largest of the list they sit in) are the same figure:
#: one unit in the twelfth digit is between 1e-12 and 1e-11 of the figure, so two systems rounding a figure that sits
#: on a rounding edge can write figures one unit apart; anything closer than this is that, or a last bit.
SAME = 2e-11
#: How many places finer than the largest coefficient's twelfth digit a small coefficient may be written (`fixed`):
#: the fits differ between systems by about 1e-15 of the largest coefficient, so a place at 1e-13 of it is a rounding
#: edge two systems rarely straddle (measured: 9 of 2,408 libraries differ, against 8 when every coefficient is
#: rounded to the largest's twelfth digit), and the trials keep about 1e-9 of their spread or better.
FINER = 2


def _at(x: float, scale: float) -> float:
    if not math.isfinite(x) or not math.isfinite(scale) or scale == 0:
        return x
    exp = int(f'{abs(scale):.{FIGURES - 1}e}'.split('e')[1])    # the decimal exponent, as text: the same everywhere
    return round(x, FIGURES - 1 - exp) + 0.0                    # + 0.0: never write -0.0


def fixed_figure(x: float) -> float:
    """`x` to `FIGURES` significant digits (Python's `round`, correctly rounded on every system)."""
    return _at(float(x), float(x))


def _exponent(x: float) -> int:
    """`x`'s decimal exponent once written to `FIGURES` digits, read from the text: the same everywhere."""
    return int(f'{abs(x):.{FIGURES - 1}e}'.split('e')[1])


def fixed(values: list[float]) -> list[float]:
    """A SIP's coefficients (or a stored array's trials): each to `FIGURES` significant digits of itself, but never to a
    finer place than `FIGURES + FINER` digits of the largest. A small coefficient keeps its own twelve digits (a
    range of 130,000 to 144,000 on a floor of 0 has coefficients 11.8, 0.023 and -0.0015; rounding all three to the
    largest's twelve digits moved its trials by 4e-10 of themselves), while a coefficient that is nothing but a
    last-bit remainder (1e-17 beside 5.5) is written as 0.0 on every system."""
    top = max((abs(v) for v in values if math.isfinite(v)), default=0.0)
    if top == 0:
        return [float(v) + 0.0 for v in values]
    finest = _exponent(top) - FINER
    out = []
    for v in values:
        v = float(v)
        if not math.isfinite(v) or v == 0:
            out.append(v + 0.0)
            continue
        out.append(round(v, FIGURES - 1 - max(_exponent(v), finest)) + 0.0)   # + 0.0: never write -0.0
    return out


def same_figures(a: object, b: object) -> bool:
    """`same_library`'s rule for one figure, list or mapping: equal, or within `SAME` of the larger (of the largest
    in a list), or 1e-12 apart near zero. Compare a stored coefficient list with `fixed` of the recomputed one."""
    return _close(a, b)


def _close(a: object, b: object, scale: float = 0.0) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        nums = [abs(v) for v in a + b if _figure(v) and math.isfinite(v)]
        top = max(nums, default=0.0)
        return len(a) == len(b) and all(_close(x, y, top) for x, y in zip(a, b))
    if _figure(a) and _figure(b):
        return a == b or abs(a - b) <= SAME * max(abs(a), abs(b), scale) or abs(a - b) <= 1e-12  # type: ignore[operator]
    return a == b


def _figure(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def same_library(old: dict, new: dict) -> bool:
    """True when two libraries hold the same SIPs, generators, links and figures, but for the date and provenance and
    for figures that differ by no more than `SAME` (a last bit, or a twelfth digit rounded the other way on another
    system). A library beside a problem that is the same as the one that would be written is kept as it is."""
    keep = ('dateCreated', 'provenance')
    return _close({k: v for k, v in old.items() if k not in keep}, {k: v for k, v in new.items() if k not in keep})


def with_arrays(lib: dict, outcomes: dict[str, list[float]]) -> dict:
    """A copy of `lib` with a run's outcomes added as stored SIPs (`SIP_Array` through an `Index` generator), so
    another tool can add to them trial by trial. Every outcome must have the same number of trials. The trials are
    written as `fixed` writes coefficients."""
    counts = {len(v) for v in outcomes.values()}
    if len(counts) > 1:
        raise Refused('Outcomes stored together need the same number of trials.')
    out = json.loads(json.dumps(lib))
    rng = out.setdefault('U01', {}).setdefault('rng', [])
    if not any(r.get('name') == 'index' for r in rng):
        rng.append({'name': 'index', 'function': 'Index', 'arguments': {'counter': 'PM_Index'}})
    if counts:
        out['PM_Trials'] = counts.pop()
    have = {s.get('name') for s in out.setdefault('sips', [])}
    for nm, vals in outcomes.items():
        if nm in have:
            raise Refused(f'The library already has a SIP named {nm!r}.')
        out['sips'].append({'name': nm, 'ref': {'source': 'rng', 'name': 'index'}, 'function': 'SIP_Array',
                            'arguments': {'type': 'array', 'value': fixed([float(v) for v in vals])},
                            'metadata': {k: fixed_figure(v) for k, v in summary(list(vals)).items()} if vals else {}})
    return out


# ---------------------------------------------------------------------------------------------------- the published figures

HDR_WORKBOOK = [  # probabilitymanagement.org/s/HDR_2_0-Seed-Standard.xlsx: entity 1, varId 2, seed3 3, seed4 4
    0.72631796251516789, 0.6267787964316085, 0.88983445649500936, 0.38917183608282357, 0.5422476603416726]

LIBRARY_1 = {  # canonical library 1, as printed in its annotated PDF (probabilitymanagement.org/canonical-libraries)
    'name': 'Single Variable Library', 'dateCreated': '2021-08-17', 'provenance': 'SLS',
    'U01': {'rng': [{'name': 'HDR101', 'function': 'HDR_2_0',
                     'arguments': {'counter': 'PM_Index', 'entity': 1, 'varId': 1, 'seed3': 2, 'seed4': 2}}]},
    'sips': [{'name': 'Unbounded', 'ref': {'source': 'rng', 'name': 'HDR101'}, 'function': 'Metalog_1_0',
              'metadata': {'Average': -0.508109215629409, 'Trial1': 0.108155020321771,
                           'Trial2': 0.422196005333154, 'Trial3': -0.0278776878964113},
              'arguments': {'aCoefficients': [-0.44366710027334577, 0.31428823046335125, -0.46025990428473268,
                                              0.52556291243339126, 2.11565238380833565]}}]}

# canonical library 2's "Marketing" (entity 9039920, varId 8): its three published calibration trials
MARKETING = ([9.872717622, 1.678242357, 2.54967822, 3.535388319, -13.40905029],
             [4.97377773402723, 5.26303264347232, 11.3668582781926])


def check() -> int:
    """Reproduce the published figures; print a line for each and return 0 when all agree."""
    bad = 0

    def say(ok: bool, what: str) -> None:
        nonlocal bad
        bad += not ok
        print(('ok   ' if ok else 'FAIL ') + what)

    got = [hdr(n, entity=1, var_id=2, seed3=3, seed4=4) for n in range(1, 6)]
    say(got == HDR_WORKBOOK, 'the generator: the reference workbook\'s five draws, exactly')
    wrong = calibrated(LIBRARY_1, 1e-13)
    say(not wrong, 'canonical library 1: three published trials, to 13 digits' + ''.join('\n     ' + w for w in wrong))
    a, said = MARKETING
    mk = [quantile(hdr(n, 9039920, 8), a) for n in (1, 2, 3)]
    say(all(abs(g - s) <= 1e-13 * abs(s) for g, s in zip(mk, said)),
        'canonical library 2, "Marketing": three published trials, to 13 digits')
    t = fit_three(17, 24, 35)
    say(all(abs(quantile(p, t) - q) < 1e-12 for p, q in ((0.1, 17), (0.5, 24), (0.9, 35))),
        'three figures 17 / 24 / 35 fitted and returned at 10%, 50%, 90%')
    print(f'{bad} failed' if bad else 'all reproduced')
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ['check']:
        return check()
    if args[:1] == ['trials'] and len(args) >= 2:
        n = int(args[2]) if len(args) > 2 else 3
        try:
            with open(args[1], 'rb') as f:
                lib = read_library(f.read())
            for line in lib.mismatches:
                print('differs:', line)
            for name, vals in generate(lib, n).items():
                print(name, *(repr(x) for x in vals))
        except Refused as e:
            print(e)
            return 1
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())

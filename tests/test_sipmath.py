"""SIPmath 3.x in the standard library alone (enough/sipmath.py; 0.9.4, tracker entry stp-sipmath-module).

Proven by the standard's own published figures, typed in here by hand with their sources: the HDR_2_0 reference
workbook's five draws; canonical libraries 1, 2 (the Gaussian copula) and 8 (the four bound forms and rounding),
each library's calibration trials to 13 digits. Then the three-figure fit in every bound form, fitting from data,
feasibility, the refusals and their sentences, a written library read back, links, determinism, and the module's
promise to import nothing outside the standard library (it is carried unmodified into Comprise).

No third-party code or file: the canonical libraries' figures were read from ProbabilityManagement.org's published
pages and typed in; their density and histogram metadata are left out.
"""
from __future__ import annotations

import ast
import copy
import json
import math
import sys
from pathlib import Path

import pytest

from enough import sipmath as S

MODULE = Path(S.__file__)

# https://www.probabilitymanagement.org/s/HDR_2_0-Seed-Standard.xlsx (entity 1, varId 2, seed3 3, seed4 4)
WORKBOOK = [0.72631796251516789, 0.6267787964316085, 0.88983445649500936, 0.38917183608282357,
            0.5422476603416726]

# Canonical library 2, "Gaussian Copula Development Time Library" (SIPmath_3_0, dateCreated 2021-07-03),
# https://www.probabilitymanagement.org/s/Lib_02_Gauss_2021_08_23.SIPmath, listed at
# https://www.probabilitymanagement.org/canonical-libraries. Typed in by hand; density, min, max and mean left out.
_L2_NAMES = ['Accounts', 'Products', 'Orders', 'Fulfillment']
_L2_COEF = {
    'Accounts': [9.872717622, 1.678242357, 2.54967822, 3.535388319, -13.40905029],
    'Products': [10.28359942, 1.433048092, 1.737463084, 3.927285373, -13.45782811],
    'Orders': [8.526657058, 4.390832871, 7.645594813, -11.34424622, -27.90451926],
    'Fulfillment': [8.93145879, 3.863446641, 6.494528709, -8.804090192, -25.50440804],
    'Marketing': [9.872717622, 1.678242357, 2.54967822, 3.535388319, -13.40905029],
}
L2_TRIALS = {
    'Accounts': [5.91064824323855, 3.99951401423695, 3.61593085127843],
    'Products': [4.81850430027545, 16.264999616127, 9.21182344011462],
    'Orders': [8.84993813887317, 5.73877017205265, 7.90854997496018],
    'Fulfillment': [6.7522436646553, 11.4933053690752, 5.97047076730257],
    'Marketing': [4.97377773402723, 5.26303264347232, 11.3668582781926],
}
_L2_LINKS = {('Accounts', 'Products'): 0.0, ('Accounts', 'Orders'): 0.0, ('Accounts', 'Fulfillment'): 0.0,
             ('Products', 'Orders'): 0.0, ('Products', 'Fulfillment'): 0.75, ('Orders', 'Fulfillment'): 0.0}


def _sip(name: str, ref: dict, coef: list[float], trials: list[float], **extra) -> dict:
    args: dict = {'aCoefficients': coef}
    args.update({k: v for k, v in extra.items() if k in ('lowerBound', 'upperBound')})
    out = {'name': name, 'ref': ref, 'function': 'Metalog_1_0', 'arguments': args,
           'metadata': {f'Trial{n}': t for n, t in enumerate(trials, 1)}}
    if 'rounding' in extra:
        out['rounding'] = extra['rounding']
    return out


LIBRARY_2 = {
    'name': 'Gaussian Copula Development Time Library', 'objectType': 'sipModel', 'libraryType': 'SIPmath_3_0',
    'dateCreated': '2021-07-03', 'version': '0', 'provenance': 'SLS 4-23-21',
    'globalVariables': [{'name': 'correlationMatrixValue', 'value': {
        'columns': _L2_NAMES, 'rows': _L2_NAMES,
        'matrix': [{'row': n, 'col': n, 'value': 1.0} for n in _L2_NAMES]
        + [{'row': a, 'col': b, 'value': v} for (a, b), v in _L2_LINKS.items()]}}],
    'U01': {
        'rng': [{'name': f'HDR{v}', 'function': 'HDR_2_0', 'arguments': {
            'counter': 'PM_Index', 'entity': 9039920, 'varId': v, 'seed3': 0, 'seed4': 0}} for v in range(4, 9)],
        'copula': [{'name': 'Gaussian', 'function': 'GaussianCopula', 'arguments': {
            'correlationMatrix': {'type': 'globalVariables', 'value': 'correlationMatrixValue'},
            'rng': ['HDR4', 'HDR5', 'HDR6', 'HDR7']}, 'copulaLayer': ['cl1', 'cl2', 'cl3', 'cl4']}]},
    'sips': [_sip(n, {'source': 'copula', 'name': 'Gaussian', 'copulaLayer': f'cl{i}'}, _L2_COEF[n], L2_TRIALS[n])
             for i, n in enumerate(_L2_NAMES, 1)]
    + [_sip('Marketing', {'source': 'rng', 'name': 'HDR8'}, _L2_COEF['Marketing'], L2_TRIALS['Marketing'])],
}

# Canonical library 8, "Bounded Rounded Library" (SIPmath_3_0, dateCreated 2021-08-17),
# https://www.probabilitymanagement.org/s/Lib_08_Rounded_Bounded_Single_HDR_2021_08_23.SIPmath. Typed in by hand.
_A8 = [-0.44366710027334577, 0.31428823046335125, -0.4602599042847327, 0.5255629124333913, 2.1156523838083356]
_A8x100 = [-44.36671002733458, 31.428823046335125, -46.02599042847327, 52.556291243339125, 211.56523838083356]
_R = {'source': 'rng', 'name': 'HDR101'}
LIBRARY_8 = {
    'name': 'Bounded Rounded Library', 'objectType': 'sipModel', 'libraryType': 'SIPmath_3_0',
    'dateCreated': '2021-08-17', 'provenance': 'SLS',
    'U01': {'rng': [{'name': 'HDR101', 'function': 'HDR_2_0',
                     'arguments': {'counter': 'PM_Index', 'entity': 1, 'varId': 1, 'seed3': 2, 'seed4': 2}}]},
    'sips': [
        _sip('Unbounded', _R, _A8, [0.108155020321771, 0.422196005333154, -0.0278776878964113]),
        _sip('LowerBounded', _R, _A8, [1.11422045881313, 1.52530746378309, 0.972507308941779], lowerBound=0),
        _sip('UpperBounded', _R, _A8, [4.10251154330337, 4.34439447538021, 3.97173009312584], upperBound=5),
        _sip('Bounded', _R, _A8, [2.63506214351606, 3.02004307526592, 2.46515514678502], lowerBound=0,
             upperBound=5),
        _sip('Unrounded', _R, _A8x100, [10.8155020321771, 42.2196005333154, -2.78776878964113]),
        _sip('RoundNearest', _R, _A8x100, [11, 42, -3], rounding='nearest'),
        _sip('RoundUp', _R, _A8x100, [11, 43, -3], rounding='up'),
        _sip('RoundDown', _R, _A8x100, [10, 42, -2], rounding='down'),
    ],
}


def _rank_corr(x: list[float], y: list[float]) -> float:
    rx = {i: r for r, i in enumerate(sorted(range(len(x)), key=x.__getitem__))}
    ry = {i: r for r, i in enumerate(sorted(range(len(y)), key=y.__getitem__))}
    n = len(x)
    mean = (n - 1) / 2
    return sum((rx[i] - mean) * (ry[i] - mean) for i in range(n)) / sum((r - mean) ** 2 for r in range(n))


def _small_library(links: list[dict] | None = None) -> dict:
    return S.write_library('trial', [
        {'name': 'rent', 'a': S.fit_three(3100, 3600, 4400, lower=0), 'lower': 0, 'entity': 9, 'var_id': 1,
         'unit': 'USD/month'},
        {'name': 'footfall', 'a': S.fit_three(800, 1300, 2100, lower=0), 'lower': 0, 'entity': 9, 'var_id': 2},
        {'name': 'wages', 'a': S.fit_three(1200, 1500, 1900, lower=0), 'lower': 0, 'entity': 9, 'var_id': 3}],
        provenance='the tests', date='2026-12-17', links=links)


# ---------------------------------------------------------------------------------------------------- published figures

def test_hdr_reproduces_the_reference_workbook_exactly():
    assert [S.hdr(n, entity=1, var_id=2, seed3=3, seed4=4) for n in range(1, 6)] == WORKBOOK


def test_canonical_library_1_to_13_digits():
    assert S.calibrated(S.LIBRARY_1, 1e-13) == []
    assert S.read_library(json.dumps(S.LIBRARY_1)).mismatches == []


def test_canonical_library_2_the_copula_to_13_digits():
    got = S.generate(LIBRARY_2, 3)
    for name, said in L2_TRIALS.items():
        for g, s in zip(got[name], said):
            assert abs(g - s) <= 1e-13 * abs(s), (name, g, s)
    assert S.calibrated(LIBRARY_2, 1e-13) == []


def test_canonical_library_2_marketing_published_trials():
    got = S.read_library(json.dumps(LIBRARY_2))
    assert got.mismatches == []
    vals = S.generate(got, 3)['Marketing']
    assert [round(v, 12) for v in vals] == [round(v, 12) for v in (4.97377773402723, 5.26303264347232,
                                                                     11.3668582781926)]


def test_canonical_library_8_bound_forms_and_rounding():
    assert S.calibrated(LIBRARY_8, 1e-13) == []
    got = S.generate(LIBRARY_8, 3)
    assert got['RoundUp'] == [11, 43, -3]      # up is away from zero
    assert got['RoundDown'] == [10, 42, -2]    # down is toward zero
    assert got['RoundNearest'] == [11, 42, -3]


def test_rounding_nearest_sends_halves_away_from_zero():
    lib = copy.deepcopy(LIBRARY_8)
    lib['sips'] = [_sip('half', _R, [2.5], [], rounding='nearest'), _sip('neg', _R, [-2.5], [], rounding='nearest')]
    got = S.generate(lib, 1)
    assert got == {'half': [3.0], 'neg': [-3.0]}


# ---------------------------------------------------------------------------------------------------- fitting

@pytest.mark.parametrize('lower, upper', [(None, None), (10, None), (None, 60), (10, 60), (0, 100)])
def test_every_bound_form_returns_its_three_figures(lower, upper):
    a = S.fit_three(17, 24, 35, lower=lower, upper=upper)
    for p, q in ((0.1, 17), (0.5, 24), (0.9, 35)):
        assert abs(S.quantile(p, a, lower, upper) - q) < 1e-9
    assert S.feasible(a)
    if lower is not None:
        assert S.quantile(1e-9, a, lower, upper) > lower
    if upper is not None:
        assert S.quantile(1 - 1e-9, a, lower, upper) < upper


def test_two_bound_form_with_a_nonzero_floor_follows_keelin():
    a = S.fit_three(17, 24, 35, lower=10, upper=60)
    m = sum(c * S.basis(j, 0.3) for j, c in enumerate(a, 1))
    assert S.quantile(0.3, a, 10, 60) == pytest.approx((10 + 60 * math.exp(m)) / (1 + math.exp(m)), rel=1e-15)


def test_other_percentiles_for_the_three_figures():
    a = S.fit_three(5, 8, 20, p=0.05, lower=0)
    assert S.quantile(0.05, a, 0) == pytest.approx(5)
    assert S.quantile(0.95, a, 0) == pytest.approx(20)


def test_fit_data_recovers_a_known_metalog():
    a = [10.0, 2.0, 0.5, 1.0, 0.3]
    xs = [S.quantile((i + 0.5) / 400, a) for i in range(400)]
    got = S.fit_data(xs, terms=5)
    assert got == pytest.approx(a, abs=1e-8)


def test_fit_data_with_bounds_and_many_terms_is_feasible():
    xs = [S.hdr(n, 7, 7) for n in range(1, 301)]  # uniform data on (0, 1)
    a = S.fit_data(xs, terms=12, lower=0, upper=1)
    assert S.feasible(a) and 2 <= len(a) <= 12
    assert S.quantile(0.5, a, 0, 1) == pytest.approx(0.5, abs=0.05)


def test_feasibility_closed_form_and_grid():
    assert S.feasible([0, 1]) and not S.feasible([0, -1])
    assert S.feasible([0, 1, 1.6]) and not S.feasible([0, 1, 1.7])
    assert S.feasible(_A8)
    assert not S.feasible([0, 1, 0, 0, 0, 0, 0, 0, 0, -400])   # a strong high term bends it back
    assert not S.feasible([0.0] * 17)


def test_density_integrates_to_about_one():
    a = S.fit_three(17, 24, 35, lower=10, upper=60)
    ys = [i / 2000 for i in range(1, 2000)]
    xs = [S.quantile(y, a, 10, 60) for y in ys]
    area = sum((xs[i + 1] - xs[i]) * (S.density(ys[i], a, 10, 60) + S.density(ys[i + 1], a, 10, 60)) / 2
               for i in range(len(ys) - 1))
    assert 0.98 < area < 1.0


# ---------------------------------------------------------------------------------------------------- refusals

@pytest.mark.parametrize('call, words', [
    (lambda: S.fit_three(10, 11, 100), 'Give a floor'),
    (lambda: S.fit_three(10, 99, 100), 'Give a ceiling'),
    (lambda: S.fit_three(3, 2, 1), 'must rise'),
    (lambda: S.fit_three(5, 8, 20, lower=6), 'above the floor'),
    (lambda: S.fit_three(5, 8, 20, upper=19), 'below the ceiling'),
    (lambda: S.fit_three(5, 8, 20, lower=30, upper=1), 'below the ceiling'),
    (lambda: S.fit_data([1, 2]), 'three observations'),
    (lambda: S.fit_data([1, 2, 3], terms=17), 'sixteen'),
    (lambda: S.fit_data([1, 2, 3], lower=1), 'floor'),
    (lambda: S.cholesky([[1, 0.9, 0.9], [0.9, 1, -0.9], [0.9, -0.9, 1]]), 'cannot all hold'),
])
def test_refusals_are_sentences(call, words):
    with pytest.raises(S.Refused) as e:
        call()
    msg = str(e.value)
    assert words in msg and msg.endswith('.') and msg[0].isupper()


def _with_sip_function(fn: str) -> dict:
    lib = copy.deepcopy(S.LIBRARY_1)
    lib['sips'][0]['function'] = fn
    return lib


@pytest.mark.parametrize('fn, words', [
    ('Metalog_2_0', 'second metalog'), ('Lookup_Table', 'lookup table'), ('GeneralizedMetalog', 'generalized'),
    ('VendorThing', "'VendorThing'"),
])
def test_unread_functions_are_refused_by_name(fn, words):
    with pytest.raises(S.Refused, match=words):
        S.read_library(_with_sip_function(fn))


def test_a_seed_left_for_the_reader_is_refused():
    lib = copy.deepcopy(S.LIBRARY_1)
    lib['U01']['rng'][0]['arguments']['seed3'] = {'type': 'parameter', 'name': 'yourSeed'}
    with pytest.raises(S.Refused, match="left for the reader to supply.*'yourSeed'"):
        S.read_library(lib)


def test_seeds_given_as_whole_floats_are_read():
    lib = copy.deepcopy(S.LIBRARY_1)
    lib['U01']['rng'][0]['arguments'].update(seed3=2.0, seed4=2.0)
    assert S.read_library(lib).mismatches == []


@pytest.mark.parametrize('change, words', [
    (lambda lib: lib.update(libraryType='SIPmath_2_1'), 'only SIPmath 3.0 and 3.1'),
    (lambda lib: lib.update(objectType='other'), 'not a library'),
    (lambda lib: lib['sips'][0]['ref'].update(source='url'), 'nothing is fetched'),
    (lambda lib: lib['sips'][0].update(rounding='banker'), 'only nearest, up and down'),
    (lambda lib: lib['U01']['rng'][0].update(function='MersenneTwister'), "'MersenneTwister'"),
    (lambda lib: lib['sips'][0]['arguments'].update(aCoefficients=[1.0] * 17), 'one to sixteen'),
])
def test_library_faults_are_refused(change, words):
    lib = copy.deepcopy(S.LIBRARY_1)
    change(lib)
    with pytest.raises(S.Refused, match=words):
        S.read_library(lib)


def test_bad_json_and_non_numbers_are_refused():
    with pytest.raises(S.Refused, match='not valid JSON'):
        S.read_library('{"name": ')
    with pytest.raises(S.Refused, match='NaN'):
        S.read_library('{"name": "x", "sips": [], "v": NaN}')


def test_nothing_is_evaluated():
    lib = copy.deepcopy(S.LIBRARY_1)
    lib['sips'][0]['function'] = "__import__('os').system('false')"
    with pytest.raises(S.Refused, match='not read here'):
        S.read_library(lib)
    source = MODULE.read_text()
    assert 'eval(' not in source and 'exec(' not in source


# ---------------------------------------------------------------------------------------------------- 3.1, arrays

def test_a_3_1_library_using_only_what_we_read_is_accepted():
    lib = copy.deepcopy(LIBRARY_2)
    lib['libraryType'] = 'SIPmath_3_1'
    got = S.read_library(json.dumps(lib).encode('utf-8-sig'))
    assert got.mismatches == [] and got.sips == _L2_NAMES + ['Marketing']


def test_a_3_1_library_using_metalog_2_is_refused():
    lib = copy.deepcopy(LIBRARY_2)
    lib['libraryType'] = 'SIPmath_3_1'
    lib['sips'][2]['function'] = 'Metalog_2_0'
    with pytest.raises(S.Refused) as e:
        S.read_library(lib)
    assert "'Orders'" in str(e.value) and 'Metalog_1_0' in str(e.value)


def test_stored_arrays_through_an_index_and_with_arrays():
    lib = S.with_arrays(_small_library(), {'profit': [1.0, 2.0, 3.0, 4.0]})
    back = S.read_library(json.dumps(lib))
    assert back.mismatches == [] and lib['PM_Trials'] == 4
    assert S.generate(back, 2, start=3)['profit'] == [3.0, 4.0]
    with pytest.raises(S.Refused, match='stores 4 trials'):
        S.generate(back, 5)


# ---------------------------------------------------------------------------------------------------- writing

def test_a_written_library_reads_back_to_the_same_trials():
    lib = _small_library([{'between': ['rent', 'footfall'], 'rho': 0.5}])
    assert lib['libraryType'] == 'SIPmath_3_0' and lib['objectType'] == 'sipModel'
    text = json.dumps(lib)
    back = S.read_library(text)
    assert back.mismatches == [] and back.sips == ['rent', 'footfall', 'wages']
    assert S.generate(back, 50) == S.generate(lib, 50)
    meta = lib['sips'][0]['metadata']
    assert meta['unit'] == 'USD/month' and {'Trial1', 'Trial2', 'Trial3', 'mean', 'p10', 'p50', 'p90'} <= set(meta)
    assert abs(meta['p10'] - 3100) < 120 and abs(meta['p50'] - 3600) < 90 and abs(meta['p90'] - 4400) < 160


def test_links_move_together_and_unlinked_pairs_do_not():
    v = S.generate(_small_library([{'between': ['rent', 'footfall'], 'rho': 0.5}]), 1000)
    assert 0.38 < _rank_corr(v['rent'], v['footfall']) < 0.58
    assert abs(_rank_corr(v['rent'], v['wages'])) < 0.1
    neg = S.generate(_small_library([{'between': ['rent', 'wages'], 'rho': -0.8}]), 1000)
    assert _rank_corr(neg['rent'], neg['wages']) < -0.7


def test_writing_refuses_bad_links_and_infeasible_coefficients():
    with pytest.raises(S.Refused, match='two different quantities'):
        _small_library([{'between': ['rent', 'nothing'], 'rho': 0.5}])
    with pytest.raises(S.Refused, match='rises everywhere'):
        S.write_library('x', [{'name': 'q', 'a': [0, 1, 1.7], 'entity': 1, 'var_id': 1}], 'p', '2026-12-17')


def test_determinism_same_library_same_trials():
    a = S.generate(json.loads(json.dumps(LIBRARY_2)), 200)
    b = S.generate(json.loads(json.dumps(LIBRARY_2)), 200)
    assert a == b
    assert S.generate(LIBRARY_2, 10, start=191) == {k: v[190:] for k, v in a.items()}


def test_summary():
    got = S.summary([float(i) for i in range(1, 102)])
    assert got == {'p10': 11.0, 'p50': 51.0, 'p90': 91.0, 'mean': 51.0}


# ---------------------------------------------------------------------------------------------------- the same bytes everywhere

class _Shifted:
    """`math` and the normal distribution as another system's: every exp, log, cdf and inv_cdf off in its last bits."""

    def __init__(self, f: float):
        self.f = f
        self.n = S._N

    def __getattr__(self, name: str):
        return getattr(math, name)

    def exp(self, x: float) -> float:
        return math.exp(x) * self.f

    def log(self, x: float) -> float:
        return math.log(x) * self.f

    def cdf(self, x: float) -> float:
        return min(self.n.cdf(x) * self.f, math.nextafter(1.0, 0.0))

    def inv_cdf(self, p: float) -> float:
        return self.n.inv_cdf(p) * self.f


def _shifted_library(monkeypatch, f: float) -> str:
    """`_small_library` with a link, fitted and drawn on a system whose transcendentals are off by f, plus an estimate
    whose skew is nothing but a last-bit remainder (floor 0, figures 1, 10, 100: r = ln 10 / ln 100)."""
    with monkeypatch.context() as m:
        m.setattr(S, 'math', _Shifted(f))
        m.setattr(S, '_N', _Shifted(f))
        lib = _small_library([{'between': ['rent', 'footfall'], 'rho': 0.5}])
        even = S.write_library('even', [{'name': 'even', 'a': S.fit_three(1, 10, 100, lower=0), 'lower': 0,
                                         'entity': 9, 'var_id': 4}], 'the tests', '2026-12-17')
    return json.dumps([lib, even], indent=1)


def test_computed_figures_are_written_to_twelve_significant_digits():
    lib = _small_library([{'between': ['rent', 'footfall'], 'rho': 0.5}])
    for sip in lib['sips']:
        figures = sip['arguments']['aCoefficients'] + [v for k, v in sip['metadata'].items() if k != 'unit']
        assert all(v == float(f'{v:.{S.FIGURES}g}') for v in figures), figures
    assert S.read_library(json.dumps(lib)).mismatches == []                    # the trials recompute from the file
    assert S.fixed([5.5, 1e-17, -1e-17]) == [5.5, 0.0, 0.0]
    assert repr(S.fixed([-1e-17, 2.0])[0]) == '0.0'                            # never -0.0
    assert S.fixed_figure(13347.749410393006) == S.fixed_figure(13347.74941039303) == 13347.7494104


def test_a_small_coefficient_keeps_its_own_twelve_digits():
    """Lane XR: a coefficient is written to twelve digits of itself, never finer than fourteen of the largest. Rounding
    every coefficient to the largest's twelfth digit cut a range of 130,000 to 144,000 on a floor of 0 to 10, 8 and 7
    digits, which moved its trials by 4e-10 of themselves."""
    assert S.fixed(S.fit_three(130000, 137000, 144000, lower=0)) == [11.8277362048, 0.023274555131, -0.001487161151]
    assert S.fixed([5.5, 0.0123456789012345, 0.00123456789012345, 1e-17, -1e-17]) == \
        [5.5, 0.0123456789012, 0.0012345678901, 0.0, 0.0]               # 1e-13 of the largest is the finest place
    assert S.fixed(S.fit_three(1, 10, 100, lower=0))[2] == 0.0                 # a last-bit remainder is still 0.0
    assert S.same_figures([11.8277362048, 0.0232745551, -0.0014871612],     # a library written the older way
                          S.fixed(S.fit_three(130000, 137000, 144000, lower=0)))
    assert not S.same_figures([11.8277362048, 0.0232745551, -0.0014871612], [11.8277362048, 0.0232745551, -0.0015])


@pytest.mark.parametrize('low, mid, high, lower', [
    (130000, 137000, 144000, 0), (1e-6, 2e-6, 5e-6, 0), (-0.001, 0.0001, 0.002, -1), (2.1e6, 2.5e6, 3.4e6, None),
    (2.1e6, 2.5e6, 3.4e6, 0), (999.9, 1000, 1000.1, 0)])
def test_trials_from_the_written_coefficients_are_the_fits_own(low, mid, high, lower):
    """Trials drawn from the coefficients as written lie within 1e-10 of the unrounded fit's (relative). The rule
    before lane XR missed this by 4e-10 (130,000 to 144,000), 2e-10 (near zero) and 5e-8 (around zero, floor -1)."""
    a = S.fit_three(low, mid, high, lower=lower)
    w = S.fixed(a)
    for k in range(1, 1001):
        y = (k - 0.5) / 1000
        want = S.quantile(y, a, lower)
        assert abs(S.quantile(y, w, lower) - want) <= 1e-10 * abs(want), (y, want)


def test_last_bits_from_another_system_give_the_same_bytes(monkeypatch):
    here = _shifted_library(monkeypatch, 1.0)
    for f in (1 + 1e-15, 1 - 1e-15, 1 + 4e-15, 1 - 4e-15):
        assert _shifted_library(monkeypatch, f) == here, f


def test_same_library_takes_last_bits_and_the_twelfth_digit_as_the_same():
    lib = _small_library([{'between': ['rent', 'footfall'], 'rho': 0.5}])
    other = copy.deepcopy(lib)
    other['dateCreated'], other['provenance'] = '2027-01-01', 'elsewhere'
    sip = other['sips'][0]
    sip['metadata']['Trial1'] *= 1 + 1e-11                                     # a twelfth digit rounded the other way
    sip['arguments']['aCoefficients'][0] *= 1 - 3e-15                          # an older library's last bits
    sip['arguments']['aCoefficients'][2] *= 1 + 1e-12
    assert S.same_library(lib, other) and S.same_library(other, lib)
    beyond = copy.deepcopy(other)
    beyond['sips'][0]['metadata']['mean'] *= 1 + 1e-9
    assert not S.same_library(lib, beyond)
    moved = copy.deepcopy(other)
    moved['U01']['rng'][0]['arguments']['varId'] = 7
    assert not S.same_library(lib, moved)
    more = copy.deepcopy(other)
    more['sips'][0]['metadata']['density'] = [1.0]
    assert not S.same_library(lib, more)


def test_check_reproduces_the_published_figures(capsys):
    assert S.main(['check']) == 0
    assert 'FAIL' not in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------------- standard library

def test_imports_only_the_standard_library():
    tree = ast.parse(MODULE.read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split('.')[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, 'no relative imports: the file is carried alone into Comprise'
            names.add((node.module or '').split('.')[0])
    assert names, 'the module imports something'
    assert names <= set(sys.stdlib_module_names) | {'__future__'}, names - set(sys.stdlib_module_names)
    assert 'enough' not in names

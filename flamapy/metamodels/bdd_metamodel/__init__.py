import os
from importlib.util import find_spec

from flamapy.core.manifest import CostCurve, FailureCurve, OperationCapability, PluginManifest
from flamapy.core.models.language_level import LanguageLevel, MajorLevel, MinorLevel

# Costs are estimated milliseconds from the 2026-12-20 calibration: 1,597 models (the SoSyM
# benchmark corpus plus betty synthetic models, 3-18,616 features) on Linux, 300 s cap per step.
# Each value is the 90th percentile of its size bin, counting a failure as the cap, and never
# decreases with the size; the failure curves give the share of the bin that did not finish.
#
# What an operation costs depends on the engine installed, so the manifest takes the curves of
# the one FmToBDD will use: `python` is dd's pure-Python engine (dd.autoref, what dd installs on
# macOS, Windows and Pyodide), `cudd` is dd with CUDD (its Linux x86_64 wheels) and `native`
# compiles with flamapy-cudd (the `fast` extra), measured with dd.cudd running the queries.
# Compiling is the wall. Models that did not compile: python 50% at 201-500 features and 85% at
# 501-1,000; cudd 27% and native 3% at 501-1,000; every engine at least 98% beyond, hence the
# 1,000-feature ceiling. Once compiled, every query is cheap.
_MAX_FEATURES = 1000

_TRANSFORMATION: dict[str, tuple[CostCurve, FailureCurve]] = {
    'python': (((25, 8), (50, 19), (100, 39), (200, 860), (1000, 300000)),
               ((200, 0.0), (500, 0.5), (1000, 0.85))),
    'cudd': (((25, 14), (50, 19), (100, 27), (200, 140), (500, 110000), (1000, 300000)),
             ((500, 0.0), (1000, 0.27))),
    'native': (((25, 48), (50, 59), (100, 71), (200, 610), (1000, 39000)),
               ((25, 0.0), (100, 0.01), (1000, 0.03))),
}

_OPERATIONS: dict[str, dict[str, CostCurve]] = {
    'python': {
        'satisfiable': ((100, 1), (200, 3), (500, 8), (1000, 63)),
        'satisfiable_configuration': ((100, 1), (200, 7), (1000, 310)),
        'core_features': ((25, 1), (50, 2), (100, 5), (200, 54), (1000, 5100)),
        'dead_features': ((25, 1), (50, 2), (100, 4), (200, 38), (1000, 4300)),
        'false_optional_features': ((25, 1), (50, 4), (100, 9), (200, 85), (1000, 9100)),
        'configurations_number': ((100, 1), (200, 10), (1000, 830)),
        'commonality': ((50, 1), (100, 2), (200, 18), (1000, 1400)),
        'sampling': ((25, 2), (50, 4), (100, 7), (200, 59), (1000, 6000)),
    },
    'cudd': {
        'satisfiable': ((100, 1), (200, 3), (500, 16), (1000, 65)),
        'satisfiable_configuration': ((200, 1), (500, 11), (1000, 15)),
        'core_features': ((50, 1), (100, 2), (200, 11), (500, 370), (1000, 570)),
        'dead_features': ((50, 1), (100, 2), (200, 10), (500, 370), (1000, 540)),
        'false_optional_features': (
            (25, 1), (50, 2), (100, 5), (200, 35), (500, 1100), (1000, 1600)),
        'configurations_number': ((50, 1), (100, 2), (200, 11), (500, 370), (1000, 560)),
        'commonality': ((50, 1), (100, 3), (200, 18), (500, 580), (1000, 880)),
        'sampling': ((25, 1), (50, 3), (100, 4), (200, 23), (500, 820), (1000, 1200)),
    },
    'native': {
        'satisfiable': ((100, 1), (200, 3), (500, 16), (1000, 63)),
        'satisfiable_configuration': ((500, 1), (1000, 6)),
        'core_features': ((100, 1), (200, 5), (500, 38), (1000, 300)),
        'dead_features': ((100, 1), (200, 5), (500, 60), (1000, 280)),
        'false_optional_features': (
            (25, 1), (50, 2), (100, 3), (200, 17), (500, 140), (1000, 810)),
        'configurations_number': ((100, 1), (200, 6), (500, 42), (1000, 290)),
        'commonality': ((50, 1), (100, 2), (200, 8), (500, 72), (1000, 370)),
        'sampling': ((25, 1), (50, 2), (100, 3), (200, 15), (500, 120), (1000, 640)),
    },
}


def _installed(module: str) -> bool:
    try:
        return find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def _engines() -> tuple[str, str]:
    """The engines that compile the BDD and that run the queries, as FmToBDD and BDDModel
    choose them (FLAMAPY_BDD_BUILDER is read once, when the plugin is loaded)."""
    dd_engine = 'cudd' if _installed('dd.cudd') else 'python'
    builder = os.environ.get('FLAMAPY_BDD_BUILDER', 'auto').strip().lower()
    if builder == 'python' or not _installed('flamapy_cudd'):
        return dd_engine, dd_engine
    # flamapy-cudd only compiles: without dd.cudd the queries run in the pure-Python engine.
    return 'native', 'native' if dd_engine == 'cudd' else 'python'


def build_manifest(compiler: str, queries: str) -> PluginManifest:
    """The manifest for a compilation engine and a query engine ('python', 'cudd', 'native')."""
    transformation_cost, transformation_failure = _TRANSFORMATION[compiler]
    operations = {name: OperationCapability(cost_curve=curve)
                  for name, curve in _OPERATIONS[queries].items()}
    # Listing is bounded by the number of configurations, not by the BDD: about 3 us and 1 KB
    # per configuration (measured 2026-11-08 on 16 UVLHub models of 1e3-1.5e6 configurations),
    # so a million already takes ~1 GB. Using the exact counts of the SoSyM benchmark
    # (rq2_bdd_final), the share of UVLHub models with at most a million configurations is 100%
    # up to 30 features, 76% at 31-50, 36% at 51-75 and under 25% beyond; with the same ~70%
    # rule as the compilation ceiling, the limit is 50 features.
    operations['configurations'] = OperationCapability(max_features=50)
    return PluginManifest(
        name='bdd',
        calibration='2026-12-20',
        extension='bdd',
        supported_level=LanguageLevel(MajorLevel.BOOLEAN, {MinorLevel.GROUP_CARDINALITY}),
        # Every operation needs the compiled BDD, so the ceiling is plugin-wide.
        max_features=_MAX_FEATURES,
        transformation_cost_curve=transformation_cost,
        transformation_failure_curve=transformation_failure,
        operations=operations,
    )


MANIFEST = build_manifest(*_engines())

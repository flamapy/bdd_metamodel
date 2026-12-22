"""The manifest takes the cost curves of the BDD engine that is installed."""
import pytest

from flamapy.metamodels import bdd_metamodel


@pytest.mark.parametrize('modules, builder, expected', [
    (set(), 'auto', ('python', 'python')),
    ({'dd.cudd'}, 'auto', ('cudd', 'cudd')),
    ({'dd.cudd', 'flamapy_cudd'}, 'auto', ('native', 'native')),
    ({'dd.cudd', 'flamapy_cudd'}, 'python', ('cudd', 'cudd')),
    ({'flamapy_cudd'}, 'native', ('native', 'python')),
])
def test_engines_follow_what_is_installed(monkeypatch, modules, builder, expected):
    monkeypatch.setattr(bdd_metamodel, '_installed', modules.__contains__)
    monkeypatch.setenv('FLAMAPY_BDD_BUILDER', builder)
    assert bdd_metamodel._engines() == expected


def test_the_detected_engine_is_the_one_the_plugin_uses(monkeypatch):
    from flamapy.metamodels.bdd_metamodel.models.bdd_model import DD_BACKEND
    monkeypatch.setenv('FLAMAPY_BDD_BUILDER', 'python')
    compiler, _ = bdd_metamodel._engines()
    assert (compiler == 'cudd') == (DD_BACKEND == 'cudd')


def test_the_native_builder_is_estimated_faster_on_large_models_only():
    native = bdd_metamodel.build_manifest('native', 'native')
    cudd = bdd_metamodel.build_manifest('cudd', 'cudd')
    assert native.transformation_cost_at(50) > cudd.transformation_cost_at(50)
    assert native.transformation_cost_at(800) < cudd.transformation_cost_at(800)

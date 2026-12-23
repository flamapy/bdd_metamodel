"""The compact copy of a BDD, against dd and against trying every assignment."""
import itertools

import pytest

from flamapy.metamodels.bdd_metamodel.models import BDDModel
from flamapy.metamodels.bdd_metamodel.operations import BDDBackbone, BDDFeatureInclusionProbability

VARIABLES = ["a", "b", "c", "d", "e"]


def _model(expression):
    model = BDDModel()
    model.build_bdd(expression, list(VARIABLES))
    model.vars_features = {var: var.upper() for var in VARIABLES}
    model.features_vars = {var.upper(): var for var in VARIABLES}
    return model


@pytest.mark.parametrize("expression", [
    "TRUE", "FALSE", "a", "~a", "e", "~e", "c", "a & ~a",
    "a & (b | c) & ~(d & e)", "(a ^ b) ^ (c ^ e)", "~((a => b) & (c <=> d))",
    "(a & ~c) | (~a & e)", "a & b & ~d",
])
def test_against_every_assignment(expression):
    model = _model(expression)
    models = [values for values in itertools.product([False, True], repeat=len(VARIABLES))
              if model.bdd.let(dict(zip(VARIABLES, values)), model.root) == model.bdd.true]
    compact = model.compact()
    columns = [[values[index] for values in models] for index in range(len(VARIABLES))]
    assert compact.count_models() == (len(models), [sum(column) for column in columns])
    assert compact.possible_values() == ([True in column for column in columns],
                                         [False in column for column in columns])


def test_the_copy_is_shared_until_the_bdd_changes():
    model = _model("a & b")
    compact = model.compact()
    assert BDDBackbone().execute(model).get_result() == {"core": ["A", "B"], "dead": []}
    assert model.compact() is compact

    model.root = model.bdd.add_expr("a & ~b")
    assert BDDBackbone().execute(model).get_result() == {"core": ["A"], "dead": ["B"]}
    assert BDDFeatureInclusionProbability().execute(model).get_result() == {
        "A": 1.0, "B": 0.0, "C": 0.5, "D": 0.5, "E": 0.5}

    compact = model.compact()
    model.vars_order.append("f")  # also when the same list is changed
    model.bdd.declare("f")
    assert model.compact() is not compact
    assert model.compact().count_models()[0] == 16

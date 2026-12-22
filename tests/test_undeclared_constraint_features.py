"""A constraint that names a feature the model does not declare is rejected with a FlamaException,
as the SAT and Z3 backends do, instead of letting an error of the BDD engine escape
(flamapy/bdd_metamodel#40)."""
import pytest

from flamapy.core.exceptions import FlamaException
from flamapy.metamodels.fm_metamodel.transformations import UVLReader
from flamapy.metamodels.bdd_metamodel.transformations import FmToBDD
from flamapy.metamodels.bdd_metamodel.operations import BDDSatisfiable


def _bdd(tmp_path, text: str):
    src = tmp_path / 'model.uvl'
    src.write_text(text)
    # Read even when malformed: the encoding has a check of its own.
    model = UVLReader(str(src), allow_malformed_model=True).transform()
    return FmToBDD(model).transform()


@pytest.mark.parametrize('constraint', ['B', 'x.B', 'A => Ghost'],
                         ids=['plain_name', 'dotted_name', 'in_an_implication'])
def test_undeclared_feature_raises_flama_exception(tmp_path, constraint: str) -> None:
    with pytest.raises(FlamaException, match='is not in the model'):
        _bdd(tmp_path, f'features\n    A\nconstraints\n    {constraint}\n')


def test_declared_features_still_compile(tmp_path) -> None:
    model = _bdd(tmp_path, 'features\n    R\n        optional\n            A\n            B\n'
                           'constraints\n    A => B\n')
    assert BDDSatisfiable().execute(model).get_result()


def test_arithmetic_constraints_are_left_out_with_a_warning(tmp_path) -> None:
    # The BDD encodes only the logical constraints; one over an attribute is left out, not
    # rejected, and the transformation says so (flamapy/flamapy#5)
    with pytest.warns(UserWarning, match='BDD encoding leaves out the 1 non-Boolean'):
        model = _bdd(tmp_path, 'features\n    R\n        optional\n            A {Price 5}\n'
                               'constraints\n    A.Price > 3\n')
    assert BDDSatisfiable().execute(model).get_result()

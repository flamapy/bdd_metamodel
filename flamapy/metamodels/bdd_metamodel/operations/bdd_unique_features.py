from typing import Any, Optional, cast

from flamapy.core.models import VariabilityModel
from flamapy.core.operations.descriptor import OperationDescriptor
from flamapy.metamodels.configuration_metamodel.models.configuration import Configuration
from flamapy.metamodels.bdd_metamodel.models import BDDModel
from flamapy.metamodels.bdd_metamodel.operations.interfaces import UniqueFeatures
from flamapy.metamodels.bdd_metamodel.operations.bdd_feature_inclusion_probability import (
    partial_assignment,
)
from flamapy.metamodels.bdd_metamodel.operations.bdd_traversals import variables_true_once


class BDDUniqueFeatures(UniqueFeatures):

    facade = OperationDescriptor(
        doc=(
            'Returns features that appear in exactly one valid configuration. These\n'
            'features uniquely identify a single product in the product line.'
        ),
        returns='Union[None, List[str]]',
        name='unique_features', operation='BDDUniqueFeatures', default_backend='bdd'
    )
    def __init__(self) -> None:
        self._result: list[Any] = []
        self._partial_configuration: Optional[Configuration] = None

    def set_partial_configuration(self, partial_configuration: Optional[Configuration]) -> None:
        self._partial_configuration = partial_configuration

    def execute(self, model: VariabilityModel) -> "BDDUniqueFeatures":
        bdd_model = cast(BDDModel, model)
        self._result = unique_features(bdd_model, self._partial_configuration)
        return self

    def get_result(self) -> list[Any]:
        return self._result

    def unique_features(self) -> list[Any]:
        return self.get_result()


def unique_features(bdd_model: BDDModel, config: Optional[Configuration] = None) -> list[Any]:
    """Features selected in exactly one configuration.

    One traversal of the BDD in each direction answers for every feature (see
    `variables_true_once`). With a partial configuration, only the configurations that extend it
    count, except for the features it deselects: those are counted as if it selected them.
    """
    bdd = bdd_model.bdd
    values = partial_assignment(bdd_model, config) or {}
    root = bdd.let(values, bdd_model.root) if values else bdd_model.root
    free = [var for var in bdd_model.vars_order if var not in values]
    once = dict(zip(free, variables_true_once(bdd_model, root, free)))
    is_only_one = bdd_model.count_models(root, len(free)) == 1
    for var, selected in values.items():
        if selected:
            once[var] = is_only_one
        else:
            flipped = bdd.let({**values, var: True}, bdd_model.root)
            once[var] = bdd_model.count_models(flipped, len(free)) == 1
    return [feature for var, feature in bdd_model.vars_features.items() if once[var]]

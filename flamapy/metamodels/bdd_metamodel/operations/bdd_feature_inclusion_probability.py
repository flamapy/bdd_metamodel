from fractions import Fraction
from typing import Any, Optional, cast

from flamapy.core.models import VariabilityModel
from flamapy.core.operations.descriptor import OperationDescriptor
from flamapy.metamodels.configuration_metamodel.models.configuration import Configuration
from flamapy.metamodels.bdd_metamodel.models import BDDModel, CompactBDD
from flamapy.metamodels.bdd_metamodel.operations.interfaces import FeatureInclusionProbability


class BDDFeatureInclusionProbability(FeatureInclusionProbability):
    """The Feature Inclusion Probability (FIP) operation determines the probability
    for a variable to be included in a valid solution.

    Ref.: [Heradio et al. 2019. Supporting the Statistical Analysis of Variability Models.
    (https://doi.org/10.1109/ICSE.2019.00091)]
    """

    facade = OperationDescriptor(
        doc=(
            'Returns a mapping from each feature name to its inclusion probability: the\n'
            'fraction of valid configurations in which that feature is selected. Core\n'
            'features have probability 1.0 and dead features have probability 0.0.'
        ),
        returns='Union[None, Dict[str, float]]',
        name='feature_inclusion_probability', operation='BDDFeatureInclusionProbability',
        default_backend='bdd',
    )

    def __init__(self) -> None:
        self._result: dict[Any, float] = {}
        self._partial_configuration: Optional[Configuration] = None

    def set_partial_configuration(self, partial_configuration: Optional[Configuration]) -> None:
        self._partial_configuration = partial_configuration

    def execute(self, model: VariabilityModel) -> "BDDFeatureInclusionProbability":
        bdd_model = cast(BDDModel, model)
        assignment = partial_assignment(bdd_model, self._partial_configuration)
        self._result = feature_inclusion_probabilities(bdd_model, assignment)
        return self

    def get_result(self) -> dict[Any, float]:
        return self._result

    def feature_inclusion_probability(self) -> dict[Any, float]:
        return self.get_result()


def partial_assignment(bdd_model: BDDModel,
                       configuration: Optional[Configuration]) -> Optional[dict[Any, bool]]:
    """The BDD variable assignment of a (partial or full) configuration, or None."""
    if configuration is None:
        return None
    selections = configuration.selections(bdd_model.features_vars)
    assignment = {bdd_model.features_vars[feat]: selected
                  for feat, selected in selections.items()}
    if configuration.is_full:
        for feature in bdd_model.features_vars.keys():
            if feature not in configuration.elements:
                assignment[bdd_model.features_vars[feature]] = False
    return assignment


def feature_inclusion_probabilities(bdd_model: BDDModel,
                                    assignment: Optional[dict[str, bool]] = None
                                   ) -> dict[str, float]:
    """Inclusion probability of each feature, as a float (see feature_inclusion_fractions)."""
    return {feat: float(prob)
            for feat, prob in feature_inclusion_fractions(bdd_model, assignment).items()}


def exact_feature_inclusion(bdd_model: BDDModel,
                            configuration: Optional[Configuration] = None
                            ) -> dict[str, Fraction]:
    """Exact inclusion probability of each feature under a configuration.

    Use it, not the floats, to decide whether a feature is core (== 1), dead (== 0), variant
    (strictly between) or pure optional (== 1/2).
    """
    return feature_inclusion_fractions(bdd_model, partial_assignment(bdd_model, configuration))


def feature_inclusion_fractions(bdd_model: BDDModel,
                                assignment: Optional[dict[str, bool]] = None
                               ) -> dict[str, Fraction]:
    """Exact inclusion probability of each feature, as a Fraction (0 without configurations)."""
    total, counts = feature_inclusion_counts(bdd_model, assignment)
    return {feat: Fraction(count, total) if total else Fraction(0)
            for feat, count in counts.items()}


def feature_inclusion_counts(bdd_model: BDDModel,
                             assignment: Optional[dict[str, bool]] = None
                             ) -> tuple[int, dict[str, int]]:
    """The number of configurations (under the assignment) and, per feature, the number of
    them that select the feature: exact integers, from one traversal of the BDD.

    A feature is core iff its count equals the total, dead iff it is 0, unique iff it is 1.
    Decisions like these must not be taken on a float: on models with many configurations, a
    probability within 1e-16 of 1 rounds to 1.0, and one below ~1e-308 to 0.0.
    """
    if assignment:
        free = [var for var in bdd_model.vars_order if var not in assignment]
        total, selected = CompactBDD(
            bdd_model.bdd.let(assignment, bdd_model.root), free).count_models()
    else:
        assignment = {}
        free = bdd_model.vars_order
        total, selected = bdd_model.compact().count_models()
    counts = dict(zip(free, selected))
    counts.update((var, total if value else 0) for var, value in assignment.items())
    # Declaration order, not vars_order: the order of the levels depends on the builder and on
    # reordering, and the results must not.
    return total, {feature: counts[var] for var, feature in bdd_model.vars_features.items()}

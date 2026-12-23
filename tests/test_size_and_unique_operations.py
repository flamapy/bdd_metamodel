"""The operations that count per feature or per size, against the enumerated configurations."""
import itertools
import random
from collections import Counter

import pytest

from flamapy.metamodels.bdd_metamodel.operations.bdd_configurations_with_n_features import (
    get_configs_with_n_features,
)
from flamapy.metamodels.bdd_metamodel.operations.bdd_product_distribution import (
    product_distribution,
)
from flamapy.metamodels.bdd_metamodel.operations.bdd_unique_features import unique_features
from flamapy.metamodels.bdd_metamodel.transformations import FmToBDD
from flamapy.metamodels.configuration_metamodel.models import Configuration
from flamapy.metamodels.fm_metamodel.transformations import UVLReader

NAMES = [f"F{index}" for index in range(7)]


def _model(tmp_path, constraints):
    lines = ["features", "    R", "        optional", *(f"            {name}" for name in NAMES),
             *(["constraints"] if constraints else []),
             *(f"    {constraint}" for constraint in constraints)]
    path = tmp_path / "model.uvl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return FmToBDD(UVLReader(str(path)).transform()).transform()


def _random_constraints(seed):
    rnd = random.Random(seed)
    return [" | ".join(rnd.choice(["", "!"]) + name for name in rnd.sample(NAMES, 2))
            for _ in range(seed % 13)]


def _products(constraints):
    """The selected features of every configuration, by trying all the combinations."""
    products = []
    for values in itertools.product([False, True], repeat=len(NAMES)):
        selected = dict(zip(NAMES, values))
        if all(any(selected[literal.strip("!")] != literal.startswith("!")
                   for literal in constraint.split(" | ")) for constraint in constraints):
            products.append(frozenset({"R", *(name for name in NAMES if selected[name])}))
    return products


CASES = {**{f"random_{seed}": _random_constraints(seed) for seed in range(26)},
         "one_product": NAMES,
         "two_products": NAMES[1:],
         "no_products": ["F0", "!F0"]}


@pytest.mark.parametrize("name", CASES)
def test_against_the_enumerated_configurations(name, tmp_path):
    bdd_model = _model(tmp_path, CASES[name])
    products = _products(CASES[name])

    sizes = Counter(len(product) for product in products)
    assert product_distribution(bdd_model) == [sizes[size] for size in range(len(NAMES) + 2)]
    for size in range(len(NAMES) + 3):
        found = [frozenset(feature for feature, selected in configuration.elements.items()
                           if selected)
                 for configuration in get_configs_with_n_features(bdd_model, size)]
        assert Counter(found) == Counter(product for product in products if len(product) == size)

    def unique(candidates):
        times = Counter(feature for product in candidates for feature in product)
        return {feature for feature, count in times.items() if count == 1}

    assert set(unique_features(bdd_model)) == unique(products)
    configuration = Configuration({"R": True, "F1": True})
    assert set(unique_features(bdd_model, configuration)) == unique(
        [product for product in products if "F1" in product])

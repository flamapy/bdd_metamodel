from math import comb

import pytest

from flamapy.metamodels.bdd_metamodel.operations.bdd_product_distribution import (
    descriptive_statistics,
)


@pytest.mark.parametrize('n_features', [10, 1200])
def test_statistics_of_a_binomial_distribution(n_features: int) -> None:
    """With 1200 optional features the counts, up to 10**359, do not fit in a float."""
    stats = descriptive_statistics([comb(n_features, i) for i in range(n_features + 1)])
    assert stats['Mean'] == stats['Median'] == stats['Mode'] == n_features / 2
    assert stats['Standard deviation'] == pytest.approx((n_features / 4) ** 0.5)
    assert (stats['Min'], stats['Max'], stats['Range']) == (0, n_features, n_features)

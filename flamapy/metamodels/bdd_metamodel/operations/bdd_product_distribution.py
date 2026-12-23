from collections import Counter
from typing import cast, Any

from flamapy.core.models import VariabilityModel
from flamapy.core.operations.descriptor import OperationDescriptor
from flamapy.metamodels.bdd_metamodel.models import BDDModel
from flamapy.metamodels.bdd_metamodel.operations.bdd_traversals import (
    State,
    reachable_states,
    satisfying_edges,
)
from flamapy.metamodels.bdd_metamodel.operations.interfaces import ProductDistribution


class BDDProductDistribution(ProductDistribution):

    facade = OperationDescriptor(
        doc=(
            'Returns the distribution of products by number of activated features. The\n'
            'value at index i is the count of valid configurations that have exactly i\n'
            'features selected.'
        ),
        returns='Union[None, List[int]]',
        name='product_distribution', operation='BDDProductDistribution', default_backend='bdd'
    )
    def __init__(self) -> None:
        self._result: list[int] = []

    def execute(self, model: VariabilityModel) -> "BDDProductDistribution":
        bdd_model = cast(BDDModel, model)
        self._result = product_distribution(bdd_model)
        return self

    def get_result(self) -> list[int]:
        return self._result

    def product_distribution(self) -> list[int]:
        return self.get_result()

    def descriptive_statistics(self) -> dict[str, Any]:
        return descriptive_statistics(self._result)


def product_distribution(bdd_model: BDDModel) -> list[int]:
    """Computes the distribution of the number of activated features per product.

    That is,
        + How many products have 0 features activated?
        + How many products have 1 feature activated?
        + ...
        + How many products have all features activated?

    For detailed information, see the paper:
        Heradio, R., Fernandez-Amoros, D., Mayr-Dorn, C., Egyed, A.:
        Supporting the statistical analysis of variability models.
        In: 41st International Conference on Software Engineering (ICSE), pp. 843-853. 2019.
        DOI: https://doi.org/10.1109/ICSE.2019.00091

    The operation returns a list that stores:
        + In index 0, the number of products with 0 features activated.
        + In index 1, the number of products with 1 feature activated.
        ...
        + In index n, the number of products with n features activated.
    """
    n_vars = len(bdd_model.vars_order)
    if bdd_model.root is None or bdd_model.root == bdd_model.bdd.false:
        return [0] * (n_vars + 1)
    n_products = bdd_model.count_models(bdd_model.root, n_vars)
    n_bytes = n_products.bit_length() // 8 + 1
    packed = _packed_distribution(bdd_model, 8 * n_bytes)
    data = packed.to_bytes(n_bytes * (n_vars + 1), 'little')
    return [int.from_bytes(data[start:start + n_bytes], 'little')
            for start in range(0, len(data), n_bytes)]


def _packed_distribution(bdd_model: BDDModel, width: int) -> int:
    """The distribution as one integer, with the number of products of i features in the i-th
    group of `width` bits.

    Adding two distributions is then one addition, and selecting one more feature one shift. The
    groups never overflow: the solutions below a (node, parity) state on a satisfying path are
    at most as many as those of the whole BDD, and `width` holds that number.
    """
    level = {var: index for index, var in enumerate(bdd_model.vars_order)}
    n_vars = len(level)

    def skip(distribution: int, n_skipped: int) -> int:
        for _ in range(n_skipped):  # each skipped variable can be selected or not
            distribution += distribution << width
        return distribution

    root = bdd_model.root
    top = ~root if root.negated else root
    if top.var is None:
        return skip(1, n_vars)
    states = reachable_states(root, level)
    pending = Counter((child, parity) for state in states
                      for _, child, parity, _ in satisfying_edges(state, level, n_vars))
    below: dict[State, int] = {}
    for state in reversed(states):
        node_level = level[state[0].var]
        distribution = 0
        for sign, child, parity, child_level in satisfying_edges(state, level, n_vars):
            target = (child, parity)
            branch = skip(1 if child is None else below[target], child_level - node_level - 1)
            distribution += branch << width if sign else branch
            pending[target] -= 1
            if child is not None and not pending[target]:
                del below[target]  # these integers are large
        below[state] = distribution
    return skip(below[states[0]], level[top.var])


def descriptive_statistics(prod_dist: list[int]) -> dict[str, Any]:
    """Computes statistics from a frequency distribution in O(N) time."""
    total_elements = sum(prod_dist)
    if total_elements == 0:
        return _get_empty_stats()

    # Fase 1: Limits and LLimits and Central Tendency (First pass)
    central_stats = _compute_central_tendency(prod_dist, total_elements)

    # Phase 2: Dispersion and Deviation (Second pass)
    dispersion_stats = _compute_dispersion(
        prod_dist,
        total_elements,
        central_stats["Mean"],
        central_stats["Median"]
    )

    return {**central_stats, **dispersion_stats}

def _compute_central_tendency(prod_dist: list[int], total: int) -> dict[str, Any]:
    """Calculates min, max, mode, mean and median in one pass."""
    total_sum = 0
    running_total = 0
    min_val, max_val, mode_val = None, None, 0
    max_freq = -1

    # Positions for the median
    m_pos1, m_pos2 = (total + 1) // 2, (total + 2) // 2
    med1, med2 = None, None

    for i, count in enumerate(prod_dist):
        if count <= 0:
            continue

        # Min, Max y Mode
        if min_val is None:
            min_val = i
        max_val = i
        if count > max_freq:
            max_freq, mode_val = count, i

        # Sums for the Mean
        total_sum += i * count

        # Location of Median
        running_total += count
        if med1 is None and running_total >= m_pos1:
            med1 = i
        if med2 is None and running_total >= m_pos2:
            med2 = i

    mean = total_sum / total
    median = (med1 + med2) / 2 if med1 is not None and med2 is not None else 0

    return {
        "Mean": mean,
        "Median": median,
        "Mode": mode_val,
        "Min": min_val,
        "Max": max_val,
        "Range": (max_val - min_val) if min_val is not None and max_val is not None else 0
    }

def _compute_dispersion(prod_dist: list[int],
                        total: int,
                        mean: float,
                        median: float) -> dict[str, Any]:
    """Calculates Variance and MAD in a second pass."""
    variance = 0.0

    # For MAD (Median Absolute Deviation) we need the median of |x_i - median|
    # We build a frequency distribution of the deviations
    abs_deviations_dist: dict[float, int] = {}

    for i, count in enumerate(prod_dist):
        if count > 0:
            # For Standard Deviation (the counts may be too large for a float, their share is not)
            variance += count / total * (i - mean) ** 2

            # For MAD: we group by magnitude of deviation
            dev = abs(i - median)
            abs_deviations_dist[dev] = abs_deviations_dist.get(dev, 0) + count

    std_dev = variance ** 0.5
    mad = _calculate_median_from_dist(abs_deviations_dist, total)

    return {
        "Standard deviation": std_dev,
        "Median absolute deviation": mad
    }

def _calculate_median_from_dist(freq_dist: dict[float, int], total: int) -> float:
    """Helper to find the median from a frequency dictionary."""
    if not freq_dist:
        return 0.0

    sorted_devs = sorted(freq_dist.keys())
    m_pos1, m_pos2 = (total + 1) // 2, (total + 2) // 2
    running_total = 0
    res1, res2 = None, None

    for dev in sorted_devs:
        running_total += freq_dist[dev]
        if res1 is None and running_total >= m_pos1:
            res1 = dev
        if res2 is None and running_total >= m_pos2:
            res2 = dev
        if res1 is not None and res2 is not None:
            break

    return (res1 + res2) / 2 if res1 is not None and res2 is not None else 0.0

def _get_empty_stats() -> dict[str, Any]:
    return {k: (0 if "deviation" in k.lower() or "Mean" in k or "Range" in k else None)
            for k in ["Mean", "Standard deviation", "Median", "Median absolute deviation",
                      "Mode", "Min", "Max", "Range"]}

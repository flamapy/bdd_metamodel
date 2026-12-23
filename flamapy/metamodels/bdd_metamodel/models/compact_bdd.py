"""A read-only copy of a BDD as lists of integers.

Every visit to a node through dd creates a Python object and counts its references, and the
operations visit all the nodes. Reading the BDD once into lists makes them many times faster.
"""
from typing import Any

TRUE = 0
FALSE = 1


class CompactBDD:
    """The BDD of `root` over `variables`, which must be in level order and include its support.

    The states 0 and 1 are the terminals TRUE and FALSE. Each of the others is a node together
    with the parity of the complemented edges on the way to it, so no edge is complemented
    here. Parents come before their children, and `level`, `low` and `high` have the level of
    each state and its two successors. The terminals are one level below the last variable.
    """

    def __init__(self, root: Any, variables: list[str]) -> None:
        self.n_vars = len(variables)
        self.level = [self.n_vars, self.n_vars]
        self.low = [TRUE, FALSE]
        self.high = [TRUE, FALSE]
        top = ~root if root.negated else root
        if top.var is None:
            self.root = FALSE if root.negated else TRUE
        else:
            self.root = 2
            self._read(top, bool(root.negated), {var: i for i, var in enumerate(variables)})

    def _read(self, top: Any, negated: bool, level_of: dict[str, int]) -> None:
        # The nodes, each visited once. An edge is 2 * (index of the node) + (1 if it is
        # complemented), where the terminal is the node 0.
        nodes = [top]
        index = {top: 1}
        levels = [self.n_vars]
        edges: list[tuple[int, int]] = [(0, 0)]
        for node in nodes:
            levels.append(level_of[node.var])
            pair = []
            for edge in (node.low, node.high):
                complemented = edge.negated
                child = ~edge if complemented else edge
                if child.var is None:
                    position = 0
                else:
                    position = index.setdefault(child, len(nodes) + 1)
                    if position > len(nodes):
                        nodes.append(child)
                pair.append(2 * position + (1 if complemented else 0))
            edges.append((pair[0], pair[1]))

        # The states: 2 * (index of the node) + parity, so 0 is TRUE and 1 is FALSE.
        reached = [2 + (1 if negated else 0)]
        seen = {TRUE, FALSE, reached[0]}
        for state in reached:
            for edge in edges[state >> 1]:
                target = edge ^ (state & 1)
                if target not in seen:
                    seen.add(target)
                    reached.append(target)
        reached.sort(key=lambda state: levels[state >> 1])
        number = {TRUE: TRUE, FALSE: FALSE}
        number.update((state, position) for position, state in enumerate(reached, start=2))
        for state in reached:
            low, high = edges[state >> 1]
            self.level.append(levels[state >> 1])
            self.low.append(number[low ^ (state & 1)])
            self.high.append(number[high ^ (state & 1)])

    def possible_values(self) -> tuple[list[bool], list[bool]]:
        """For each variable, whether some model has it true, and whether some has it false."""
        can_true = [False] * self.n_vars
        can_false = [False] * self.n_vars
        if self.root == FALSE:
            return can_true, can_false
        # A variable that an edge skips can take both values. The skipped ones are a range of
        # levels, marked where it starts and where it ends.
        skipped = [0] * (self.n_vars + 1)
        skipped[0] += 1
        skipped[self.level[self.root]] -= 1
        for state in range(2, len(self.level)):
            level = self.level[state]
            for target, possible in ((self.low[state], can_false), (self.high[state], can_true)):
                if target != FALSE:  # every other state has some model below
                    possible[level] = True
                    skipped[level + 1] += 1
                    skipped[self.level[target]] -= 1
        edges_over = 0
        for level in range(self.n_vars):
            edges_over += skipped[level]
            if edges_over:
                can_true[level] = can_false[level] = True
        return can_true, can_false

    def count_models(self) -> tuple[int, list[int]]:
        """The number of models, and how many of them have each variable true (exact)."""
        level, low, high = self.level, self.low, self.high
        n_states = len(level)
        below = [0] * n_states  # models over the variables from the level of the state on
        below[TRUE] = 1
        for state in range(n_states - 1, 1, -1):
            after = level[state] + 1
            below[state] = ((below[low[state]] << (level[low[state]] - after))
                            + (below[high[state]] << (level[high[state]] - after)))
        total = below[self.root] << level[self.root]

        above = [0] * n_states  # assignments of the variables above that lead to the state
        above[self.root] = 1 << level[self.root]
        through = [0] * self.n_vars   # models that go through a node of the variable
        selected = [0] * self.n_vars  # and those of them that have it true
        for state in range(2, n_states):
            after = level[state] + 1
            above[low[state]] += above[state] << (level[low[state]] - after)
            taken = above[state] << (level[high[state]] - after)
            above[high[state]] += taken
            through[after - 1] += above[state] * below[state]
            selected[after - 1] += taken * below[high[state]]
        # The models that skip a variable come in pairs, one for each value.
        return total, [true + (total - visited) // 2
                       for true, visited in zip(selected, through)]

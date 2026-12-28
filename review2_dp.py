"""
DAA Review 2 - Dynamic Programming solver for the existing Tents puzzle.

Place this file in the same folder as main.py.
Run: python review2_dp.py

It reuses main.py's puzzle definition and validator, leaves main.py unchanged,
and compares the original brute-force solver with row-wise memoized DP.
"""
from functools import lru_cache
from time import perf_counter
import main


def dynamic_programming_solve():
    """Return (board_or_None, metrics) using memoized row-wise DP."""
    started = perf_counter()
    size = main.GRID_SIZE
    trees = set(main.TREES)
    candidates = main.candidate_tent_cells()
    tree_list = sorted(trees, key=lambda p: (p.row, p.col))
    tree_index = {tree: i for i, tree in enumerate(tree_list)}
    full_tree_mask = (1 << len(tree_list)) - 1

    # A tree can be adjacent to zero, one, or more tents. We store its
    # adjacency count capped at 2; count 2 means the branch is invalid.
    tree_count_len = len(tree_list)
    initial_tree_counts = (0,) * tree_count_len

    # Candidate bitmasks by row. A bit set at column c means a tent at c.
    candidates_by_row = [[] for _ in range(size)]
    for pos in candidates:
        candidates_by_row[pos.row].append(pos)

    row_options = []
    for row in range(size):
        options = []

        def generate(index, mask, positions):
            if index == len(candidates_by_row[row]):
                if mask.bit_count() == main.ROW_TARGETS[row]:
                    options.append((mask, tuple(positions)))
                return

            # Exclude candidate.
            generate(index + 1, mask, positions)

            pos = candidates_by_row[row][index]
            bit = 1 << pos.col
            # No two tents in a row may touch horizontally.
            if mask & (bit << 1) or mask & (bit >> 1):
                return
            positions.append(pos)
            generate(index + 1, mask | bit, positions)
            positions.pop()

        generate(0, 0, [])
        row_options.append(options)

    stats = {"states": 0, "cache_hits": 0, "transitions": 0, "pruned": 0}

    def add_tree_adjacencies(counts, positions):
        values = list(counts)
        for tent in positions:
            for tree in main.neighbours(tent, diagonal=False):
                if tree in tree_index:
                    idx = tree_index[tree]
                    values[idx] += 1
                    if values[idx] > 1:
                        return None
        return tuple(values)

    @lru_cache(maxsize=None)
    def solve(row, previous_mask, column_counts, tree_counts):
        stats["states"] += 1
        if row == size:
            if (all(column_counts[c] == main.COLUMN_TARGETS[c] for c in range(size))
                    and all(count == 1 for count in tree_counts)):
                return ()
            return None

        for mask, positions in row_options[row]:
            stats["transitions"] += 1

            # Adjacent tents may not touch horizontally, vertically, or diagonally.
            if mask & previous_mask or mask & (previous_mask << 1) or mask & (previous_mask >> 1):
                stats["pruned"] += 1
                continue

            new_cols = list(column_counts)
            valid = True
            for col in range(size):
                if mask & (1 << col):
                    new_cols[col] += 1
                if new_cols[col] > main.COLUMN_TARGETS[col]:
                    valid = False
                    break
            if not valid:
                stats["pruned"] += 1
                continue

            new_tree_counts = add_tree_adjacencies(tree_counts, positions)
            if new_tree_counts is None:
                stats["pruned"] += 1
                continue

            suffix = solve(row + 1, mask, tuple(new_cols), new_tree_counts)
            if suffix is not None:
                return (positions,) + suffix

        return None

    result = solve(0, 0, (0,) * size, initial_tree_counts)
    cache = solve.cache_info()
    stats["cache_hits"] = cache.hits
    elapsed_ms = (perf_counter() - started) * 1000

    metrics = {
        "algorithm": "Row-wise Dynamic Programming (memoization + bitmasks)",
        "solved": result is not None,
        "elapsed_ms": elapsed_ms,
        "states_explored": stats["states"],
        "cache_hits": stats["cache_hits"],
        "transitions": stats["transitions"],
        "branches_pruned": stats["pruned"],
    }
    if result is None:
        return None, metrics

    tents = {pos for row_positions in result for pos in row_positions}
    board = main.board_from_tents(tents)
    # Final independent validation against the original puzzle rules.
    if not main.is_solved(board):
        metrics["solved"] = False
        return None, metrics
    return board, metrics


def benchmark(repeats=7):
    """Benchmark both algorithms; report medians instead of one noisy run."""
    print("=" * 68)
    print("DAA REVIEW 2 — TENTS PUZZLE ALGORITHM COMPARISON")
    print("=" * 68)

    # Warm up and verify each algorithm once.
    old_board, old_metrics = main.brute_force_solve()
    dp_board, dp_metrics = dynamic_programming_solve()

    print("\nCorrectness checks")
    print(f"Brute force solved: {old_board is not None and main.is_solved(old_board)}")
    print(f"Dynamic programming solved: {dp_board is not None and main.is_solved(dp_board)}")

    if old_board is None or not main.is_solved(old_board):
        raise RuntimeError("Baseline solver did not return a valid solution.")
    if dp_board is None or not main.is_solved(dp_board):
        raise RuntimeError("DP solver did not return a valid solution. Do not report results.")

    old_times = []
    dp_times = []
    for _ in range(repeats):
        start = perf_counter()
        board, _ = main.brute_force_solve()
        old_times.append((perf_counter() - start) * 1000)
        if board is None or not main.is_solved(board):
            raise RuntimeError("Brute-force validation failed during benchmark.")

        start = perf_counter()
        board, _ = dynamic_programming_solve()
        dp_times.append((perf_counter() - start) * 1000)
        if board is None or not main.is_solved(board):
            raise RuntimeError("DP validation failed during benchmark.")

    old_times.sort()
    dp_times.sort()
    old_median = old_times[len(old_times) // 2]
    dp_median = dp_times[len(dp_times) // 2]

    # Metrics are from verified representative runs; times use repeated medians.
    _, old_stats = main.brute_force_solve()
    _, dp_stats = dynamic_programming_solve()

    print(f"\nTiming protocol: {repeats} runs per algorithm; median reported.")
    print(f"Brute-force median runtime: {old_median:.4f} ms")
    print(f"DP median runtime:          {dp_median:.4f} ms")
    if dp_median > 0:
        print(f"DP / brute-force ratio:     {dp_median / old_median:.2f}x")
        if dp_median < old_median:
            print(f"Median runtime reduction:   {(1 - dp_median / old_median) * 100:.1f}%")
        elif dp_median > old_median:
            print(f"Median runtime increase:    {(dp_median / old_median - 1) * 100:.1f}%")
        else:
            print("Median runtimes are equal at the reported precision.")

    print("\nAlgorithm work metrics (representative run)")
    print(f"Brute force: states checked={old_stats.states_checked}, "
          f"branches pruned={old_stats.branches_pruned}")
    print(f"DP: states explored={dp_stats['states_explored']}, "
          f"cache hits={dp_stats['cache_hits']}, "
          f"transitions={dp_stats['transitions']}, "
          f"branches pruned={dp_stats['branches_pruned']}")

    print("\nConclusion guidance")
    if dp_median < old_median:
        print("DP was faster on this fixed puzzle in this benchmark.")
    elif dp_median > old_median:
        print("DP was slower on this small fixed puzzle; memoization/state overhead may outweigh saved work.")
    else:
        print("The measured runtimes were effectively tied on this fixed puzzle.")
    print("Do not generalize from one 8x8 puzzle; test multiple puzzle instances for stronger evidence.")


if __name__ == "__main__":
    benchmark()

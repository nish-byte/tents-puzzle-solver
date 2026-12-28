"""Phase 5: interactive Tents puzzle with DAA solver comparisons.

Controls:
    Left click  - place or remove a tent
    Right click - mark or clear a cell as impossible
    R           - reset the board
    S           - run the brute-force solver
    G           - verify the current board with graph matching
    D           - run the divide-and-conquer solver
    Escape      - quit
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from time import perf_counter

import pygame


class CellState(Enum):
    EMPTY = auto()
    TENT = auto()
    BLOCKED = auto()


@dataclass(frozen=True)
class Position:
    row: int
    col: int


GRID_SIZE = 8
CELL_SIZE = 68
MARGIN = 90
BOARD_SIZE = GRID_SIZE * CELL_SIZE
WINDOW_SIZE = (MARGIN * 2 + BOARD_SIZE + 330, MARGIN * 2 + BOARD_SIZE + 125)
SOLVE_BUTTON = pygame.Rect(WINDOW_SIZE[0] - MARGIN - 322, 18, 100, 39)
GRAPH_BUTTON = pygame.Rect(WINDOW_SIZE[0] - MARGIN - 212, 18, 110, 39)
DIVIDE_BUTTON = pygame.Rect(WINDOW_SIZE[0] - MARGIN - 92, 18, 92, 39)

# A fixed starter board gives us a known, testable puzzle while building the UI.
TREES = {
    Position(0, 1),
    Position(0, 5),
    Position(1, 3),
    Position(2, 7),
    Position(3, 0),
    Position(4, 4),
    Position(5, 2),
    Position(6, 6),
}

# The solution stays inside the program and is used only to verify the finished board.
SOLUTION_TENTS = {
    Position(0, 0),
    Position(0, 6),
    Position(1, 2),
    Position(2, 6),
    Position(3, 1),
    Position(4, 3),
    Position(6, 2),
    Position(7, 6),
}
ROW_TARGETS = tuple(sum(tent.row == row for tent in SOLUTION_TENTS) for row in range(GRID_SIZE))
COLUMN_TARGETS = tuple(sum(tent.col == col for tent in SOLUTION_TENTS) for col in range(GRID_SIZE))


@dataclass
class SolverMetrics:
    states_checked: int = 0
    branches_pruned: int = 0
    elapsed_ms: float = 0.0
    solved: bool = False


@dataclass
class GraphMetrics:
    tree_vertices: int
    tent_vertices: int
    edges: int
    matching_size: int
    elapsed_ms: float


@dataclass
class DivideConquerMetrics:
    subproblems: int = 0
    partial_configurations: int = 0
    merge_attempts: int = 0
    elapsed_ms: float = 0.0
    solved: bool = False
    trace: list[str] = field(default_factory=list)


def blank_board() -> list[list[CellState]]:
    return [[CellState.EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]


def in_bounds(position: Position) -> bool:
    return 0 <= position.row < GRID_SIZE and 0 <= position.col < GRID_SIZE


def neighbours(position: Position, diagonal: bool = True) -> list[Position]:
    result: list[Position] = []
    for row_change in (-1, 0, 1):
        for col_change in (-1, 0, 1):
            if row_change == 0 and col_change == 0:
                continue
            if not diagonal and abs(row_change) + abs(col_change) != 1:
                continue
            candidate = Position(position.row + row_change, position.col + col_change)
            if in_bounds(candidate):
                result.append(candidate)
    return result


def cell_from_mouse(mouse_position: tuple[int, int]) -> Position | None:
    x, y = mouse_position
    x -= MARGIN
    y -= MARGIN
    if not (0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE):
        return None
    return Position(y // CELL_SIZE, x // CELL_SIZE)


def tent_is_invalid(board: list[list[CellState]], position: Position) -> bool:
    """A tent needs an orthogonally adjacent tree and no adjacent tent."""
    has_tree = any(neighbour in TREES for neighbour in neighbours(position, diagonal=False))
    has_adjacent_tent = any(
        board[neighbour.row][neighbour.col] == CellState.TENT
        for neighbour in neighbours(position, diagonal=True)
    )
    return not has_tree or has_adjacent_tent


def tents_on_board(board: list[list[CellState]]) -> set[Position]:
    return {
        Position(row, col)
        for row in range(GRID_SIZE)
        for col in range(GRID_SIZE)
        if board[row][col] == CellState.TENT
    }


def row_tent_count(board: list[list[CellState]], row: int) -> int:
    return sum(cell == CellState.TENT for cell in board[row])


def column_tent_count(board: list[list[CellState]], col: int) -> int:
    return sum(board[row][col] == CellState.TENT for row in range(GRID_SIZE))


def is_solved(board: list[list[CellState]]) -> bool:
    tents = tents_on_board(board)
    if len(tents) != len(TREES):
        return False
    if any(tent_is_invalid(board, tent) for tent in tents):
        return False
    if any(row_tent_count(board, row) != ROW_TARGETS[row] for row in range(GRID_SIZE)):
        return False
    if any(column_tent_count(board, col) != COLUMN_TARGETS[col] for col in range(GRID_SIZE)):
        return False
    return all(
        sum(neighbour in tents for neighbour in neighbours(tree, diagonal=False)) == 1
        for tree in TREES
    )


def candidate_tent_cells() -> list[Position]:
    """Return every non-tree square that could possibly hold a tent."""
    return [
        Position(row, col)
        for row in range(GRID_SIZE)
        for col in range(GRID_SIZE)
        if Position(row, col) not in TREES
        and any(neighbour in TREES for neighbour in neighbours(Position(row, col), diagonal=False))
    ]


def board_from_tents(tents: set[Position]) -> list[list[CellState]]:
    board = blank_board()
    for tent in tents:
        board[tent.row][tent.col] = CellState.TENT
    return board


def brute_force_solve() -> tuple[list[list[CellState]] | None, SolverMetrics]:
    """Try candidate tent subsets, pruning only clearly impossible branches.

    This is deliberately retained as the baseline DAA strategy. Later phases
    will compare it with graph-based and divide-and-conquer strategies.
    """
    candidates = candidate_tent_cells()
    metrics = SolverMetrics()
    started = perf_counter()

    def search(index: int, chosen: set[Position], row_counts: list[int], col_counts: list[int]) -> set[Position] | None:
        remaining = len(candidates) - index
        tents_needed = len(TREES) - len(chosen)
        if tents_needed < 0 or tents_needed > remaining:
            metrics.branches_pruned += 1
            return None
        if len(chosen) == len(TREES):
            metrics.states_checked += 1
            trial_board = board_from_tents(chosen)
            return set(chosen) if is_solved(trial_board) else None
        if index == len(candidates):
            metrics.branches_pruned += 1
            return None

        candidate = candidates[index]
        if row_counts[candidate.row] < ROW_TARGETS[candidate.row] and col_counts[candidate.col] < COLUMN_TARGETS[candidate.col]:
            if all(abs(candidate.row - tent.row) > 1 or abs(candidate.col - tent.col) > 1 for tent in chosen):
                chosen.add(candidate)
                row_counts[candidate.row] += 1
                col_counts[candidate.col] += 1
                found = search(index + 1, chosen, row_counts, col_counts)
                if found is not None:
                    return found
                chosen.remove(candidate)
                row_counts[candidate.row] -= 1
                col_counts[candidate.col] -= 1
            else:
                metrics.branches_pruned += 1
        else:
            metrics.branches_pruned += 1

        return search(index + 1, chosen, row_counts, col_counts)

    solution = search(0, set(), [0] * GRID_SIZE, [0] * GRID_SIZE)
    metrics.elapsed_ms = (perf_counter() - started) * 1000
    metrics.solved = solution is not None
    return (board_from_tents(solution) if solution else None), metrics


def tents_do_not_touch(tents: set[Position]) -> bool:
    return all(
        neighbour not in tents
        for tent in tents
        for neighbour in neighbours(tent, diagonal=True)
    )


def divide_and_conquer_solve() -> tuple[list[list[CellState]] | None, DivideConquerMetrics]:
    """Split the board by rows, solve each sub-board recursively, then merge.

    Leaf subproblems enumerate only their own row candidates. Each recursive
    merge rejects adjacent tents and column-count overflows before reaching the
    full-board validation step.
    """
    metrics = DivideConquerMetrics()
    candidates = candidate_tent_cells()
    started = perf_counter()

    def leaf_configurations(row_start: int, row_end: int) -> list[set[Position]]:
        local_candidates = [candidate for candidate in candidates if row_start <= candidate.row < row_end]
        configurations: list[set[Position]] = []

        def choose(index: int, chosen: set[Position], row_counts: list[int]) -> None:
            if index == len(local_candidates):
                if all(row_counts[row] == ROW_TARGETS[row] for row in range(row_start, row_end)):
                    configurations.append(set(chosen))
                    metrics.partial_configurations += 1
                return

            candidate = local_candidates[index]
            if row_counts[candidate.row] < ROW_TARGETS[candidate.row] and all(
                abs(candidate.row - tent.row) > 1 or abs(candidate.col - tent.col) > 1
                for tent in chosen
            ):
                chosen.add(candidate)
                row_counts[candidate.row] += 1
                choose(index + 1, chosen, row_counts)
                row_counts[candidate.row] -= 1
                chosen.remove(candidate)
            choose(index + 1, chosen, row_counts)

        choose(0, set(), [0] * GRID_SIZE)
        return configurations

    def solve_rows(row_start: int, row_end: int) -> list[set[Position]]:
        metrics.subproblems += 1
        if row_end - row_start <= 2:
            configurations = leaf_configurations(row_start, row_end)
            metrics.trace.append(
                f"Leaf rows {row_start + 1}-{row_end}: {len(configurations)} partial board(s)"
            )
            return configurations

        middle = (row_start + row_end) // 2
        metrics.trace.append(
            f"Split rows {row_start + 1}-{row_end} → {row_start + 1}-{middle} and {middle + 1}-{row_end}"
        )
        upper_solutions = solve_rows(row_start, middle)
        lower_solutions = solve_rows(middle, row_end)
        merged_solutions: list[set[Position]] = []
        for upper in upper_solutions:
            for lower in lower_solutions:
                metrics.merge_attempts += 1
                combined = upper | lower
                column_counts = [sum(tent.col == col for tent in combined) for col in range(GRID_SIZE)]
                if tents_do_not_touch(combined) and all(
                    column_counts[col] <= COLUMN_TARGETS[col] for col in range(GRID_SIZE)
                ):
                    merged_solutions.append(combined)
        metrics.trace.append(
            f"Merge rows {row_start + 1}-{middle} + {middle + 1}-{row_end}: {len(merged_solutions)} kept"
        )
        return merged_solutions

    for candidate_solution in solve_rows(0, GRID_SIZE):
        trial_board = board_from_tents(candidate_solution)
        if is_solved(trial_board):
            metrics.solved = True
            metrics.elapsed_ms = (perf_counter() - started) * 1000
            return trial_board, metrics

    metrics.elapsed_ms = (perf_counter() - started) * 1000
    return None, metrics


def build_tree_tent_graph(tents: set[Position]) -> dict[Position, list[Position]]:
    """Build the bipartite graph: tree vertices -> adjacent tent vertices."""
    return {
        tree: sorted(
            (tent for tent in tents if tent in neighbours(tree, diagonal=False)),
            key=lambda position: (position.row, position.col),
        )
        for tree in TREES
    }


def maximum_bipartite_matching(graph: dict[Position, list[Position]]) -> int:
    """Use DFS augmenting paths to find the maximum tree-to-tent matching."""
    tent_match: dict[Position, Position] = {}

    def augment(tree: Position, visited: set[Position]) -> bool:
        for tent in graph[tree]:
            if tent in visited:
                continue
            visited.add(tent)
            if tent not in tent_match or augment(tent_match[tent], visited):
                tent_match[tent] = tree
                return True
        return False

    return sum(augment(tree, set()) for tree in sorted(TREES, key=lambda pos: (pos.row, pos.col)))


def graph_check(board: list[list[CellState]]) -> GraphMetrics:
    started = perf_counter()
    tents = tents_on_board(board)
    graph = build_tree_tent_graph(tents)
    matching_size = maximum_bipartite_matching(graph)
    return GraphMetrics(
        tree_vertices=len(TREES),
        tent_vertices=len(tents),
        edges=sum(len(adjacent_tents) for adjacent_tents in graph.values()),
        matching_size=matching_size,
        elapsed_ms=(perf_counter() - started) * 1000,
    )


def draw_divide_guides(surface: pygame.Surface) -> None:
    """Show the recursive 2-row leaf boundaries on the board."""
    for boundary_row in (2, 4, 6):
        y = MARGIN + boundary_row * CELL_SIZE
        pygame.draw.line(surface, "#7B1FA2", (MARGIN, y), (MARGIN + BOARD_SIZE, y), 3)


def draw_divide_trace_panel(
    surface: pygame.Surface,
    title_font: pygame.font.Font,
    body_font: pygame.font.Font,
    metrics: DivideConquerMetrics | None,
) -> None:
    panel = pygame.Rect(MARGIN * 2 + BOARD_SIZE + 12, MARGIN, 302, BOARD_SIZE)
    pygame.draw.rect(surface, "#F7F0FA", panel, border_radius=8)
    pygame.draw.rect(surface, "#7B1FA2", panel, 2, border_radius=8)
    surface.blit(title_font.render("D&C Trace", True, "#4A148C"), (panel.left + 14, panel.top + 14))

    if metrics is None:
        lines = [
            "Press D or click D&C.",
            "The algorithm will split the grid", 
            "into smaller row subproblems,", 
            "solve leaf regions, and merge", 
            "only compatible partial boards.",
        ]
    else:
        lines = ["Purple board lines = subproblem boundaries.", ""] + metrics.trace

    y = panel.top + 55
    for line in lines[:15]:
        rendered = body_font.render(line, True, "#37474F")
        surface.blit(rendered, (panel.left + 14, y))
        y += 28


def draw_tree(surface: pygame.Surface, rect: pygame.Rect) -> None:
    trunk = pygame.Rect(rect.centerx - 5, rect.centery, 10, 20)
    pygame.draw.rect(surface, "#704214", trunk, border_radius=2)
    pygame.draw.circle(surface, "#2E7D32", (rect.centerx, rect.centery - 9), 18)
    pygame.draw.circle(surface, "#388E3C", (rect.centerx - 11, rect.centery + 1), 13)
    pygame.draw.circle(surface, "#43A047", (rect.centerx + 11, rect.centery + 1), 13)


def draw_tent(surface: pygame.Surface, rect: pygame.Rect, invalid: bool) -> None:
    colour = "#D84315" if invalid else "#E67E22"
    points = [(rect.centerx, rect.top + 13), (rect.left + 14, rect.bottom - 13), (rect.right - 14, rect.bottom - 13)]
    pygame.draw.polygon(surface, colour, points)
    pygame.draw.line(surface, "#6D2F00", points[1], points[2], 3)


def draw_button(surface: pygame.Surface, font: pygame.font.Font, rect: pygame.Rect, label_text: str) -> None:
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    colour = "#1565C0" if hovered else "#1976D2"
    pygame.draw.rect(surface, colour, rect, border_radius=7)
    pygame.draw.rect(surface, "#0D47A1", rect, 2, border_radius=7)
    label = font.render(label_text, True, "#FFFFFF")
    surface.blit(label, label.get_rect(center=rect.center))


def draw_board(surface: pygame.Surface, board: list[list[CellState]], font: pygame.font.Font) -> int:
    invalid_tents = 0
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            position = Position(row, col)
            rect = pygame.Rect(MARGIN + col * CELL_SIZE, MARGIN + row * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(surface, "#F4E4BC", rect)
            pygame.draw.rect(surface, "#8D6E63", rect, 1)

            state = board[row][col]
            if state == CellState.BLOCKED:
                pygame.draw.circle(surface, "#7F8C8D", rect.center, 4)
            elif state == CellState.TENT:
                invalid = tent_is_invalid(board, position)
                invalid_tents += invalid
                draw_tent(surface, rect, invalid)

            if position in TREES:
                draw_tree(surface, rect)

    for index in range(GRID_SIZE):
        row_count = row_tent_count(board, index)
        col_count = column_tent_count(board, index)
        row_colour = "#B71C1C" if row_count > ROW_TARGETS[index] else "#4E342E"
        col_colour = "#B71C1C" if col_count > COLUMN_TARGETS[index] else "#4E342E"
        row_label = font.render(f"{row_count}/{ROW_TARGETS[index]}", True, row_colour)
        col_label = font.render(f"{col_count}/{COLUMN_TARGETS[index]}", True, col_colour)
        surface.blit(row_label, (MARGIN - 62, MARGIN + index * CELL_SIZE + 24))
        surface.blit(col_label, (MARGIN + index * CELL_SIZE + 16, MARGIN - 31))
    return invalid_tents


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Tents Solver — Phase 5")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont("arial", 27, bold=True)
    body_font = pygame.font.SysFont("arial", 18)
    board = blank_board()
    last_metrics: SolverMetrics | None = None
    last_graph_metrics: GraphMetrics | None = None
    last_divide_metrics: DivideConquerMetrics | None = None
    running = True

    def run_solver() -> None:
        nonlocal board, last_metrics, last_graph_metrics, last_divide_metrics
        solved_board, last_metrics = brute_force_solve()
        if solved_board is not None:
            board = solved_board
            last_graph_metrics = graph_check(board)
        last_divide_metrics = None

    def run_divide_and_conquer_solver() -> None:
        nonlocal board, last_divide_metrics, last_graph_metrics, last_metrics
        solved_board, last_divide_metrics = divide_and_conquer_solve()
        if solved_board is not None:
            board = solved_board
            last_graph_metrics = graph_check(board)
        last_metrics = None

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    board = blank_board()
                    last_metrics = None
                    last_graph_metrics = None
                    last_divide_metrics = None
                elif event.key == pygame.K_s:
                    solved_board, last_metrics = brute_force_solve()
                    if solved_board is not None:
                        board = solved_board
                        last_graph_metrics = graph_check(board)
                    last_divide_metrics = None
                elif event.key == pygame.K_g:
                    last_graph_metrics = graph_check(board)
                elif event.key == pygame.K_d:
                    run_divide_and_conquer_solver()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1 and SOLVE_BUTTON.collidepoint(event.pos):
                    run_solver()
                    continue
                if event.button == 1 and GRAPH_BUTTON.collidepoint(event.pos):
                    last_graph_metrics = graph_check(board)
                    continue
                if event.button == 1 and DIVIDE_BUTTON.collidepoint(event.pos):
                    run_divide_and_conquer_solver()
                    continue
                position = cell_from_mouse(event.pos)
                if position is not None and position not in TREES:
                    current = board[position.row][position.col]
                    if event.button == 1:
                        board[position.row][position.col] = (
                            CellState.EMPTY if current == CellState.TENT else CellState.TENT
                        )
                    elif event.button == 3:
                        board[position.row][position.col] = (
                            CellState.EMPTY if current == CellState.BLOCKED else CellState.BLOCKED
                        )

        screen.fill("#FFF8E7")
        title = title_font.render("Tents Solver — Phase 5", True, "#263238")
        screen.blit(title, (MARGIN, 23))
        draw_button(screen, body_font, SOLVE_BUTTON, "SOLVE  (S)")
        draw_button(screen, body_font, GRAPH_BUTTON, "GRAPH  (G)")
        draw_button(screen, body_font, DIVIDE_BUTTON, "D&C  (D)")
        invalid_tents = draw_board(screen, board, body_font)
        tent_count = sum(cell == CellState.TENT for row in board for cell in row)
        if is_solved(board):
            status = "Puzzle solved! Every tree has its tent. Press R to play again."
            status_colour = "#1B5E20"
        else:
            status = f"Tents placed: {tent_count}/{len(TREES)}    Invalid tents: {invalid_tents}"
            status_colour = "#B71C1C" if invalid_tents else "#2E7D32"
        controls = "Left-click: tent   Right-click: mark empty   R: reset   S: brute force   D: divide & conquer"
        screen.blit(body_font.render(status, True, status_colour), (MARGIN, MARGIN + BOARD_SIZE + 18))
        screen.blit(body_font.render(controls, True, "#455A64"), (MARGIN, MARGIN + BOARD_SIZE + 43))
        if last_metrics is not None:
            metrics_text = (
                f"Brute force: {last_metrics.states_checked} complete states checked, "
                f"{last_metrics.branches_pruned} branches pruned, {last_metrics.elapsed_ms:.2f} ms"
            )
            metrics_box = pygame.Rect(MARGIN - 8, MARGIN + BOARD_SIZE + 63, BOARD_SIZE + 16, 26)
            pygame.draw.rect(screen, "#E3F2FD", metrics_box, border_radius=4)
            screen.blit(body_font.render(metrics_text, True, "#0D47A1"), (MARGIN, MARGIN + BOARD_SIZE + 67))
        if last_graph_metrics is not None:
            matched = last_graph_metrics.matching_size
            graph_status = "VALID" if matched == len(TREES) else "NOT COMPLETE"
            graph_text = (
                f"Graph check: {last_graph_metrics.tree_vertices} trees, {last_graph_metrics.tent_vertices} tents, "
                f"{last_graph_metrics.edges} edges, matching {matched}/{len(TREES)} — {graph_status}"
            )
            graph_box = pygame.Rect(MARGIN - 8, MARGIN + BOARD_SIZE + 89, BOARD_SIZE + 16, 0)
            # Draw only if the bottom line fits in the current compact window.
            if graph_box.top + 24 <= WINDOW_SIZE[1]:
                graph_box.height = 24
                graph_colour = "#E8F5E9" if matched == len(TREES) else "#FFF3E0"
                pygame.draw.rect(screen, graph_colour, graph_box, border_radius=4)
                screen.blit(body_font.render(graph_text, True, "#1B5E20" if matched == len(TREES) else "#E65100"), (MARGIN, MARGIN + BOARD_SIZE + 93))
        if last_divide_metrics is not None:
            divide_text = (
                f"Divide & conquer: {last_divide_metrics.subproblems} subproblems, "
                f"{last_divide_metrics.partial_configurations} leaf configurations, "
                f"{last_divide_metrics.merge_attempts} merges, {last_divide_metrics.elapsed_ms:.2f} ms"
            )
            divide_box = pygame.Rect(MARGIN - 8, MARGIN + BOARD_SIZE + 115, BOARD_SIZE + 16, 24)
            pygame.draw.rect(screen, "#F3E5F5", divide_box, border_radius=4)
            screen.blit(body_font.render(divide_text, True, "#4A148C"), (MARGIN, MARGIN + BOARD_SIZE + 119))
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()

"""
Review 2 playable Tents game.
Keep this file beside main.py and review2_dp.py.
Run: python main_review2.py

Controls:
  Left click  : toggle a tent on an empty cell
  Right click : toggle a blocked mark
  S           : solve with Brute Force (Review 1)
  D           : solve with Divide and Conquer (Review 1)
  P           : solve with Dynamic Programming (Review 2)
  G           : check current board with graph matching
  R           : reset board
  Esc         : quit
"""
from time import perf_counter
import pygame
import main as base
import review2_dp


def main():
    pygame.init()
    screen = pygame.display.set_mode(base.WINDOW_SIZE)
    pygame.display.set_caption("Tents Puzzle — DAA Review 2")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont("arial", 27, bold=True)
    body_font = pygame.font.SysFont("arial", 18)
    small_font = pygame.font.SysFont("arial", 15)

    board = base.blank_board()
    status = "Play the puzzle or press P to solve using Dynamic Programming."
    last_algorithm = "None yet"
    last_runtime = None
    last_metrics = None
    last_graph_metrics = None

    # Use the original UI's buttons, adding DP beside the existing controls.
    buttons = {
        "S": pygame.Rect(base.WINDOW_SIZE[0] - base.MARGIN - 430, 18, 92, 39),
        "P": pygame.Rect(base.WINDOW_SIZE[0] - base.MARGIN - 328, 18, 92, 39),
        "G": pygame.Rect(base.WINDOW_SIZE[0] - base.MARGIN - 226, 18, 92, 39),
        "D": pygame.Rect(base.WINDOW_SIZE[0] - base.MARGIN - 124, 18, 92, 39),
    }
    labels = {"S": "Brute force", "P": "DP solve", "G": "Graph check", "D": "D&C solve"}

    def show_result(name, result_board, metrics, elapsed):
        nonlocal board, status, last_algorithm, last_runtime, last_metrics, last_graph_metrics
        last_algorithm = name
        last_runtime = elapsed
        last_metrics = metrics
        if result_board is not None and base.is_solved(result_board):
            board = result_board
            status = f"{name}: valid solution found."
            try:
                last_graph_metrics = base.graph_check(board)
            except Exception:
                last_graph_metrics = None
        else:
            status = f"{name}: no valid solution returned."
            last_graph_metrics = None

    def run_solver(key):
        nonlocal status, last_algorithm, last_runtime, last_metrics, last_graph_metrics
        started = perf_counter()
        try:
            if key == "S":
                solved_board, metrics = base.brute_force_solve()
                name = "Brute Force"
            elif key == "D":
                solved_board, metrics = base.divide_and_conquer_solve()
                name = "Divide & Conquer"
            elif key == "P":
                solved_board, metrics = review2_dp.dynamic_programming_solve()
                name = "Dynamic Programming"
            elif key == "G":
                metrics = base.graph_check(board)
                last_graph_metrics = metrics
                last_algorithm = "Graph matching check"
                last_runtime = (perf_counter() - started) * 1000
                last_metrics = metrics
                # Existing graph check reports whether current board is complete/valid.
                status = "Graph check completed; see details on the right."
                return
            else:
                return
            elapsed = (perf_counter() - started) * 1000
            show_result(name, solved_board, metrics, elapsed)
        except Exception as exc:
            status = f"{labels.get(key, key)} failed: {type(exc).__name__}: {exc}"
            last_algorithm = labels.get(key, key)
            last_runtime = None
            last_metrics = None

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    board = base.blank_board()
                    status = "Board reset."
                    last_algorithm = "None yet"
                    last_runtime = None
                    last_metrics = None
                    last_graph_metrics = None
                elif event.key in (pygame.K_s, pygame.K_d, pygame.K_p, pygame.K_g):
                    run_solver(pygame.key.name(event.key).upper())
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                key_hit = next((k for k, rect in buttons.items() if rect.collidepoint(event.pos)), None)
                if key_hit:
                    run_solver(key_hit)
                    continue
                col = (mx - base.MARGIN) // base.CELL_SIZE
                row = (my - base.MARGIN) // base.CELL_SIZE
                if 0 <= row < base.GRID_SIZE and 0 <= col < base.GRID_SIZE:
                    pos = base.Position(row, col)
                    if pos not in base.TREES:
                        if event.button == 1:
                            board[row][col] = (
                                base.CellState.EMPTY if board[row][col] == base.CellState.TENT
                                else base.CellState.TENT
                            )
                            status = "Board edited. Press G to check it."
                        elif event.button == 3:
                            board[row][col] = (
                                base.CellState.EMPTY if board[row][col] == base.CellState.BLOCKED
                                else base.CellState.BLOCKED
                            )
                            status = "Cell marked/cleared. Press G to check it."

        screen.fill("#FAF7F0")
        pygame.draw.rect(screen, "#FFFDF8", pygame.Rect(14, 10, base.WINDOW_SIZE[0] - 28, 52), border_radius=10)
        title = title_font.render("Tents Puzzle — DAA Review 2", True, "#263238")
        screen.blit(title, (base.MARGIN, 22))

        for key, rect in buttons.items():
            base.draw_button(screen, body_font, rect, labels[key])

        invalid = base.draw_board(screen, board, body_font)

        panel_x = base.MARGIN * 2 + base.BOARD_SIZE + 20
        panel = pygame.Rect(panel_x, 82, 290, base.WINDOW_SIZE[1] - 105)
        pygame.draw.rect(screen, "#FFFFFF", panel, border_radius=10)
        pygame.draw.rect(screen, "#D7CCC8", panel, 1, border_radius=10)

        def draw_wrapped(text, x, y, max_chars=29, color="#37474F", line_gap=22):
            words = str(text).split()
            lines, line = [], ""
            for word in words:
                test = (line + " " + word).strip()
                if len(test) > max_chars:
                    lines.append(line)
                    line = word
                else:
                    line = test
            if line:
                lines.append(line)
            for line_text in lines:
                screen.blit(small_font.render(line_text, True, color), (x, y))
                y += line_gap
            return y

        y = 100
        screen.blit(body_font.render("Algorithm status", True, "#263238"), (panel_x + 14, y))
        y += 34
        y = draw_wrapped(status, panel_x + 14, y, 31, "#1B5E20" if "valid solution" in status else "#37474F")
        y += 12
        screen.blit(body_font.render("Last algorithm", True, "#263238"), (panel_x + 14, y))
        y += 27
        y = draw_wrapped(last_algorithm, panel_x + 14, y, 31)
        if last_runtime is not None:
            y = draw_wrapped(f"UI-call runtime: {last_runtime:.4f} ms", panel_x + 14, y + 3, 31)
        y += 10
        screen.blit(body_font.render("Metrics", True, "#263238"), (panel_x + 14, y))
        y += 27
        if isinstance(last_metrics, dict):
            for key, value in last_metrics.items():
                y = draw_wrapped(f"{key}: {value}", panel_x + 14, y, 31)
                if y > panel.bottom - 60:
                    break
        elif last_metrics is not None:
            for attr in ("nodes_visited", "branches_pruned", "states_checked", "elapsed_ms"):
                if hasattr(last_metrics, attr):
                    y = draw_wrapped(f"{attr}: {getattr(last_metrics, attr)}", panel_x + 14, y, 31)
        y += 8
        y = draw_wrapped(f"Invalid tents shown: {invalid}", panel_x + 14, y, 31)
        draw_wrapped("Left click: tent | Right click: block | R: reset | Esc: quit",
                     base.MARGIN, base.WINDOW_SIZE[1] - 24, 65, "#5D4037", 18)

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()

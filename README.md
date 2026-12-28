# Tents Puzzle Solver — Algorithm Design and Analysis

An interactive Python implementation of the Tents and Trees puzzle, exploring recursive search, divide and conquer, bipartite graph matching and memoized dynamic programming.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![Pygame](https://img.shields.io/badge/Pygame-2.6.1-green)
![Algorithms](https://img.shields.io/badge/Algorithms-DAA-orange)

## Overview

This academic project demonstrates multiple algorithmic approaches to solving and validating an 8x8 constraint-based Tents puzzle.

The project includes an interactive graphical interface, automated solvers, constraint validation, execution metrics and comparative benchmarking.

## Puzzle Rules

The implemented puzzle requires:

- Tents to occupy non-tree cells.
- Each tent to have an orthogonally adjacent tree.
- Tents not to touch horizontally, vertically or diagonally.
- Row and column tent counts to match their specified targets.
- Each tree to have exactly one adjacent tent under the implemented validator.
- The total number of tents to equal the number of trees.

## Algorithm Implementations

### 1. Brute Force with Pruning

The baseline solver recursively explores candidate tent subsets.

Branches are pruned when:

- Insufficient candidate cells remain.
- Row or column targets would be exceeded.
- A newly placed tent would touch an existing tent.

Completed candidate boards are checked using the original puzzle validator.

### 2. Divide and Conquer

The board is recursively partitioned into row regions.

- Leaf regions contain at most two rows.
- Valid partial configurations are enumerated.
- Adjacent regions are merged recursively.
- Incompatible configurations are rejected.
- Completed boards undergo final constraint validation.

The interface displays partition boundaries and a recursive execution trace.

### 3. Bipartite Graph Matching

Trees and tents are represented as two vertex sets in a bipartite graph.

Edges represent orthogonal adjacency.

Maximum bipartite matching is computed using depth-first augmenting paths.

This component provides matching diagnostics rather than acting as an independent puzzle solver.

### 4. Dynamic Programming

The Review 2 solver uses row-wise dynamic programming with memoization and bitmasks.

Each DP state contains:

- Current row index.
- Previous row tent bitmask.
- Accumulated column counts.
- Tree adjacency counts.

Valid row configurations are generated in advance.

Transitions reject horizontal, vertical and diagonal tent conflicts, column target overflows and invalid tree adjacency counts.

Python's functools.lru_cache stores previously evaluated states.

The resulting board is checked using the original puzzle validator.

## Complexity Analysis

Let C denote the number of candidate tent cells.

| Approach | Complexity characteristics |
|---|---|
| Brute force | Up to 2^C candidate subsets before pruning, with additional validation costs |
| Divide and conquer | Potentially exponential partial configuration enumeration and merging |
| Bipartite matching | O(VE) for DFS-based augmenting paths, excluding graph construction |
| Dynamic programming | Depends on the number of reachable states and valid row configurations |

Memoization avoids repeated evaluation of identical states but does not guarantee polynomial-time complexity or faster execution on every puzzle.

## Benchmarking

The included benchmark compares brute force and dynamic programming.

The benchmarking protocol:

- Warm-up runs.
- Correctness verification before measurement.
- Seven timed runs per algorithm by default.
- Median runtime reporting.
- Validation of every measured solution.

Recorded metrics include:

- Execution time.
- States checked or explored.
- Pruned branches.
- DP cache hits.
- DP transitions.
- Divide-and-conquer subproblems and merge attempts.

Run the benchmark locally to obtain machine-specific results.

## Project Structure

    tents-puzzle-solver/
    ├── main.py
    ├── main_review2.py
    ├── review2_dp.py
    ├── requirements.txt
    ├── .gitignore
    └── README.md

- main.py: Original puzzle, graphical interface, brute-force solver, divide-and-conquer solver and graph matching.
- main_review2.py: Interactive Review 2 interface integrating all solver approaches.
- review2_dp.py: Memoized dynamic programming solver and benchmarking.
- requirements.txt: External Python dependency.

## Installation

Development environment:

- Python 3.12.2
- Pygame 2.6.1

```bash
git clone https://github.com/nish-byte/tents-puzzle-solver.git
cd tents-puzzle-solver
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

Launch the original implementation:

```bash
python main.py
```

Launch the Review 2 implementation:

```bash
python main_review2.py
```

Run the algorithm benchmark:

```bash
python review2_dp.py
```

## Review 2 Controls

| Control | Action |
|---|---|
| Left click | Toggle tent |
| Right click | Toggle blocked cell |
| S | Brute-force solver |
| D | Divide-and-conquer solver |
| P | Dynamic programming solver |
| G | Graph matching check |
| R | Reset board |
| Esc | Exit |

## Technology Stack

- Python
- Pygame
- Dataclasses
- Enumerations
- Recursion
- Graph algorithms
- Bitmask operations
- Memoization
- Performance benchmarking

## Limitations

- The implementation uses a fixed 8x8 puzzle.
- Performance on arbitrary puzzle sizes has not been established.
- Dynamic programming is not guaranteed to outperform brute force on small instances.
- Different algorithms report different categories of work metrics.
- The implemented tree adjacency rule is stricter than puzzle variants that only require a valid one-to-one matching.
- A fresh installation has not been independently verified.

## Project Status

Preserved academic implementation for the Design and Analysis of Algorithms course.

## Recorded Benchmark Results

Measured on a MacBook Air M3 using Python 3.12.2
and Pygame 2.6.1.

### Median Runtime (7 Runs)

| Algorithm | Median Runtime | Valid Solution |
|---|---:|---|
| Brute Force | 0.3396 ms | Yes |
| Dynamic Programming | 0.3545 ms | Yes |

Dynamic programming was approximately 4.4% slower
on this particular fixed puzzle.

### Individual Solver Test

| Algorithm | Runtime | Valid Solution |
|---|---:|---|
| Brute Force | 0.1741 ms | Yes |
| Divide and Conquer | 1.8138 ms | Yes |
| Dynamic Programming | 0.3064 ms | Yes |

### Algorithm Work Metrics

| Algorithm | Metric | Value |
|---|---|---:|
| Brute Force | States checked | 1 |
| Brute Force | Branches pruned | 213 |
| Divide and Conquer | Subproblems | 7 |
| Divide and Conquer | Partial configurations | 25 |
| Divide and Conquer | Merge attempts | 91 |
| Dynamic Programming | States explored | 13 |
| Dynamic Programming | Cache hits | 0 |
| Dynamic Programming | Transitions | 36 |
| Dynamic Programming | Branches pruned | 24 |

### Observations

All three solvers produced valid solutions according
to the implemented puzzle validator.

The pruned brute-force solver performed well on this
small instance. Dynamic programming recorded zero
cache hits, suggesting that memoization provided no
reuse benefit during the measured execution.

These measurements are machine-specific and limited
to a single fixed 8x8 puzzle. They do not establish
general performance rankings or statistical significance.
Algorithm work metrics are not directly comparable
because they measure different operations.

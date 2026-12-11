"""Compare inverted-index construction and lookup with a linear scan."""

import argparse
from timeit import repeat

from index import SetlistIndex
from models import Concert


QUERY = "Rare song"


def milliseconds_per_call(operation, runs: int) -> float:
    """Report the best of three batches as milliseconds per call."""
    return min(repeat(operation, number=runs, repeat=3)) * 1000 / runs


def benchmark(size: int) -> None:
    """Time membership lookups against the same deterministic concert sample."""
    common_titles = [f"Song {number}" for number in range(15)]
    concerts = [
        Concert(
            str(number), "Fixture Artist", "02-12-2026", "Fixture Venue",
            common_titles + ([QUERY] if number % 100 == 0 else []),
        )
        for number in range(size)
    ]
    index = SetlistIndex(concerts)
    expected = {str(number) for number in range(0, size, 100)}
    if index.search_indexed(QUERY) != expected or index.search_linear(QUERY) != expected:
        raise RuntimeError("Indexed and linear results must match the known concert IDs.")

    build_ms = milliseconds_per_call(lambda: SetlistIndex(concerts), 20)
    index_ms = milliseconds_per_call(lambda: index.search_indexed(QUERY), 100)
    scan_ms = milliseconds_per_call(lambda: index.search_linear(QUERY), 100)
    print(f"{size:>8,} {len(expected):>8,} {build_ms:>13.4f} {index_ms:>13.4f} {scan_ms:>13.4f}")


def main() -> None:
    """Run the benchmark for each requested sample size."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[100, 1000])
    sizes = parser.parse_args().sizes
    if any(size < 1 for size in sizes):
        parser.error("Each sample size must be positive.")

    print("Concerts  Matches      Build ms     Lookup ms       Scan ms")
    for size in sizes:
        benchmark(size)


if __name__ == "__main__":
    main()

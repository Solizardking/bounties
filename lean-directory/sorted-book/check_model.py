"""Bounded exhaustive model check, not Lean kernel verification."""
from itertools import combinations_with_replacement, product

def check():
    books = cases = 0
    for n in range(1, 5):
        for prices in combinations_with_replacement(range(4), n):
            for caps in product(range(3), repeat=n):
                books += 1
                for rival in product(*(range(c + 1) for c in caps)):
                    remaining = sum(rival)
                    greedy = []
                    for c in caps:
                        z = min(remaining, c)
                        greedy.append(z)
                        remaining -= z
                    assert remaining == 0
                    assert sum(greedy) == sum(rival)
                    assert all(0 <= a <= c for a, c in zip(greedy, caps))
                    assert sum(p*a for p,a in zip(prices,greedy)) <= sum(p*b for p,b in zip(prices,rival))
                    if sum(greedy):
                        threshold = max(p for p,a in zip(prices,greedy) if a)
                        assert all(a == c for p,a,c in zip(prices,greedy,caps) if p < threshold)
                        assert all(a == 0 for p,a in zip(prices,greedy) if p > threshold)
                    cases += 1
    print(f"PASS: {books:,} books, {cases:,} feasible competing allocations")

if __name__ == "__main__":
    check()

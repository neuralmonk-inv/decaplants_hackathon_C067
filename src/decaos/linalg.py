"""Small least-squares helpers. No third-party math library."""


def solve(matrix, rhs):
    """Solve a square system with partial pivoting."""
    n = len(rhs)
    m = [list(row) + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            raise ZeroDivisionError("singular system")
        m[col], m[pivot] = m[pivot], m[col]
        div = m[col][col]
        for j in range(col, n + 1):
            m[col][j] /= div
        for r in range(n):
            if r == col:
                continue
            factor = m[r][col]
            if factor == 0:
                continue
            for j in range(col, n + 1):
                m[r][j] -= factor * m[col][j]
    return [m[i][n] for i in range(n)]


def ridge(rows, targets, lam=2.0):
    """Ridge regression. The intercept (column 0) is not penalised."""
    p = len(rows[0])
    xtx = [[0.0] * p for _ in range(p)]
    xty = [0.0] * p
    for row, y in zip(rows, targets):
        for i in range(p):
            xty[i] += row[i] * y
            for j in range(p):
                xtx[i][j] += row[i] * row[j]
    for i in range(1, p):
        xtx[i][i] += lam
    return solve(xtx, xty)


def dot(row, coef):
    return sum(a * b for a, b in zip(row, coef))


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def stdev(xs):
    if len(xs) < 2:
        return 0.0
    mu = mean(xs)
    return (sum((x - mu) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


def robust_sigma(xs, floor):
    """Stdev on the central mass, so one stalled slurry run does not set every interval."""
    if len(xs) < 4:
        return max(stdev(xs), floor)
    ordered = sorted(xs)
    lo = int(len(ordered) * 0.1)
    hi = max(lo + 2, int(len(ordered) * 0.9))
    return max(stdev(ordered[lo:hi]), floor)

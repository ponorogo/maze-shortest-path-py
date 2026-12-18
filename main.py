import os

TAB = bytes.maketrans(b"#SE.", b"0111")


def corridor_walk(g, W, s):
    # Depth-first walk of an acyclic maze: the S-E path is unique, so
    # the walk's depth at E is the shortest distance, and exhausting
    # the stack proves E unreachable. Corridor cells cost one scan of
    # three neighbours (the cell we came from is skipped) with no
    # frontier list per level, which beats bidirectional BFS when the
    # maze is essentially one long corridor. Only called after the
    # caller has verified acyclicity and few junctions; in a heavily
    # branching tree this walk explores dead ends BFS would prune.
    g[s] = 35
    p, prev, d = s, -1, 0
    stack = []
    while True:
        first = -1
        nb = p - 1
        if nb != prev:
            c = g[nb]
            if c == 69:
                return d + 1
            if c == 46:
                first = nb
        nb = p + 1
        if nb != prev:
            c = g[nb]
            if c == 69:
                return d + 1
            if c == 46:
                if first < 0:
                    first = nb
                else:
                    g[nb] = 35
                    stack.append((nb, p, d + 1))
        nb = p - W
        if nb != prev:
            c = g[nb]
            if c == 69:
                return d + 1
            if c == 46:
                if first < 0:
                    first = nb
                else:
                    g[nb] = 35
                    stack.append((nb, p, d + 1))
        nb = p + W
        if nb != prev:
            c = g[nb]
            if c == 69:
                return d + 1
            if c == 46:
                if first < 0:
                    first = nb
                else:
                    g[nb] = 35
                    stack.append((nb, p, d + 1))
        if first < 0:
            if not stack:
                return -1
            p, prev, d = stack.pop()
            continue
        g[first] = 35
        prev, p = p, first
        d += 1


def sampled_junction(m, w, h):
    # Cheap pre-screen for the corridor walk: a junction (open cell
    # with 3+ open neighbours) in any of up to 16 sampled rows means
    # a branching maze, where the walk would explore dead ends and
    # the full acyclicity check below is not worth paying for. A
    # clean sample proves nothing; the exact check still runs.
    if h < 3 or w < 2:
        return False
    mask = (1 << w) - 1
    stride = max(1, (h - 2) // 16)
    y = 1
    while y < h - 1:
        a = int(m[(y - 1) * (w + 1):(y - 1) * (w + 1) + w].translate(TAB), 2)
        b = int(m[y * (w + 1):y * (w + 1) + w].translate(TAB), 2)
        c = int(m[(y + 1) * (w + 1):(y + 1) * (w + 1) + w].translate(TAB), 2)
        left, right = (b << 1) & mask, b >> 1
        if b & ((left & right & (a | c)) | (a & c & (left | right))):
            return True
        y += stride
    return False


def solve_maze(m):
    w = m.find(b"\n")
    if w < 0:
        w = len(m)
    h = (len(m) + 1) // (w + 1)
    sr, sc = divmod(m.find(b"S"), w + 1)
    er, ec = divmod(m.find(b"E"), w + 1)
    man = abs(er - sr) + abs(ec - sc)
    if man == 1:
        return 1
    walls = m.count(35)
    if walls == 0:
        return man
    W = w + 2
    wall = b"#" * W
    # Wall-padded grid in one C pass: each row gains a wall on both
    # sides, so the newline becomes the right wall of one row plus
    # the left wall of the next.
    g = bytearray(wall + b"#" + m.replace(b"\n", b"##") + b"#" + wall)
    keep = g.copy()
    s = (sr + 1) * W + sc + 1

    # Monotone probe: DFS using only moves that shrink the Manhattan
    # distance, preferring the move that keeps to the S-E diagonal.
    # Any path it finds has length == man, hence is optimal. The step
    # cap bounds the waste when no monotone path exists.
    dx = 1 if ec > sc else -1 if ec < sc else 0
    dy = W if er > sr else -W if er < sr else 0
    er1, ec1 = er + 1, ec + 1
    cap = 4000 + 8 * man
    g[s] = 35
    stack = [s]
    steps = 0
    while stack:
        p = stack.pop()
        steps += 1
        if steps > cap:
            break
        if dx and dy:
            r, c = divmod(p, W)
            moves = (dx, dy) if abs(er1 - r) >= abs(ec1 - c) else (dy, dx)
        else:
            moves = (dx, dy)
        for step in moves:
            if not step:
                continue
            nb = p + step
            c = g[nb]
            if c == 69:
                return man
            if c == 46:
                g[nb] = 35
                stack.append(nb)

    cells = w * h
    if cells >= 6000 and walls * 10 <= cells * 3 and steps > 200:
        # Bitset BFS: the whole padded grid is one Python int (the
        # wall columns stop row wrap), a level expands with four
        # shifts. The iteration cap hands long-corridor mazes to the
        # cell BFS below instead of widening the whole grid
        # thousands of times.
        bits = keep.translate(TAB)
        avail = int(bits, 2)
        n = len(bits)
        f = 1 << (n - 1 - s)
        fe = 1 << (n - 1 - ((er + 1) * W + ec + 1))
        avail ^= f
        d = 0
        cap = man * 2 + 1000
        while f:
            gb = (f << 1) | (f >> 1) | (f << W) | (f >> W)
            d += 1
            if gb & fe:
                return d
            f = gb & avail
            avail ^= f
            if d > cap:
                break
        else:
            return -1
        if not f:
            return -1

    # Bidirectional BFS on the wall-padded byte grid, always expanding
    # the smaller frontier. First contact is optimal: before the
    # expansion the two claimed balls (radii da, db) do not touch, so
    # the answer exceeds da + db, and contact gives da + db + 1.
    g = keep
    e = (er + 1) * W + ec + 1
    fa, fb = [s], [e]
    da = db = 0
    ma, mb = 83, 69
    checked = False
    while fa and fb:
        if len(fa) > len(fb):
            fa, fb = fb, fa
            da, db = db, da
            ma, mb = mb, ma
        if da == 200 and not checked:
            checked = True
            # A frontier still of size 1+1 after 200 levels means a
            # single corridor. If the open cells are also acyclic
            # with almost no junctions (both checked with big-int
            # bit counts on a fresh grid), the corridor walk finishes
            # the maze faster than thousands of BFS levels. Branching
            # perfect mazes have a wider frontier here and never pay
            # for the check; a cyclic corridor fails it and BFS
            # resumes untouched.
            if len(fa) + len(fb) <= 2 and cells >= 8000 and not sampled_junction(m, w, h):
                gg = bytearray(wall + b"#" + m.replace(b"\n", b"##") + b"#" + wall)
                open_bits = int(gg.translate(TAB), 2)
                open_ct = open_bits.bit_count()
                edges = (open_bits & (open_bits >> 1)).bit_count() + (
                    open_bits & (open_bits >> W)
                ).bit_count()
                if edges <= open_ct - 1:
                    a, b = open_bits >> 1, open_bits << 1
                    c, d = open_bits >> W, open_bits << W
                    junctions = (
                        open_bits & ((a & b & (c | d)) | (c & d & (a | b)))
                    ).bit_count()
                    if junctions <= open_ct // 100 + 4:
                        return corridor_walk(gg, W, s)
        nf = []
        ap = nf.append
        for p in fa:
            nb = p - 1
            c = g[nb]
            if c == 46:
                g[nb] = ma
                ap(nb)
            elif c == mb:
                return da + db + 1
            nb = p + 1
            c = g[nb]
            if c == 46:
                g[nb] = ma
                ap(nb)
            elif c == mb:
                return da + db + 1
            nb = p - W
            c = g[nb]
            if c == 46:
                g[nb] = ma
                ap(nb)
            elif c == mb:
                return da + db + 1
            nb = p + W
            c = g[nb]
            if c == 46:
                g[nb] = ma
                ap(nb)
            elif c == mb:
                return da + db + 1
        fa = nf
        da += 1
    return -1


def solve(data):
    return b"\n".join(str(solve_maze(m)).encode() for m in data.rstrip(b"\n").split(b"\n\n")) + b"\n"


if __name__ == "__main__":
    name = [n for n in os.listdir("/input") if n.endswith(".in")][0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read()
    os.makedirs("/output", exist_ok=True)
    with open("/output/" + name[:-3] + ".out", "wb") as fh:
        fh.write(solve(data))

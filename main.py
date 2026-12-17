import os

# Translate tables, built once.  BIT_TABLE maps open cells to the ASCII
# digit '1' and walls/newlines to '0', so int(..., 2) packs the maze into
# a Python integer with one bit per cell.  STATE_TABLE maps open cells to
# byte 1 and everything else to byte 0 for the cell-by-cell search.
BIT_TABLE = bytes(49 if chr(i) in ".SE" else 48 for i in range(256))
STATE_TABLE = bytes(1 if chr(i) == "." else 0 for i in range(256))


def solve_cells(block, stride, start, goal):
    """Bidirectional BFS, expanding the smaller frontier a level at a time.

    The grid is one list of ints, padded with a wall row above and below;
    the newline at each row's end is a wall too, so moves never wrap.
    Cell values: 0 wall, 1 open and unreached, 2+d reached from S at
    distance d, -(2+d) reached from E at distance d.
    """
    grid = list(
        (b"#" * stride + block + b"\n" + b"#" * stride).translate(STATE_TABLE)
    )
    start += stride
    goal += stride
    grid[start] = 2
    grid[goal] = -2
    front_s = [start]
    front_e = [goal]
    level_s = 0
    level_e = 0
    best = -1
    g = grid
    while front_s and front_e:
        # A meeting edge found so far is only known to be shortest once
        # the two frontier levels have grown past it; until then a
        # shorter meeting edge may still turn up.
        if best >= 0 and level_s + level_e > best:
            return best
        if len(front_s) <= len(front_e):
            frontier, level = front_s, level_s
            level_s += 1
            front_s = nxt = []
            claim = level + 3
            append = nxt.append
            for u in frontier:
                n = u + 1
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v < -1:
                    cand = level - v - 1
                    if best < 0 or cand < best:
                        best = cand
                n = u - 1
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v < -1:
                    cand = level - v - 1
                    if best < 0 or cand < best:
                        best = cand
                n = u + stride
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v < -1:
                    cand = level - v - 1
                    if best < 0 or cand < best:
                        best = cand
                n = u - stride
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v < -1:
                    cand = level - v - 1
                    if best < 0 or cand < best:
                        best = cand
        else:
            frontier, level = front_e, level_e
            level_e += 1
            front_e = nxt = []
            claim = -(level + 3)
            append = nxt.append
            for u in frontier:
                n = u + 1
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v > 1:
                    cand = level + v - 1
                    if best < 0 or cand < best:
                        best = cand
                n = u - 1
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v > 1:
                    cand = level + v - 1
                    if best < 0 or cand < best:
                        best = cand
                n = u + stride
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v > 1:
                    cand = level + v - 1
                    if best < 0 or cand < best:
                        best = cand
                n = u - stride
                v = g[n]
                if v == 1:
                    g[n] = claim
                    append(n)
                elif v > 1:
                    cand = level + v - 1
                    if best < 0 or cand < best:
                        best = cand
    return best


def solve_bits(block, stride, start, goal, manhattan, narrow):
    """Breadth-first search with the whole frontier in one big integer.

    Bit i of the packed maze is cell i (counting from the end), so the
    four neighbours of every frontier cell are four shifts.  Newline
    bits are 0 in the open mask, which stops moves wrapping between
    rows, and shifts off either end fall outside the mask.

    Returns None to give up to the cell search: that happens when the
    frontier stays narrow, as in a corridor maze, where the path is
    long and shifting a maze-sized integer per step is wasteful.
    """
    data = block + b"\n"
    size = len(data)
    unvisited = int(data.translate(BIT_TABLE), 2)
    frontier = 1 << (size - 1 - start)
    goal_bit = 1 << (size - 1 - goal)
    unvisited ^= frontier
    level = 0
    while frontier:
        frontier = (
            (frontier >> 1)
            | (frontier << 1)
            | (frontier >> stride)
            | (frontier << stride)
        ) & unvisited
        level += 1
        if level >= manhattan and frontier & goal_bit:
            return level
        unvisited ^= frontier
        if level == 64:
            if frontier.bit_count() < min(24, narrow):
                return None
        elif level == 160:
            if frontier.bit_count() < min(36, narrow + 8):
                return None
    return -1


def probe_goal(block, stride, goal):
    """Search out from E for at most 32 steps, cheaply, before choosing.

    Returns the answer if E's region is exhausted (or S is reached),
    True if E sits in a narrow corridor or small region -- where the
    bidirectional cell search, expanding E's side first, is far
    cheaper than shifting a maze-sized integer -- and otherwise the
    (level, reached) pair at which the probe stopped, which says how
    fast the region around E grows and so which search is cheaper.
    """
    grid = bytearray(b"#" * stride)
    grid += block
    grid += b"\n"
    grid += b"#" * stride
    frontier = [goal + stride]
    grid[goal + stride] = 1
    level = 0
    reached = 1
    while frontier and level < 32:
        nxt = []
        append = nxt.append
        level += 1
        for u in frontier:
            n = u + 1
            c = grid[n]
            if c == 46:
                grid[n] = 1
                append(n)
            elif c == 83:
                return level
            n = u - 1
            c = grid[n]
            if c == 46:
                grid[n] = 1
                append(n)
            elif c == 83:
                return level
            n = u + stride
            c = grid[n]
            if c == 46:
                grid[n] = 1
                append(n)
            elif c == 83:
                return level
            n = u - stride
            c = grid[n]
            if c == 46:
                grid[n] = 1
                append(n)
            elif c == 83:
                return level
        frontier = nxt
        reached += len(frontier)
        if len(frontier) > 40:
            return level, reached
    if not frontier:
        return -1
    if len(frontier) <= 6:
        return True
    return level, reached


def solve(block):
    stride = block.find(b"\n") + 1
    if stride == 0:
        stride = len(block) + 1
    start = block.find(b"S")
    goal = block.find(b"E")
    size = len(block) + 1
    sr, sc = divmod(start, stride)
    er, ec = divmod(goal, stride)
    manhattan = abs(sr - er) + abs(sc - ec)
    # The bit search costs about one maze-sized integer operation set
    # per step of the path (more when rows are long, since the vertical
    # shifts are larger), the cell search about one Python step per
    # reached cell.  Prefer bits unless the path is certainly long --
    # Manhattan distance times maze size, adjusted for row length, is
    # large -- or the maze is tiny.  A narrow frontier, whether found
    # by probing from E first or mid-search, also hands over to cells.
    limit = 500_000_000 * 700 // max(stride, 350)
    if size >= 4000 and manhattan * size <= limit:
        probe = probe_goal(block, stride, goal)
        if type(probe) is tuple:
            # Extrapolate the probe's growth: the cell search reaches
            # two balls of about half the path length, growing roughly
            # with the square of the radius, at a fraction of a
            # microsecond per cell; the bit search shifts a maze-sized
            # integer once per step of the path.  Pick the cheaper.
            level, reached = probe
            ball = reached * manhattan * manhattan // (4 * level * level)
            cell_cost = min(2 * ball, size) * 26
            bit_cost = manhattan * size * (95 + stride // 14) // 10000
            if bit_cost * 115 < cell_cost * 100:
                rows = size // stride
                cols = stride - 1
                narrow = max(4, min(rows, cols) // 3)
                answer = solve_bits(
                    block, stride, start, goal, manhattan, narrow
                )
                if answer is not None:
                    return answer
        elif probe is not True:
            return probe
    return solve_cells(block, stride, start, goal)


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    answers = [str(solve(block)) for block in data.rstrip(b"\n").split(b"\n\n")]
    os.makedirs("/output", exist_ok=True)
    with open("/output/" + name[:-3] + ".out", "w") as f:
        f.write("\n".join(answers) + "\n")


main()

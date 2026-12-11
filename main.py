import os
import sys

# Row translation for bit masks: '#' -> '0', '.', 'S', 'E' -> '1'.
_BITS_TABLE = bytes(49 if i in (46, 83, 69) else 48 for i in range(256))
# Row translation for the classic grid: '#' -> 1 (wall), else 0 (open).
_WALL_TABLE = bytes(1 if i == 35 else 0 for i in range(256))


def _solve_classic(rows_count, cols, rows, start_rc, target_rc):
    """Bidirectional BFS over a flat padded bytearray.

    Cell states: 0 open/unvisited, 1 wall, 2 visited from S, 3 visited
    from E. The smaller frontier expands one layer at a time. When an
    expansion reaches a cell the other side has visited, the answer is
    df + db (the visited sets were disjoint before the expansion, which
    pins the shortest path length to exactly that sum).
    """
    width = cols + 2
    grid = bytearray(b"\x01" * ((rows_count + 2) * width))
    table = _WALL_TABLE
    pos = width + 1
    for row in rows:
        grid[pos:pos + cols] = row.translate(table)
        pos += width
    start = (start_rc[0] + 1) * width + start_rc[1] + 1
    target = (target_rc[0] + 1) * width + target_rc[1] + 1
    if start == target:
        return 0
    grid[start] = 2
    grid[target] = 3
    ff = [start]
    fb = [target]
    df = 0
    db = 0
    w = width
    while ff and fb:
        if len(ff) <= len(fb):
            df += 1
            total = df + db
            nf = []
            append = nf.append
            for cell in ff:
                n = cell - 1
                v = grid[n]
                if v == 0:
                    grid[n] = 2
                    append(n)
                elif v == 3:
                    return total
                n = cell + 1
                v = grid[n]
                if v == 0:
                    grid[n] = 2
                    append(n)
                elif v == 3:
                    return total
                n = cell - w
                v = grid[n]
                if v == 0:
                    grid[n] = 2
                    append(n)
                elif v == 3:
                    return total
                n = cell + w
                v = grid[n]
                if v == 0:
                    grid[n] = 2
                    append(n)
                elif v == 3:
                    return total
            ff = nf
        else:
            db += 1
            total = df + db
            nf = []
            append = nf.append
            for cell in fb:
                n = cell - 1
                v = grid[n]
                if v == 0:
                    grid[n] = 3
                    append(n)
                elif v == 2:
                    return total
                n = cell + 1
                v = grid[n]
                if v == 0:
                    grid[n] = 3
                    append(n)
                elif v == 2:
                    return total
                n = cell - w
                v = grid[n]
                if v == 0:
                    grid[n] = 3
                    append(n)
                elif v == 2:
                    return total
                n = cell + w
                v = grid[n]
                if v == 0:
                    grid[n] = 3
                    append(n)
                elif v == 2:
                    return total
            fb = nf
    return -1


def _solve_bit(mask, width, start, target, width_threshold):
    """Bidirectional bit-parallel BFS over the whole grid as one big int.

    Bit p = r * width + c (width = C + 1; the extra column is a wall
    guard so left/right shifts cannot wrap between rows). Each layer
    expands a frontier with a few big-int shifts; the side with the
    smaller frontier (by popcount) expands next, which exhausts a
    walled-off pocket quickly on unreachable mazes.

    Returns the distance, -1 if unreachable, or None to abort to the
    classic solver when frontiers stay narrow (corridor mazes, where
    per-layer big-int work over the full grid is wasted).
    """
    if start == target:
        return 0
    bit_count = int.bit_count
    sf = 1 << start
    tf = 1 << target
    sv = sf
    tv = tf
    su = mask ^ sf
    tu = mask ^ tf
    wf = 1
    wb = 1
    df = 0
    db = 0
    w = width
    expansions = 0
    window_max = 0
    window_sum = 0
    window_count = 0
    prev_window_sum = -1
    while sf and tf:
        if wf <= wb:
            nf = ((sf << 1) | (sf >> 1) | (sf << w) | (sf >> w)) & su
            df += 1
            if nf & tv:
                return df + db
            su ^= nf
            sv |= nf
            sf = nf
            wf = bit_count(nf)
            width_now = wf
        else:
            nf = ((tf << 1) | (tf >> 1) | (tf << w) | (tf >> w)) & tu
            db += 1
            if nf & sv:
                return df + db
            tu ^= nf
            tv |= nf
            tf = nf
            wb = bit_count(nf)
            width_now = wb
        expansions += 1
        if width_now > window_max:
            window_max = width_now
        window_sum += width_now
        window_count += 1
        if window_count >= 16:
            # Abort when the frontier stays narrow and is not growing:
            # per-layer big-int work then costs more than classic BFS
            # visiting those few cells. A growing frontier (open grids)
            # keeps the bit-parallel solver.
            if window_max < width_threshold and (
                expansions >= 200
                or (
                    expansions >= 32
                    and window_max * 10 < width_threshold * 7
                    and prev_window_sum >= 0
                    and window_sum * 20 <= prev_window_sum * 23
                )
            ):
                return None
            prev_window_sum = window_sum
            window_max = 0
            window_sum = 0
            window_count = 0
    return -1


def solve(data):
    lines = data.split(b"\n")
    idx = 0
    while idx < len(lines) and not lines[idx]:
        idx += 1
    if idx >= len(lines):
        return b""
    t = int(lines[idx])
    idx += 1
    out = []
    append = out.append
    table = _BITS_TABLE
    bit_count = int.bit_count
    for _ in range(t):
        rc = lines[idx].split()
        idx += 1
        rows_count = int(rc[0])
        cols = int(rc[1])
        rows = lines[idx:idx + rows_count]
        idx += rows_count
        width = cols + 1
        mask = 0
        start = -1
        target = -1
        start_rc = (0, 0)
        target_rc = (0, 0)
        shift = 0
        for r, row in enumerate(rows):
            sc = row.find(83)  # 'S'
            if sc >= 0:
                start = shift + sc
                start_rc = (r, sc)
            ec = row.find(69)  # 'E'
            if ec >= 0:
                target = shift + ec
                target_rc = (r, ec)
            mask |= int(row.translate(table)[::-1], 2) << shift
            shift += width
        bits = rows_count * width
        # Branch fraction: share of open cells with >= 3 open neighbours.
        # Corridor mazes (serpentine, perfect) sit near 0; open and
        # random grids are far above the threshold. Only worth computing
        # on larger grids, where the classic solver can win outright.
        branch = 1
        open_cells = 1
        if bits >= 4000:
            a = mask << 1
            b = mask >> 1
            c = mask << width
            d = mask >> width
            branch = bit_count((((a & b) & (c | d)) | ((c & d) & (a | b))) & mask)
            open_cells = bit_count(mask)
        if branch * 100 < open_cells * 18 and bits >= 4000:
            ans = _solve_classic(rows_count, cols, rows, start_rc, target_rc)
        else:
            # Frontier width below which classic BFS is cheaper per layer:
            # big-int layer cost grows with grid bits, classic cost with
            # cells visited. Calibrated on local benchmarks.
            width_threshold = bits // 300
            if width_threshold < 6:
                width_threshold = 6
            ans = _solve_bit(mask, width, start, target, width_threshold)
            if ans is None:
                ans = _solve_classic(rows_count, cols, rows, start_rc, target_rc)
        append(str(ans))
    return ("\n".join(out) + "\n").encode()


def main():
    # The grader mounts the case at /input and collects /output; its
    # process driver stands those mounts in with MAKEFUN_INPUT_DIR /
    # MAKEFUN_OUTPUT_DIR. Prefer the env stand-ins when present.
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if os.path.isdir(in_dir):
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
        if not names:
            names = os.listdir(in_dir)
        if names:
            names.sort()
            name = names[0]
            with open(os.path.join(in_dir, name), "rb") as fh:
                data = fh.read()
            result = solve(data)
            os.makedirs(out_dir, exist_ok=True)
            out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
            with open(os.path.join(out_dir, out_name), "wb") as fh:
                fh.write(result)
            return
    data = sys.stdin.buffer.read()
    if data:
        sys.stdout.buffer.write(solve(data))


if __name__ == "__main__":
    main()

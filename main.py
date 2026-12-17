import os, sys
sys.setrecursionlimit(10000)
CACHE = {}

def structure(n):
    s = CACHE.get(n)
    if s:
        return s
    nn = n * n
    peers = []
    for r in range(n):
        for c in range(n):
            p = [r * n + cc for cc in range(n) if cc != c]
            p += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(p))
    units = [tuple(r * n + c for c in range(n)) for r in range(n)]
    units += [tuple(r * n + c for r in range(n)) for c in range(n)]
    full = (1 << n) - 1
    # bound mask tables indexed by domain
    gmask = [0] * (full + 1)
    lmask = [0] * (full + 1)
    for d in range(1, full + 1):
        lo = (d & -d).bit_length() - 1
        hi = d.bit_length() - 1
        gmask[d] = full ^ ((1 << (lo + 1)) - 1)
        lmask[d] = (1 << hi) - 1
    s = (peers, units, gmask, lmask, full)
    CACHE[n] = s
    return s

def solve_one(n, givens, ineqs):
    nn = n * n
    peers, units, gmask, lmask, full = structure(n)
    less = [[] for _ in range(nn)]
    greater = [[] for _ in range(nn)]
    for a, b in ineqs:
        less[a].append(b)
        greater[b].append(a)
    # transitive chain bounds: longest chain below/above each cell
    below = [0] * nn
    above = [0] * nn
    order = []
    indeg = [len(greater[i]) for i in range(nn)]
    stack = [i for i in range(nn) if indeg[i] == 0]
    while stack:
        i = stack.pop()
        order.append(i)
        for b in less[i]:
            if below[b] < below[i] + 1:
                below[b] = below[i] + 1
            indeg[b] -= 1
            if indeg[b] == 0:
                stack.append(b)
    for i in reversed(order):
        for a in greater[i]:
            if above[a] < above[i] + 1:
                above[a] = above[i] + 1

    def propagate(dom, queue):
        inq = bytearray(nn)
        for i in queue:
            inq[i] = 1
        head = 0
        while True:
            while head < len(queue):
                i = queue[head]; head += 1
                inq[i] = 0
                d = dom[i]
                if d == 0:
                    return False
                if d & (d - 1) == 0:
                    nd = ~d
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & d:
                            pd &= nd
                            if pd == 0:
                                return False
                            dom[p] = pd
                            if not inq[p]:
                                inq[p] = 1; queue.append(p)
                gm = gmask[d]
                if gm != full:
                    for b in less[i]:
                        bd = dom[b]
                        nb = bd & gm
                        if nb != bd:
                            if nb == 0:
                                return False
                            dom[b] = nb
                            if not inq[b]:
                                inq[b] = 1; queue.append(b)
                lm = lmask[d]
                if lm != full:
                    for a in greater[i]:
                        ad = dom[a]
                        na = ad & lm
                        if na != ad:
                            if na == 0:
                                return False
                            dom[a] = na
                            if not inq[a]:
                                inq[a] = 1; queue.append(a)
            # hidden singles + naked pairs sweep
            changed = False
            for unit in units:
                once = 0; twice = 0; assigned = 0
                pairs = {}
                for i in unit:
                    d = dom[i]
                    if d & (d - 1) == 0:
                        assigned |= d
                    else:
                        if d.bit_count() == 2:
                            pairs[d] = pairs.get(d, 0) + 1
                        twice |= once & d
                        once |= d
                hidden = once & ~twice & ~assigned
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for i in unit:
                        if dom[i] & bit and dom[i] != bit:
                            dom[i] = bit
                            if not inq[i]:
                                inq[i] = 1; queue.append(i)
                            changed = True
                            break
                for d, cnt in pairs.items():
                    if cnt == 2:
                        nd = ~d
                        for i in unit:
                            pd = dom[i]
                            if pd != d and pd & d and pd & (pd - 1):
                                npd = pd & nd
                                if npd == 0:
                                    return False
                                if npd != pd:
                                    dom[i] = npd
                                    if not inq[i]:
                                        inq[i] = 1; queue.append(i)
                                    changed = True
            if not changed:
                return True

    def search(dom):
        best = -1; bestc = n + 1
        for i in range(nn):
            d = dom[i]
            if d & (d - 1):
                c = d.bit_count()
                if c < bestc:
                    bestc = c; best = i
                    if c == 2:
                        break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            nd = dom[:]
            nd[best] = bit
            if propagate(nd, [best]):
                r = search(nd)
                if r is not None:
                    return r
        return None

    dom = [0] * nn
    queue = []
    for i in range(nn):
        lo = below[i]; hi = n - 1 - above[i]
        dom[i] = ((1 << (hi + 1)) - 1) & ~((1 << lo) - 1)
        if less[i] or greater[i]:
            queue.append(i)
    for i, g in enumerate(givens):
        if g:
            dom[i] = 1 << (g - 1)
            queue.append(i)
    propagate(dom, queue)
    dom = search(dom)
    return [d.bit_length() for d in dom]

def main():
    outp = None
    try:
        names = os.listdir('/input')
    except OSError:
        names = []
    if names:
        name = names[0]
        with open('/input/' + name, 'rb') as f:
            data = f.read()
        outp = '/output/' + (name[:-3] + '.out' if name.endswith('.in') else name + '.out')
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]; pos += 1
    out = []
    for _ in range(t):
        n = nums[pos]; k = nums[pos + 1]; pos += 2
        nn = n * n
        givens = nums[pos:pos + nn]; pos += nn
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos], nums[pos + 1], nums[pos + 2], nums[pos + 3]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        sol = solve_one(n, givens, ineqs)
        for r in range(n):
            out.append(' '.join(map(str, sol[r * n:(r + 1) * n])))
    text = '\n'.join(out) + '\n'
    if outp:
        os.makedirs('/output', exist_ok=True)
        with open(outp, 'w') as f:
            f.write(text)
    else:
        sys.stdout.write(text)

if __name__ == '__main__':
    main()

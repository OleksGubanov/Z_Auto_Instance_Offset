from math import fsum

def roots(objects):
    members = set(objects)
    for obj in objects:
        p = obj.parent
        while p is not None and p not in members:
            p = p.parent
        if p is None:
            yield obj

def leaves(collections):
    seen = set()
    stack = list(collections)
    while stack:
        c = stack.pop()
        if c in seen:
            continue
        seen.add(c)
        if c.children:
            stack.extend(c.children)
        else:
            yield c

def calculate(points, modes, average=False):
    points = [tuple(p) for p in points]
    if not points:
        return None
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    mid = tuple(fsum(p[i] for p in points)/len(points) for i in range(3))
    if average:
        return mid
    def score(p):
        return sum(((p[i]-(lo[i] if m=='MIN' else hi[i]))/(hi[i]-lo[i]))**2
                   for i,m in enumerate(modes) if m in ('MIN','MAX') and hi[i]!=lo[i])
    chosen = min(points, key=lambda p:(score(p),p))
    return tuple(0.0 if m=='ZERO' else mid[i] if m=='AVERAGE' else chosen[i]
                 for i,m in enumerate(modes))

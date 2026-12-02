from .netlist import Netlist, balance_range
from .start import random_balanced_start

def side_counts (nl, side):

    count =[]
    for e in range (len(nl.nets)):
        count.append([0,0])
    for e in range (len(nl.nets)):
        for c in nl.nets[e]:
         s = side[c]
         count [e][s]+=1
    return count   


def cut_size(nl,side):
    count = side_counts (nl, side)
    cut=0
    for x in range (len(nl.nets)):
        if count[x][0] > 0 and count [x][1] >0:
            cut +=1
    return cut



def gain(nl, side, count, c):
    s = side[c]
    other = 1-s
    g =0
    for u in nl.cell_nets [c]:
        if count [u][s]==1:
            g+=1
        if count [u][other]==0:
            g-=1
    return g

# the core (FM)

def fm_pass(nl,side):
    side = list(side)
    lo, hi = balance_range(nl.n)
    size = [side.count(0), side.count(1)]
    count = side_counts(nl, side)
    cut = cut_size(nl, side)

    locked =[False] * nl.n
    moves = []
    cuts =[cut]                      

    while True:
      
        best = -1                     
        best_gain = 0
        for c in range(nl.n):
            if locked[c]:
                continue

            s = side[c]
            other = 1 - s
            if size[s] - 1 < lo:
                continue
            if size[other] + 1 > hi:  
                continue

            g = gain(nl, side, count, c)

            if best == -1 or g > best_gain:
                best = c
                best_gain = g


        if best == -1:
            break

        s = side[best]
        other = 1 - s
        side[best] = other
        size[s] -= 1
        size[other] += 1
        for e in nl.cell_nets[best]:
            count[e][s] -= 1
            count[e][other] += 1
        locked[best] = True
        cut = cut - best_gain
        moves.append(best)
        cuts.append(cut)

    kept = 0
    for k in range(len(cuts)):
        if cuts[k] < cuts[kept]:
            kept = k

    for i in range(kept, len(moves)):
        c = moves[i]
        side[c] = 1 - side[c]
    return side, cuts, kept 




def fm_partition(nl, starts, rng):
    best_side = None
    best_history = None
    for i in range(starts):
        side = random_balanced_start(nl, rng)
        history = [cut_size(nl, side)]
        while True:
            side, cuts, kept = fm_pass(nl, side)
            history.append(cuts[kept])
            if history[-1] >= history[-2]:
                break
        if best_side is None or history[-1] < best_history[-1]:
            best_side = side
            best_history = history
    return best_side, best_history

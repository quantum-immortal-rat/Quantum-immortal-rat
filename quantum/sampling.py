"""No PRNG. Exact integer rejection sampling over a finite hardware-bit stream.
Von Neumann extraction assumes stationary independent bias; it does not certify
quantum entropy or remove arbitrary hardware correlations.
"""
from decimal import Decimal, ROUND_FLOOR
import math


class NeedEntropy(RuntimeError): pass


def extract(memory):
    if not memory:return []
    width=len(memory[0])
    if not width or any(len(s)!=width or set(s)-{'0','1'} for s in memory):
        raise ValueError('Malformed measurement bitstrings')
    output=[]
    # Non-overlapping shot pairs, independently per measured qubit.
    for first in range(0,len(memory)-1,2):
        for qubit in range(width):
            a,b=memory[first][-1-qubit],memory[first+1][-1-qubit]
            if a!=b:
                output.append({'value':0 if a=='0' else 1,
                               'provenance':{'shots':[first,first+1],'qubit':qubit,'extractor':'von-neumann-v1'}})
    return output


def uniform(n,read):
    if n<1:raise ValueError('Empty distribution')
    if n==1:return 0
    width=(n-1).bit_length()
    for _ in range(128):
        value=0
        for _ in range(width):value=(value<<1)|read()
        if value<n:return value
    raise NeedEntropy('Rejection budget exceeded; no pseudorandom fallback')


def weights(probabilities,total=1_000_000):
    if not probabilities or any(not math.isfinite(p) or p<0 for p in probabilities) or sum(probabilities)<=0:
        raise ValueError('Invalid model probabilities')
    values=[Decimal(str(p)) for p in probabilities]; scale=sum(values)
    scaled=[p*total/scale for p in values]
    counts=[int(p.to_integral_value(rounding=ROUND_FLOOR)) for p in scaled]
    order=sorted(range(len(values)),key=lambda i:scaled[i]-counts[i],reverse=True)
    for i in order[:total-sum(counts)]:counts[i]+=1
    return counts


def categorical(probabilities,read):
    counts=weights(probabilities);value=uniform(sum(counts),read)
    cumulative=0
    for i,count in enumerate(counts):
        cumulative+=count
        if value<cumulative:return i
    raise AssertionError('Distribution did not sum to total')

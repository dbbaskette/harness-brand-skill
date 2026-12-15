"""What a source table says through its look, for decks and documents alike.

A brand pass gives every table the brand's header and bands. Two things must be known first: is
the first row a header at all, and which cells carry a colour that means something."""
from __future__ import annotations
import re
from collections import Counter


def meaning(fills,bold,header,vivid):
    """(is row 0 a header, {(row, column) of cells whose own fill must stay}).

    `fills` is rows of colours (lower-case hex, None for no fill or white), `bold` says for rows 0
    and 1 whether every word is bold, `header` is what the file states (None when it states nothing;
    then the row's own look decides: Google's exports never state it). `vivid(hex)` tells a colour
    from a grey or a tint. A table of one cell is a callout or a code box: all of it stays.

    A fill means something when it is not its row's common fill (a red or green status cell), or
    marks one whole row among several. One colour down the first column is only the look of row
    labels."""
    if sum(len(row) for row in fills)<=1:return False,{(i,j) for i,row in enumerate(fills) for j in range(len(row))}
    bright=lambda f:f is not None and bool(re.fullmatch('[0-9a-f]{6}',f)) and vivid(f)
    common=[]
    for row in fills:
        counts=Counter(row);most=max(counts.values(),default=0);tied=[f for f,n in counts.items() if n==most]
        common.append(tied[0] if len(tied)==1 else next((f for f in (None,*tied) if f in tied and not bright(f)),'mixed'))
    if header is None:header=common[0] not in (None,*common[1:]) or bold[0] and not bold[1]
    header=bool(header) and len(fills)>1
    body=range(1 if header else 0,len(fills));labels={fills[i][0] for i in body if fills[i]};kept=set()
    for i,row in enumerate(fills):
        alone=i in body and len(body)>=3 and bright(common[i]) and common.count(common[i])==1
        for j,fill in enumerate(row):
            if fill is not None and (alone or fill!=common[i]) and not (j==0 and i in body and len(body)>1 and len(labels)==1):kept.add((i,j))
    return header,kept

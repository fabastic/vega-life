"""Pronouns for the person whose life it is. The modules write their lines about "him"; for a woman's life `in_voice`
turns he/his/him/himself into she/her/her/herself. A line can also mention a man in his family ("Dad loses his job"),
so once such a man appears (not "his father", which is still hers), only "him" is swapped after it.

For a non-binary life that has said so (identity.py, round 20.1), `female` is "they": he/his/him/himself become
they/their/them/themself, and the verb that follows (or opens the line, since most lines start with his verb: "smokes
his first cigarette") takes the plural form. The verb rule is a heuristic (is/was/has/does, then drop -es or -s) and
will miss some irregular lines."""
from __future__ import annotations

import re

SWAP = {"he": "she", "his": "her", "him": "her", "himself": "herself"}
MALE_OTHERS = {"dad", "father", "brother", "son", "grandad", "grandpa", "grandfather", "uncle", "husband",
               "boyfriend", "stepfather", "nephew", "grandson", "man", "boy", "mr", "he's"}
WORD = re.compile(r"[A-Za-z']+|[^A-Za-z']+")
THEY = {"he": "they", "his": "their", "him": "them", "himself": "themself"}
IRREGULAR = {"is": "are", "was": "were", "has": "have", "does": "do", "isn't": "aren't", "wasn't": "weren't",
             "doesn't": "don't", "hasn't": "haven't", "he's": "they're"}


def plural(verb: str) -> str:
    low = verb.lower()
    if low in IRREGULAR:
        new = IRREGULAR[low]
    elif low.endswith("ies") and len(low) > 4:
        new = low[:-3] + "y"
    elif low.endswith(("sses", "shes", "ches", "xes", "zes", "oes")):
        new = low[:-2]
    elif low.endswith("s") and not low.endswith("ss") and len(low) > 3:
        new = low[:-1]
    else:
        return verb
    return new.capitalize() if verb[0].isupper() else new


def _they(text: str) -> str:
    out, other, first, after_they, verb, after_and = [], False, True, False, False, False
    for tok in WORD.findall(text):
        low = tok.lower()
        if not tok[0].isalpha():
            out.append(tok)
            continue
        if low in MALE_OTHERS:
            other = True
        if first or after_they:
            if low.endswith("ly") and first:                   # "finally quits": the verb comes after the adverb
                out.append(tok)
                continue
            new = plural(tok) if low not in THEY else tok
            verb = verb or new != tok
            tok, first, after_they = new, False, False
            low = tok.lower()
        elif low == "and" and verb:
            after_and = True
            out.append(tok)
            continue
        elif after_and:                                        # "smoke ... and keep going": the same subject
            tok, after_and = (plural(tok) if low.endswith("s") else tok), False
            low = tok.lower()
        if low in THEY and (not other or low == "him"):
            new = THEY[low]
            after_they = low == "he"
            tok = new.capitalize() if tok[0].isupper() else new
        out.append(tok)
    return "".join(out)


def in_voice(text: str, female) -> str:
    if not female or not text:
        return text
    if female == "they":
        return _they(text)
    out, other, prev, kin = [], False, "", False
    for tok in WORD.findall(text):
        low = tok.lower()
        if tok.strip() and not tok[0].isalpha():
            prev = ""
        if low in MALE_OTHERS and (prev in ("his", "her") or (kin and prev in MALE_OTHERS)):
            kin = True                         # "his father", or "his father Dad": still her own relative
        elif low in MALE_OTHERS:
            other = True                       # a man is in the line: his "he", "his" and "himself" may be that man
        if low in SWAP and (not other or low == "him"):
            new = SWAP[low]
            tok = new.capitalize() if tok[0].isupper() else new
        out.append(tok)
        if tok[0].isalpha():
            prev = low
    return "".join(out)

"""Recognise a plain request not to keep something.

``asks_not_to_keep`` decides on the words of one turn alone. A match means nothing from that turn is kept, even when the same
sentence also asks for a file. Over-matching ("don't store the milk in the door") costs one saved note.
"""

from __future__ import annotations

import re

_APOSTROPHES = str.maketrans(dict.fromkeys("\u2018\u2019\u201b\u02bc\u2032\u00b4\uff07`", "'"))

# 1. A refusal, then a form of a keeping verb in the same clause, with only filler between.
_REFUSAL = (r"(?:do not|don't|dont|never|needn't|neednt|need not|no need (?:for you )?to|rather you (?:didn't|didnt|did not)|(?:can|could) you (?:please )?not|"
            r"without)")
_FILLER = r"(?: (?:please|ever|actually|you|to|want|need|have|bother|this|that|it|be|mak(?:e|ing) a))*"
_KEEPING = (r"(?:keep(?:s|ing)?|kept|sav(?:e|es|ed|ing)|stor(?:e|es|ed|ing)|remember(?:s|ed|ing)?|record(?:s|ed|ing)?|"
            r"not(?:e|es|ed|ing)|log(?:s|ged|ging)?|memori[sz](?:e|es|ed|ing)|"
            r"(?:write|writes|writing|written|wrote)(?: (?:this|that|it|anything|any of (?:this|that|it)))? down)")
_REFUSED = re.compile(
    rf"\b{_REFUSAL}{_FILLER} (?:{_KEEPING}|hold on ?to|(?:add|put) (?:this|that|it|any of (?:this|that|it)) (?:to|in|into) your "
    r"(?:memory|memories|notes?|records?))\b")

# 2. "forget ..." as a command.
_FORGET = re.compile(r"\bforget (?:about )?(?:this|that|it|what i(?:'ve)? (?:just )?(?:said|told you)|i (?:just )?said)\b")
# What comes right before "forget" when it is not a command: "don't you ever forget", "I always forget", "let me forget".
_NOT_A_COMMAND = re.compile(
    r"\b(?:(?:don't|dont|do not|not|never|won't|wont|mustn't|mustnt|shouldn't|shouldnt)"
    r"(?: ever| please| you| to| want| let (?:us|me|them))*|did you|before we|"
    r"(?:always|i|i'll|i'd|ill|can't|cant|cannot|let me)"
    r"(?: ever| just| really| please| sometimes| often| usually| tend to| will| would| might| may| can| could| do| did)*) $"
)

# 3. Set phrases.
_PRIVATE = re.compile(
    r"\b(?:off the record|just between us|between you and me|keep (?:this|that|it) (?:between us|to yourself)|"
    r"(?:this|that|it) stays private|keep (?:this|that|it) private)\b"
)


def asks_not_to_keep(text: str) -> bool:
    """True when the words ask for this not to be kept."""
    words = re.sub(r"\s+", " ", str(text or "").translate(_APOSTROPHES).lower()).strip()
    # Commas around "ever" and "please" do not end the clause ("never, ever save this"). They are dropped here, once, so that
    # the patterns stay free of optional punctuation, which would backtrack badly on repeated words.
    words = re.sub(r",? ever\b,?", " ever", words).replace(", please,", " please").replace(" please,", " please")
    if _REFUSED.search(words) or _PRIVATE.search(words):
        return True
    return any(not _NOT_A_COMMAND.search(words[:match.start()]) for match in _FORGET.finditer(words))

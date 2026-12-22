"""Rule checks on a written description: things the AI was told to do (rules.WRITE_PROMPT) that code can verify.

A failed check doesn't stop the product: it's listed on the run page so someone can look at it before importing.
"""
import re
import unicodedata
from difflib import SequenceMatcher

from .claude_api import SubjectFacts, WriteItem, WrittenParts
from .descriptions import SEO_MAX, _surname, item_word, sport_value
from .rules import AUTHENTICITY_VALUES, SPORT_CODES

SIMILAR_NOTE = 0.8   # SequenceMatcher ratio at which two notes count as "nearly the same"

_COA = re.compile(r"\bCOA\b|certificate of authenticity", re.I)
_SIGNED_WORDS = re.compile(r"\b(?:autograph\w*|signed)\b", re.I)   # "hand-signed" too; not "unsigned"
_AUTH_WORDS = re.compile(r"\b(?:authenticat(?:ed|ion|ing)|authenticity|tamper-evident|money-back|guarantee[ds]?)\b",
                         re.I)                                     # not "authentic": a jersey type
_BANNED = ("serious collectors look for",)
_BRACKET = re.compile(r"\[[^\]]*\]")
_QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")
_BREAK = re.compile(r"[.!?]+\s+(?=[A-Z0-9\"“'])")
_ABBREVIATIONS = {"jr", "sr", "st", "mr", "mrs", "dr", "no", "vs", "mt", "ft", "inc", "co"}
_INITIALS = re.compile(r"(?:[A-Za-z]\.)+")


def _plain(text: str) -> str:
    """Lowercase without accents, so "Acuña" matches "Acuna"."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def sentence_count(text: str) -> int:
    """Sentences in text. Quoted inscriptions, initials ("T.J.") and abbreviations ("St.", "Jr.") don't end one."""
    text = _QUOTED.sub('""', text.strip())
    if not text:
        return 0
    n = 1
    for m in _BREAK.finditer(text):
        word = text[:m.start() + 1].split()[-1]
        if m.group().startswith(".") and (word.rstrip(".").lower() in _ABBREVIATIONS or _INITIALS.fullmatch(word)):
            continue
        n += 1
    return n


def _sentences(n: int) -> str:
    return f"{n} sentence{'' if n == 1 else 's'}"


def check_description(item: WriteItem, parts: WrittenParts, seo: str, people: list[str],
                      subjects: list[SubjectFacts], other_notes: list[str]) -> list[str]:
    """What looks wrong with one written description, as short lines for the run page ([] when nothing does).

    seo: the SEO title that will be used. people: the product's signers / players, in order.
    subjects: the facts the AI was given for this product. other_notes: notes of other products of the same people.
    """
    flags = []
    ai_text = [parts.sentence1, parts.call_to_action, parts.note]
    everything = " ".join(ai_text + [seo])

    if len(seo) > SEO_MAX:
        flags.append(f"SEO title is {len(seo)} characters (max {SEO_MAX})")
    for m in sorted({m.group().lower() for m in _COA.finditer(everything)}):
        flags.append(f"mentions {'COA' if m == 'coa' else 'certificate of authenticity'}")
    if item.kind != "signed" and _SIGNED_WORDS.search(" ".join([parts.sentence1, parts.call_to_action, seo])):
        flags.append("unsigned item is called signed or autographed")   # the note may say "signed with the Bills"
    if _AUTH_WORDS.search(" ".join(ai_text)):
        flags.append("mentions authentication or the guarantee (the store adds that sentence itself)")
    for phrase in _BANNED:
        if phrase in everything.lower():
            flags.append(f'uses "{phrase}"')
    for b in sorted(set(_BRACKET.findall(everything))):
        flags.append(f"placeholder {b} wasn't filled in")
    if not parts.call_to_action.strip():
        flags.append("no call to action")

    if item.kind in ("signed", "unsigned_player"):
        first = _plain(parts.sentence1)
        for name in people:
            if _plain(_surname(name)) not in first:
                flags.append(f"{_surname(name)} isn't named in the first sentence")

    word = item_word(item.product_type, item.title)
    if word:
        w = word.split()[-1].lower()
        times = len(re.findall(rf"\b{re.escape(w)}s?\b", parts.sentence1.lower()))
        if times > 1:
            flags.append(f'item type "{w}" is in the first sentence {"twice" if times == 2 else f"{times} times"}')

    n = sentence_count(parts.sentence1)
    if n > 1:
        flags.append(f"first sentence is {_sentences(n)}")
    n = sentence_count(parts.note)
    if not 2 <= n <= 3:
        flags.append(f"note is {_sentences(n)} (should be 2 to 3)")
    note = parts.note.lower()
    if any(SequenceMatcher(None, note, o.lower()).ratio() >= SIMILAR_NOTE for o in other_notes):
        flags.append("note is nearly the same as another description's note")

    a = item.authenticator
    if item.kind == "signed" and a:
        if a.lower() not in seo.lower():
            flags.append(f"SEO title doesn't name the authenticator ({a})")
        for other in AUTHENTICITY_VALUES:
            if other.lower() != a.lower() and re.search(rf"\b{other}\b", seo, re.I):
                flags.append(f"SEO title says {other} but the authenticator is {a}")

    sport = sport_value("", item.tags, item.title)
    for s in subjects:
        if not s.facts:
            flags.append(f"no facts found for {s.name}; the note may be vague or made up")
        plays = s.sport.lower()   # only athletes: an actor ("Entertainment") on a football helmet is fine
        if sport and any(w.lower() in plays for w in SPORT_CODES.values()) and sport.lower() not in plays:
            flags.append(f"research says {s.name}'s sport is {s.sport}, but the item is {sport}")
    return flags

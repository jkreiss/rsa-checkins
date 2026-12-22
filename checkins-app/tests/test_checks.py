from rsa_checkins.checks import check_description
from rsa_checkins.claude_api import Fact, SubjectFacts, WriteItem, WrittenParts

SIGNED = WriteItem(handle="h", title="Jim Kelly Autographed Buffalo Bills Jersey JSA", product_type="Autographed Football Jerseys",
                   tags="FB, NFL, Bills", kind="signed", authenticator="JSA", team="Buffalo Bills")
UNSIGNED = WriteItem(handle="u", title="Jim Kelly Buffalo Bills Nike Jersey", product_type="Football Jerseys",
                     tags="FB, NFL, Bills", kind="unsigned_player", authenticator="", team="Buffalo Bills")
KELLY = SubjectFacts(name="Jim Kelly", kind="person", status="retired", sport="Football", teams=["Buffalo Bills"],
                     current_team=None, facts=[Fact("Led the Bills to four Super Bowls.", "https://x.com")])

GOOD = WrittenParts(
    sentence1="This Jim Kelly autographed collectible is a Buffalo Bills blue jersey, hand-signed by the Hall of Fame quarterback.",
    call_to_action="A standout piece for any Bills fan.",
    note="Kelly led Buffalo to four straight Super Bowls. His no-huddle offense changed the game.",
    seo_title="",
)
GOOD_SEO = "Jim Kelly Autographed Buffalo Jersey - JSA Authentication"


def _check(parts=GOOD, item=SIGNED, seo=GOOD_SEO, people=("Jim Kelly",), subjects=(KELLY,), other_notes=()):
    return check_description(item, parts, seo, list(people), list(subjects), list(other_notes))


def _with(**changes):
    return WrittenParts(**{**GOOD.__dict__, **changes})


def test_good_description_has_no_flags():
    assert _check() == []


def test_long_seo_title():
    flags = _check(seo="x" * 71)
    assert any("SEO title is 71 characters" in f for f in flags)


def test_coa_mentioned():
    assert any("COA" in f for f in _check(_with(call_to_action="Comes with a COA.")))
    assert any("certificate of authenticity" in f for f in _check(_with(note="Kelly was great. It has a Certificate of Authenticity.")))


def test_unsigned_item_called_signed():
    parts = _with(sentence1="This Jim Kelly autographed Buffalo Bills Nike jersey is a fan favorite.")
    flags = _check(parts, item=UNSIGNED, seo="Jim Kelly Buffalo Bills Nike Jersey")
    assert any("unsigned" in f for f in flags)


def test_unsigned_note_may_say_signed_with_a_team():
    parts = _with(sentence1="This Buffalo Bills Nike jersey honors Jim Kelly.",
                  note="Kelly signed with the Bills in 1986. He led them to four Super Bowls.")
    assert _check(parts, item=UNSIGNED, seo="Jim Kelly Buffalo Bills Nike Jersey") == []


def test_unsigned_seo_with_autographed():
    flags = _check(_with(sentence1="This Buffalo Bills Nike jersey honors Jim Kelly."), item=UNSIGNED,
                   seo="Jim Kelly Autographed Buffalo Bills Nike Jersey")
    assert any("unsigned" in f for f in flags)


def test_authentication_in_ai_text():
    flags = _check(_with(call_to_action="Authenticated and backed by our money-back guarantee."))
    assert any("authentication" in f for f in flags)


def test_authentic_jersey_type_is_fine():
    parts = _with(sentence1="This Jim Kelly autographed collectible is an authentic Buffalo Bills jersey, hand-signed by the quarterback.")
    assert _check(parts) == []


def test_banned_phrase():
    flags = _check(_with(call_to_action="Serious collectors look for pieces like this."))
    assert any("serious collectors look for" in f for f in flags)


def test_player_missing_from_first_sentence():
    flags = _check(_with(sentence1="This autographed collectible is a Buffalo Bills jersey, hand-signed by the quarterback."))
    assert any("Kelly" in f and "first sentence" in f for f in flags)


def test_player_name_matches_without_accents():
    parts = _with(sentence1="This Ronald Acuna Jr. autographed collectible is a Braves jersey, hand-signed by the outfielder.")
    item = WriteItem("a", "Ronald Acuña Jr. Autographed Braves Jersey JSA", "Autographed Baseball Jerseys", "BS, MLB",
                     "signed", "JSA", "Atlanta Braves")
    acuna = SubjectFacts("Ronald Acuña Jr.", "person", "active", "Baseball", [], None, KELLY.facts)
    assert _check(parts, item=item, seo="Ronald Acuna Jr. Autographed Atlanta Jersey - JSA Authentication",
                  people=["Ronald Acuña Jr."], subjects=[acuna]) == []


def test_wrong_authenticator_in_seo():
    flags = _check(seo="Jim Kelly Autographed Buffalo Jersey - PSA Authentication")
    assert any("PSA" in f and "JSA" in f for f in flags)


def test_missing_authenticator_in_seo():
    flags = _check(seo="Jim Kelly Autographed Buffalo Jersey")
    assert any("JSA" in f for f in flags)


def test_first_sentence_too_long():
    parts = _with(sentence1="This Jim Kelly autographed collectible is a Bills jersey. It was hand-signed by the quarterback.")
    assert any("first sentence is 2 sentences" in f for f in _check(parts))


def test_abbreviations_and_quotes_are_not_sentence_breaks():
    parts = _with(sentence1='This T.J. Watt and Jim Kelly autographed collectible is a St. Louis jersey, inscribed "HOF 02. Go Bills!".',
                  note="Kelly played for the Bills. He made the Hall of Fame in 2002.")
    item = WriteItem("h", "T.J. Watt Jim Kelly Autographed Jersey", "Autographed Football Jerseys", "FB", "signed", "JSA", "")
    flags = _check(parts, item=item, people=["T.J. Watt", "Jim Kelly"], subjects=[KELLY])
    assert not any("sentence" in f for f in flags)


def test_note_too_short_or_long():
    assert any("note is 1 sentence" in f for f in _check(_with(note="Kelly was great.")))
    four = "Kelly was great. He won a lot. He played for Buffalo. He is in the Hall of Fame."
    assert any("note is 4 sentences" in f for f in _check(_with(note=four)))


def test_unfilled_bracket():
    parts = _with(sentence1="This Jim Kelly autographed [collectible term] is a Bills jersey, hand-signed by the quarterback.")
    assert any("[collectible term]" in f for f in _check(parts))


def test_item_type_twice():
    parts = _with(sentence1="This Jim Kelly autographed jersey is a Buffalo Bills blue jersey, hand-signed by the quarterback.")
    assert any("jersey" in f.lower() and "twice" in f for f in _check(parts))


def test_no_call_to_action():
    assert any("call to action" in f for f in _check(_with(call_to_action="")))


def test_note_nearly_same_as_another():
    flags = _check(other_notes=["Kelly led Buffalo to four straight Super Bowls. His no-huddle offense changed the game!"])
    assert any("nearly the same" in f for f in flags)


def test_different_note_is_fine():
    assert _check(other_notes=["Kelly starred at Miami before the USFL. He joined Buffalo in 1986."]) == []


def test_player_with_no_facts():
    empty = SubjectFacts("Jim Kelly", "person", "retired", "Football", [], None, [])
    assert any("no facts" in f and "Jim Kelly" in f for f in _check(subjects=[empty]))


def test_sport_mismatch():
    hoops = SubjectFacts("Jim Kelly", "person", "retired", "Basketball", [], None, KELLY.facts)
    assert any("Basketball" in f and "Football" in f for f in _check(subjects=[hoops]))


def test_sport_word_inside_longer_name_matches():
    american = SubjectFacts("Jim Kelly", "person", "retired", "American football", [], None, KELLY.facts)
    assert _check(subjects=[american]) == []


def test_non_athlete_on_a_sports_item_is_fine():
    actor = SubjectFacts("Jim Kelly", "person", "retired", "Entertainment", [], None, KELLY.facts)
    assert _check(subjects=[actor]) == []

"""``section-map/2`` (CPD-0058): the two corrected entries, and nothing else changed against ``section-map/1``."""

from __future__ import annotations

from coprepan import adoption
from coprepan import editorial_metadata as M


def test_the_two_corrections_and_no_other_difference():
    old, new = M.load_section_map(), M.load_section_map(adoption.SECTION_MAP_QUALIFIED)
    assert old.sha256 != new.sha256
    assert [code for code, _ in old.topics["infraestructura"]] == ["medtop:20000337"]
    assert [tuple(entry) for entry in new.topics["infraestructura"]] == [("medtop:04000000", "broadMatch")]
    assert old.placement_of["nuestra palabra"] == "opinion" and new.placement_of["nuestra palabra"] == "editorial"
    assert set(old.topics) == set(new.topics) and set(old.placement_of) == set(new.placement_of)
    assert [t for t in old.topics if old.topics[t] != new.topics[t]] == ["infraestructura"]
    assert [t for t in old.placement_of if old.placement_of[t] != new.placement_of[t]] == ["nuestra palabra"]
    assert (old.scope_of, old.country_of, old.outlet_scopes, old.not_mapped) == (new.scope_of, new.country_of, new.outlet_scopes, new.not_mapped)

"""The repairs of 2026-12-17 after the qualification waves qa-1 and qa-2: dead and duplicate channels are disabled, robots-named sitemaps are registered.

Offline: reads the tracked registry, policy and records only.
"""
from __future__ import annotations

import json
from pathlib import Path

from coprepan import canary_driver as D, candidate_filter, policy as P, registry as R

CHECKOUT = Path(__file__).resolve().parents[1]
REGISTRY = CHECKOUT / "config" / "outlet_registry.json"

# channel -> what the waves showed (acq1-20261217T164056479982Z-2a01dde62ab1, acq1-20261217T172142133931Z-0ee900555b11)
DISABLED_BY_THE_WAVES = {
    "bo_lostiempos:ch:rss_001": "404 in three waves",
    "cr_crhoy:ch:rss_001": "404",
    "mx_noroeste:ch:rss_r003": "404",
    "uy_el_telegrafo:ch:section_page_r001": "301 on a deep page",
    "uy_el_telegrafo:ch:sitemap_index_q001": "404 in qr-1 (named by robots.txt, answers 404)",
    "cr_el_observador:ch:section_page_r001": "deep page: the first page's articles",
    "cr_el_observador:ch:section_page_r002": "deep page: the first page's articles",
    "pr_es_noticia:ch:section_page_r001": "deep page: the first page's articles",
    "uy_diario_cambio:ch:section_page_r001": "deep page: the first page's articles",
    "uy_diario_cambio:ch:section_page_r002": "deep page: the first page's articles",
}


def test_the_channels_the_waves_showed_dead_or_duplicate_are_disabled_and_registered():
    disabled = set(P.load_policy()["disabled_channels"])
    registry = R.load_registry(REGISTRY)
    known = {channel["channel_id"] for outlet in registry.outlets.values() for channel in outlet["channels"]}
    assert set(DISABLED_BY_THE_WAVES) <= disabled and disabled <= known


def test_what_is_read_first_is_a_sitemap_where_the_feed_is_disabled_and_no_disabled_channel_is_selected():
    policy = P.load_policy()
    registry = R.load_registry(REGISTRY)
    rules = candidate_filter.load_rules()
    crhoy = D.select_channels(registry.resolve("cr_crhoy"), policy["disabled_channels"], 4, rules)
    assert "cr_crhoy:ch:rss_001" not in crhoy and crhoy[0].startswith("cr_crhoy:ch:sitemap")
    for outlet_id in {channel.split(":ch:")[0] for channel in DISABLED_BY_THE_WAVES}:
        selected = D.select_channels(registry.resolve(outlet_id), policy["disabled_channels"], 4, rules)
        assert selected and not set(selected) & set(DISABLED_BY_THE_WAVES), outlet_id


def test_the_added_sitemaps_are_on_registered_origins_and_were_named_by_the_outlets_own_robots_file():
    record = json.loads((CHECKOUT / "config" / "registry_review" / "qr1_amendment_2026-12-17.json").read_text(encoding="utf-8"))
    registry = R.load_registry(REGISTRY)
    assert record["schema"] == "coprepan-registry-amendment/v1" and record["gate"] == "O-11" and record["authority"]
    for change in record["amendments"]:
        outlet = registry.resolve(change["outlet_id"])
        for channel in change["add_channels"]:
            origin = "https://" + channel["url"].split("/")[2]
            assert origin in outlet["web_origins"], channel
            if channel["kind"].startswith("sitemap"):
                assert any(channel["url"] in item["claim"] for item in change["evidence"]), channel

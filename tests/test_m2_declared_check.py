"""The second reading of the objective publisher statements (METADATA2_AND_REUSE_DESIGN section 2)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location("m2_declared_check", Path(__file__).resolve().parents[1] / "scripts" / "m2_declared_check.py")
CHECK = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(CHECK)

PAGE = ('<html><head><meta property="article:section" content="Deportes">'
        '<script type="application/ld+json">{"@graph": [{"@type": "NewsArticle", "articleSection": ["Deportes", "Fútbol"],'
        ' "genre": "crónica"}, {"@type": "WebPage"}, {"@type": "BreadcrumbList", "itemListElement": ['
        '{"@type": "ListItem", "position": 1, "name": "Inicio"}, {"@type": "ListItem", "position": 2, "item": {"name": "Deportes"}}]}]}'
        '</script></head><body></body></html>')


def test_both_readings_agree_on_an_ordinary_page_and_a_page_type_is_no_article_type():
    assert CHECK.read(PAGE) == {"types": ["NewsArticle"], "genre": ["crónica"], "sections": ["Deportes", "Fútbol"],
                                "breadcrumb": ["Deportes", "Inicio"]}
    assert CHECK.differences(PAGE, "https://d.test/deportes/nota") == {}


def test_a_statement_only_one_reading_sees_is_reported():
    broken = PAGE.replace('<meta property="article:section" content="Deportes">', '<!-- <meta property="article:section" content="Ayer"> -->')
    assert CHECK.differences(broken, "https://d.test/nota").get("sections", {}).get("only_layer") == ["Ayer"]

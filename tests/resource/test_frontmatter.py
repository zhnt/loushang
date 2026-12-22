from __future__ import annotations


def test_frontmatter_parser_has_product_neutral_entrypoint() -> None:
    from loushang.harness.resources.frontmatter import parse_frontmatter

    result = parse_frontmatter("---\nname: review\n---\n\nRun review.")

    assert result.frontmatter == {"name": "review"}
    assert result.body == "Run review."

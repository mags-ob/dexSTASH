"""The link check (tools/check_links.py): a moved file's dangling links are found, and the repository has none."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_links", ROOT / "tools" / "check_links.py")
check_links = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_links)


def test_a_link_to_a_missing_file_is_reported(tmp_path):
    (tmp_path / "there.md").write_text("# There\n", encoding="utf-8")
    page = tmp_path / "page.md"
    page.write_text("[ok](there.md)\n[gone](moved.md#part)\n", encoding="utf-8")
    assert check_links.broken_links(page, tmp_path) == [(2, "moved.md#part")]


def test_web_links_anchors_and_code_blocks_are_not_checked(tmp_path):
    page = tmp_path / "page.md"
    page.write_text("[web](https://example.com) [here](#top)\n"
                    "```\n[in code](nowhere.md)\n```\n", encoding="utf-8")
    assert check_links.broken_links(page, tmp_path) == []


def test_every_link_in_the_repository_resolves():
    broken = [(p, n, link) for p in check_links.tracked_markdown(ROOT) if p.exists()
              for n, link in check_links.broken_links(p, ROOT)]
    assert broken == []

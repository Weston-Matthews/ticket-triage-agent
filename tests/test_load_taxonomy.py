import yaml
import pytest
from pydantic import ValidationError

import load_taxonomy as taxonomy_module
from load_taxonomy import Category, UrgencyLevel
from load_taxonomy import load_taxonomy as load_taxonomy_fn


def test_category_defaults():
    c = Category(id="c1", name="C1", description="desc")
    assert c.examples == []
    assert c.kb_articles == []
    assert c.owner_team == ""


@pytest.mark.parametrize("missing", ["id", "name", "description"])
def test_category_missing_required(missing):
    kwargs = {"id": "c1", "name": "C1", "description": "desc"}
    del kwargs[missing]
    with pytest.raises(ValidationError):
        Category(**kwargs)


def test_category_default_lists_not_shared():
    a = Category(id="a", name="A", description="d")
    b = Category(id="b", name="B", description="d")
    a.examples.append("x")
    a.kb_articles.append("kb")
    assert b.examples == []
    assert b.kb_articles == []


def test_category_to_prompt_line():
    c = Category(id="billing", name="Billing", description="Payment issues")
    assert c.to_prompt_line() == "- billing: Billing -- Payment issues"


def test_category_str_exact():
    c = Category(
        id="billing",
        name="Billing",
        description="Payment issues",
        examples=["invoice", "refund"],
        owner_team="Pay",
    )
    expected = (
        "[billing] Billing\n"
        "  Description: Payment issues\n"
        "  Examples: invoice, refund\n"
        "  Owner: Pay"
    )
    assert str(c) == expected


def test_category_str_no_examples():
    c = Category(id="api", name="API", description="API issues", owner_team="Eng")
    assert "Examples: --" in str(c)
    assert "[api] API" in str(c)
    assert "Description: API issues" in str(c)
    assert "Owner: Eng" in str(c)


def test_urgency_level_defaults():
    u = UrgencyLevel(id="low", rank=1, definition="Low priority")
    assert u.examples == []
    assert u.target_first_response == ""


@pytest.mark.parametrize("missing", ["id", "rank", "definition"])
def test_urgency_level_missing_required(missing):
    kwargs = {"id": "low", "rank": 1, "definition": "d"}
    del kwargs[missing]
    with pytest.raises(ValidationError):
        UrgencyLevel(**kwargs)


def test_urgency_level_rank_coerced_from_string():
    u = UrgencyLevel(id="low", rank="2", definition="d")
    assert u.rank == 2


def test_urgency_level_rank_invalid_raises():
    with pytest.raises(ValidationError):
        UrgencyLevel(id="low", rank="abc", definition="d")


def test_urgency_level_to_prompt_line():
    u = UrgencyLevel(id="high", rank=3, definition="Urgent issue")
    assert u.to_prompt_line() == "- high: Urgent issue"


def test_urgency_level_str_exact():
    u = UrgencyLevel(
        id="high",
        rank=3,
        definition="Something broken",
        examples=["outage", "down"],
        target_first_response="5m",
    )
    expected = (
        "[HIGH] (rank 3)\n"
        "  Something broken\n"
        "  Examples: outage, down\n"
        "  Target: 5m"
    )
    assert str(u) == expected


def test_urgency_level_str_no_examples():
    u = UrgencyLevel(id="low", rank=1, definition="Low priority")
    s = str(u)
    assert "[LOW] (rank 1)" in s
    assert "Examples: --" in s


def test_load_taxonomy_real_file():
    categories, urgency_levels = load_taxonomy_fn()

    assert isinstance(categories, list)
    assert isinstance(urgency_levels, list)

    assert [c.id for c in categories] == [
        "billing", "account_access", "integrations", "scheduling",
        "mobile_app", "data_import", "api", "general",
    ]
    assert [u.id for u in urgency_levels] == ["low", "medium", "high", "critical"]
    assert [u.rank for u in urgency_levels] == [1, 2, 3, 4]

    assert all(isinstance(c, Category) for c in categories)
    assert all(isinstance(u, UrgencyLevel) for u in urgency_levels)

    assert len({c.id for c in categories}) == len(categories)
    assert len({u.id for u in urgency_levels}) == len(urgency_levels)

    assert all(c.description.strip() for c in categories)
    assert all(c.owner_team.strip() for c in categories)


def _write_fake_taxonomy(tmp_path, monkeypatch, content):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "taxonomy.yaml").write_text(content, encoding="utf-8")
    monkeypatch.setattr(taxonomy_module, "__file__", str(tmp_path / "load_taxonomy.py"))


def test_load_taxonomy_minimal_valid(tmp_path, monkeypatch):
    _write_fake_taxonomy(
        tmp_path,
        monkeypatch,
        yaml.safe_dump({
            "categories": [{"id": "c1", "name": "C1", "description": "d"}],
            "urgency_levels": [{"id": "low", "rank": 1, "definition": "def"}],
        }),
    )
    categories, urgency_levels = load_taxonomy_fn()
    assert len(categories) == 1
    assert len(urgency_levels) == 1
    assert categories[0].id == "c1"
    assert categories[0].examples == []
    assert categories[0].owner_team == ""
    assert urgency_levels[0].rank == 1


def test_load_taxonomy_missing_categories_key(tmp_path, monkeypatch):
    _write_fake_taxonomy(
        tmp_path,
        monkeypatch,
        yaml.safe_dump({"urgency_levels": [{"id": "low", "rank": 1, "definition": "d"}]}),
    )
    with pytest.raises(KeyError):
        load_taxonomy_fn()


def test_load_taxonomy_missing_urgency_levels_key(tmp_path, monkeypatch):
    _write_fake_taxonomy(
        tmp_path,
        monkeypatch,
        yaml.safe_dump({"categories": [{"id": "c1", "name": "C1", "description": "d"}]}),
    )
    with pytest.raises(KeyError):
        load_taxonomy_fn()


def test_load_taxonomy_extra_key_ignored(tmp_path, monkeypatch):
    _write_fake_taxonomy(
        tmp_path,
        monkeypatch,
        yaml.safe_dump({
            "categories": [{"id": "c1", "name": "C1", "description": "d", "extra_key": "ignored"}],
            "urgency_levels": [],
        }),
    )
    categories, _ = load_taxonomy_fn()
    assert categories[0].id == "c1"
    assert not hasattr(categories[0], "extra_key")


def test_load_taxonomy_category_missing_description(tmp_path, monkeypatch):
    _write_fake_taxonomy(
        tmp_path,
        monkeypatch,
        yaml.safe_dump({
            "categories": [{"id": "c1", "name": "C1"}],
            "urgency_levels": [],
        }),
    )
    with pytest.raises(ValidationError):
        load_taxonomy_fn()


def test_load_taxonomy_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(taxonomy_module, "__file__", str(tmp_path / "load_taxonomy.py"))
    with pytest.raises(FileNotFoundError):
        load_taxonomy_fn()


def test_load_taxonomy_malformed_yaml(tmp_path, monkeypatch):
    _write_fake_taxonomy(tmp_path, monkeypatch, "categories: [\n  - broken: {\n")
    with pytest.raises(yaml.YAMLError):
        load_taxonomy_fn()

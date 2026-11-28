import json
from unittest.mock import MagicMock

import pytest

from utils.llm_utils import LLMOperator


@pytest.fixture
def llm_operator(monkeypatch) -> LLMOperator:
    monkeypatch.setattr("utils.llm_utils.genai.Client", MagicMock())
    return LLMOperator()


def test_format_recommended_items_filters_hallucinations_and_duplicates(llm_operator: LLMOperator):
    all_deals = [
        {"id": "101", "name": "Skyr Naturel", "current_price": 15.0},
        {"id": 202, "name": "Kyllingebryst", "current_price": 29.0},
    ]

    llm_json = json.dumps(
        {
            "deals": [
                {"id": "101", "name": "Skyr Naturel", "price": 15.0, "status": "Active", "reason": "High protein."},
                {"id": "999", "name": "Fake Product", "price": 9.0, "status": "Active", "reason": "Hallucinated."},
                {"id": 202, "name": "Kyllingebryst", "price": 29.0, "status": "Upcoming", "reason": "Lean meat."},
                {"id": "101", "name": "Skyr Naturel", "price": 15.0, "status": "Active", "reason": "Duplicate."},
            ]
        }
    )

    result = llm_operator.format_recommended_items(llm_json, all_deals)
    assert result == [all_deals[0], all_deals[1]]


def test_format_recommended_items_returns_empty_on_invalid_json(llm_operator: LLMOperator):
    all_deals = [{"id": "101", "name": "Skyr", "current_price": 15.0}]
    assert llm_operator.format_recommended_items("{not valid json", all_deals) == []


def test_compress_deals_to_json_strips_unused_fields(llm_operator: LLMOperator):
    deals = [
        {
            "id": "101",
            "store": "Lidl",
            "name": "Skyr",
            "current_price": 15.0,
            "normal_price": 22.0,
            "savings": 7.0,
            "package_size": "1 kg",
            "price_per_unit": "15.00 DKK/kg",
            "image_url": "https://example.com/skyr.jpg",
        }
    ]

    compressed = json.loads(llm_operator._compress_deals_to_json(deals))
    assert compressed == [
        {
            "id": "101",
            "name": "Skyr",
            "price": 15.0,
            "unit": "1 kg",
            "price_per_unit": "15.00 DKK/kg",
        }
    ]


def test_analyze_deals_with_llm_builds_prompt_with_exclusions(llm_operator: LLMOperator):
    mock_interaction = MagicMock()
    mock_interaction.output_text = '{"deals": []}'
    llm_operator.client.interactions.create.return_value = mock_interaction

    deals = [
        {
            "id": "101",
            "name": "Skyr",
            "current_price": 15.0,
            "package_size": "1 kg",
            "price_per_unit": "15.00 DKK/kg",
        }
    ]
    exclude_items = [{"id": "w1", "name": "Havregryn"}]

    result = llm_operator.analyze_deals_with_llm(deals=deals, mode="everyday", exclude_items=exclude_items)

    assert result == '{"deals": []}'
    llm_operator.client.interactions.create.assert_called_once()
    prompt_sent = llm_operator.client.interactions.create.call_args.kwargs["input"]
    assert "everyday household staples" in prompt_sent
    assert "ALREADY FOUND DEALS (DO NOT INCLUDE THESE):" in prompt_sent
    assert "Havregryn" in prompt_sent
    assert '"name": "Skyr"' in prompt_sent


def test_analyze_deals_with_llm_unknown_mode(llm_operator: LLMOperator):
    with pytest.raises(ValueError, match="Unsupported mode"):
        llm_operator.analyze_deals_with_llm(deals=[], mode="invalid_mode")

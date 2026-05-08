from agent import WELCOME_MESSAGE, build_store_instructions, lookup_catalog
from sheets_logger import CustomerLogEntry, build_sheet_row


def test_instructions_include_shop_welcome_and_prices() -> None:
    instructions = build_store_instructions()

    assert WELCOME_MESSAGE in instructions
    assert "Shoes range from 50 cedis to 300 cedis." in instructions
    assert "Bags range from 20 cedis to 200 cedis." in instructions
    assert "The shop sells bags, shoes, and wears." in instructions


def test_lookup_catalog_returns_bag_details() -> None:
    result = lookup_catalog("I want a handbag for an outing")

    assert "Bags:" in result
    assert "20 cedis to 200 cedis" in result
    assert "handbags" in result


def test_lookup_catalog_returns_default_summary_for_unknown_request() -> None:
    result = lookup_catalog("What do you sell there?")

    assert "shoes from 50 cedis to 300 cedis" in result
    assert "bags from 20 cedis to 200 cedis" in result


def test_sheet_row_contains_expected_owner_fields() -> None:
    row = build_sheet_row(
        CustomerLogEntry(
            caller_name="Ama",
            caller_reference="+233000000000",
            request_type="purchase_intent",
            product_category="bags",
            request_summary="Customer wants a medium travel bag and owner follow-up.",
            follow_up_needed="yes",
            call_status="captured_purchase_intent",
        )
    )

    assert row[1] == "Gert_ti collection"
    assert row[2] == "Ama"
    assert row[4] == "purchase_intent"
    assert row[5] == "bags"
    assert row[7] == "yes"
    assert row[8] == "captured_purchase_intent"

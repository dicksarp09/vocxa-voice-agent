from dashboard_data import build_dashboard_payload, parse_sheet_rows


def test_dashboard_payload_computes_metrics_from_sheet_rows() -> None:
    logs = parse_sheet_rows(
        [
            [
                "timestamp_utc",
                "shop_name",
                "caller_name",
                "caller_reference",
                "request_type",
                "product_category",
                "request_summary",
                "follow_up_needed",
                "call_status",
            ],
            [
                "2026-06-12T09:00:00+00:00",
                "Gert_ti collection",
                "Ama",
                "+233000000001",
                "purchase_intent",
                "bags",
                "Customer wants a medium travel bag.",
                "yes",
                "captured_purchase_intent",
            ],
            [
                "2026-06-12T09:05:00+00:00",
                "Gert_ti collection",
                "Kojo",
                "+233000000002",
                "pricing",
                "shoes",
                "Customer asked about shoe prices.",
                "no",
                "answered_general_question",
            ],
        ]
    )

    payload = build_dashboard_payload(logs)

    assert payload["metrics"]["total_calls"] == 2
    assert payload["metrics"]["success_rate"] == 100
    assert payload["metrics"]["needs_follow_up"] == 1
    assert payload["metrics"]["unique_customers"] == 2
    category_labels = {row["label"] for row in payload["charts"]["by_category"]}
    assert category_labels == {"Bags", "Shoes"}
    assert payload["conversations"][0]["date"] == "2026-06-12"
    assert payload["conversations"][0]["day"] == "Friday"
    assert payload["conversations"][0]["hour"] == "09:00"
    assert payload["conversations"][0]["time"] == "09:05"
    assert payload["customers"][0]["last_date"] == "2026-06-12"
    assert payload["charts"]["by_hour"][0]["label"] == "09:00"

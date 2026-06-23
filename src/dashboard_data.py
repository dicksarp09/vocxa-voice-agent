from __future__ import annotations

import os
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from sheets_logger import SHEET_COLUMNS, sheets_logging_configured


@dataclass(frozen=True)
class CustomerLog:
    timestamp_utc: str
    shop_name: str
    caller_name: str
    caller_reference: str
    request_type: str
    product_category: str
    request_summary: str
    follow_up_needed: str
    call_status: str


def read_customer_logs() -> list[CustomerLog]:
    if not sheets_logging_configured():
        return []

    private_key = os.environ["GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY"].replace("\\n", "\n")
    credentials = Credentials.from_service_account_info(
        {
            "type": "service_account",
            "client_email": os.environ["GOOGLE_SERVICE_ACCOUNT_EMAIL"],
            "private_key": private_key,
            "token_uri": "https://oauth2.googleapis.com/token",
        },
        scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"],
    )

    service = build("sheets", "v4", credentials=credentials)
    spreadsheet_id = os.environ["GOOGLE_SHEETS_SPREADSHEET_ID"]
    worksheet_name = os.environ["GOOGLE_SHEETS_WORKSHEET_NAME"].strip()
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=f"'{worksheet_name}'!A:I")
        .execute()
    )
    return parse_sheet_rows(result.get("values", []))


def parse_sheet_rows(rows: list[list[str]]) -> list[CustomerLog]:
    parsed: list[CustomerLog] = []

    for row in rows:
        if not row:
            continue
        if row[0] == SHEET_COLUMNS[0]:
            continue

        padded = [*row, *[""] * (len(SHEET_COLUMNS) - len(row))]
        parsed.append(
            CustomerLog(
                timestamp_utc=padded[0],
                shop_name=padded[1] or "Gert_ti collection",
                caller_name=padded[2] or "Unknown",
                caller_reference=padded[3] or "Unknown",
                request_type=normalize_label(padded[4] or "general_inquiry"),
                product_category=normalize_label(padded[5] or "unknown"),
                request_summary=padded[6] or "No summary provided",
                follow_up_needed=(padded[7] or "unknown").lower(),
                call_status=normalize_label(padded[8] or "unknown"),
            )
        )

    return sorted(parsed, key=lambda item: parse_timestamp(item.timestamp_utc), reverse=True)


def build_dashboard_payload(logs: list[CustomerLog]) -> dict[str, Any]:
    total_calls = len(logs)
    followups = [log for log in logs if log.follow_up_needed == "yes"]
    successful = [
        log
        for log in logs
        if log.call_status
        in {
            "answered_general_question",
            "captured_purchase_intent",
            "needs_owner_follow_up",
        }
    ]
    escalated = [log for log in logs if log.call_status == "needs_owner_follow_up"]
    purchase_intent = [log for log in logs if log.request_type == "purchase_intent"]

    request_counts = Counter(log.request_type for log in logs)
    category_counts = Counter(log.product_category for log in logs)
    status_counts = Counter(log.call_status for log in logs)
    caller_counts = Counter(log.caller_reference for log in logs)

    daily_counts = Counter(parse_timestamp(log.timestamp_utc).date().isoformat() for log in logs)
    trend = [
        {"label": label[5:], "value": daily_counts[label]}
        for label in sorted(daily_counts.keys())[-14:]
    ]
    day_counts = Counter(timestamp_parts(log.timestamp_utc)["day"] for log in logs)
    hour_counts = Counter(timestamp_parts(log.timestamp_utc)["hour"] for log in logs)

    customers = build_customer_rows(logs)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "configured": sheets_logging_configured(),
        "metrics": {
            "total_calls": total_calls,
            "successful_answers": len(successful),
            "success_rate": percent(len(successful), total_calls),
            "needs_follow_up": len(followups),
            "escalations": len(escalated),
            "purchase_intent": len(purchase_intent),
            "unique_customers": len(customers),
            "repeat_customers": sum(1 for count in caller_counts.values() if count > 1),
        },
        "charts": {
            "calls_over_time": trend,
            "by_day": counter_rows(day_counts),
            "by_hour": counter_rows(hour_counts),
            "by_category": counter_rows(category_counts),
            "by_request_type": counter_rows(request_counts),
            "by_status": counter_rows(status_counts),
        },
        "conversations": [serialize_log(log) for log in logs[:25]],
        "customers": customers,
        "faq_insights": build_faq_insights(logs),
        "revenue": build_revenue_proxy(logs),
    }


def build_customer_rows(logs: list[CustomerLog]) -> list[dict[str, Any]]:
    grouped: dict[str, list[CustomerLog]] = {}
    for log in logs:
        grouped.setdefault(log.caller_reference, []).append(log)

    customers = []
    for caller_reference, rows in grouped.items():
        latest = max(rows, key=lambda item: parse_timestamp(item.timestamp_utc))
        latest_parts = timestamp_parts(latest.timestamp_utc)
        customers.append(
            {
                "caller_name": latest.caller_name,
                "caller_reference": caller_reference,
                "last_request": latest.request_summary,
                "product_category": latest.product_category,
                "request_type": latest.request_type,
                "total_calls": len(rows),
                "follow_up_needed": latest.follow_up_needed,
                "last_seen": latest.timestamp_utc,
                "last_date": latest_parts["date"],
                "last_day": latest_parts["day"],
                "last_hour": latest_parts["hour"],
                "last_time": latest_parts["time"],
            }
        )

    return sorted(customers, key=lambda item: item["last_seen"], reverse=True)


def build_faq_insights(logs: list[CustomerLog]) -> list[dict[str, Any]]:
    templates = {
        "pricing": "How much does it cost?",
        "availability": "Is this item available?",
        "delivery": "Can it be delivered?",
        "purchase_intent": "How can I buy this item?",
        "general_inquiry": "What do you sell?",
    }
    counts = Counter(log.request_type for log in logs)
    return [
        {"question": templates.get(request_type, title_case(request_type)), "views": count}
        for request_type, count in counts.most_common(5)
    ]


def build_revenue_proxy(logs: list[CustomerLog]) -> dict[str, Any]:
    purchase_logs = [log for log in logs if log.request_type == "purchase_intent"]
    bag_requests = [log for log in purchase_logs if log.product_category == "bags"]
    shoe_requests = [log for log in purchase_logs if log.product_category == "shoes"]
    return {
        "opportunities": len(purchase_logs),
        "bag_requests": len(bag_requests),
        "shoe_requests": len(shoe_requests),
        "note": "Revenue is estimated from purchase-intent logs until checkout is connected.",
    }


def counter_rows(counter: Counter[str]) -> list[dict[str, Any]]:
    return [
        {"label": title_case(label), "value": value}
        for label, value in counter.most_common()
    ]


def serialize_log(log: CustomerLog) -> dict[str, Any]:
    return {
        **asdict(log),
        **timestamp_parts(log.timestamp_utc),
    }


def timestamp_parts(value: str) -> dict[str, str]:
    timestamp = parse_timestamp(value).astimezone(timezone.utc)
    if timestamp == datetime.min.replace(tzinfo=timezone.utc):
        return {
            "date": "Unknown",
            "day": "Unknown",
            "hour": "Unknown",
            "time": "Unknown",
        }

    return {
        "date": timestamp.date().isoformat(),
        "day": timestamp.strftime("%A"),
        "hour": timestamp.strftime("%H:00"),
        "time": timestamp.strftime("%H:%M"),
    }


def normalize_label(value: str) -> str:
    return value.strip().lower().replace(" ", "_") or "unknown"


def title_case(value: str) -> str:
    return value.replace("_", " ").strip().title()


def percent(part: int, whole: int) -> int:
    if whole <= 0:
        return 0
    return round((part / whole) * 100)


def parse_timestamp(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)

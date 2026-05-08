import os
from dataclasses import dataclass
from datetime import datetime, timezone

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

SHEET_COLUMNS = (
    "timestamp_utc",
    "shop_name",
    "caller_name",
    "caller_reference",
    "request_type",
    "product_category",
    "request_summary",
    "follow_up_needed",
    "call_status",
)


@dataclass(frozen=True)
class CustomerLogEntry:
    caller_name: str
    caller_reference: str
    request_type: str
    product_category: str
    request_summary: str
    follow_up_needed: str
    call_status: str


def sheets_logging_configured() -> bool:
    return all(
        (
            os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID"),
            os.getenv("GOOGLE_SHEETS_WORKSHEET_NAME"),
            os.getenv("GOOGLE_SERVICE_ACCOUNT_EMAIL"),
            os.getenv("GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY"),
        )
    )


def build_sheet_row(entry: CustomerLogEntry) -> list[str]:
    return [
        datetime.now(timezone.utc).isoformat(),
        "Gert_ti collection",
        entry.caller_name,
        entry.caller_reference,
        entry.request_type,
        entry.product_category,
        entry.request_summary,
        entry.follow_up_needed,
        entry.call_status,
    ]


def append_customer_log(entry: CustomerLogEntry) -> str:
    if not sheets_logging_configured():
        return (
            "Google Sheets logging is not configured yet. "
            "Set the spreadsheet id, worksheet name, service account email, and private key."
        )

    private_key = os.environ["GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY"].replace("\\n", "\n")
    credentials = Credentials.from_service_account_info(
        {
            "type": "service_account",
            "client_email": os.environ["GOOGLE_SERVICE_ACCOUNT_EMAIL"],
            "private_key": private_key,
            "token_uri": "https://oauth2.googleapis.com/token",
        },
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )

    service = build("sheets", "v4", credentials=credentials)
    spreadsheet_id = os.environ["GOOGLE_SHEETS_SPREADSHEET_ID"]
    worksheet_name = os.environ["GOOGLE_SHEETS_WORKSHEET_NAME"].strip()

    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f"'{worksheet_name}'!A:I",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={
            "values": [build_sheet_row(entry)],
        },
    ).execute()

    return "Customer request logged to Google Sheets."

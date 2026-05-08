Perfect. Then you’re already 80% done.

You just need to enable the Google Sheets API inside your existing project.

Go here directly:

[Google Sheets API Enable Page](https://console.cloud.google.com/apis/library/sheets.googleapis.com?utm_source=chatgpt.com)

Make sure your selected project is:

```txt
gen-lang-client-0054427164
```

Then:

* Click `Enable`

That’s it for Sheets API.

---

Since you already added:

* Google Drive API
* Gmail API

you probably already have:

* a service account
* credentials JSON

If not:

---

# Create Service Account

Go to:

[Google Cloud Credentials](https://console.cloud.google.com/apis/credentials?utm_source=chatgpt.com)

Then:

* Create Credentials
* Service Account

Name:

```txt
voice-agent-sheets
```

After creation:

* Open it
* Keys
* Add Key
* JSON

Download the JSON.

---

# Extract Your Values

From the JSON:

## GOOGLE_SERVICE_ACCOUNT_EMAIL

```json
"client_email": "xxxxx@xxxxx.iam.gserviceaccount.com"
```

Example:

```env
GOOGLE_SERVICE_ACCOUNT_EMAIL=voice-agent-sheets@gen-lang-client-0054427164.iam.gserviceaccount.com
```

---

## GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY

```json
"private_key": "-----BEGIN PRIVATE KEY-----\n...."
```

Put the whole thing in `.env`

Example:

```env
GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nABC...\n-----END PRIVATE KEY-----\n"
```

---

# Create the Spreadsheet

Create a normal Google Sheet.

Example:

```txt
Voice Agent Logs
```

---

# IMPORTANT: Share the Sheet

Open the sheet → Share → add:

```txt
voice-agent-sheets@gen-lang-client-0054427164.iam.gserviceaccount.com
```

Give Editor access.

Without this, your backend cannot access the sheet.

---

# Get Spreadsheet ID

From:

```txt
https://docs.google.com/spreadsheets/d/1abcXYZ123/edit#gid=0
```

Use:

```env
GOOGLE_SHEETS_SPREADSHEET_ID=1abcXYZ123
```

---

# Worksheet Name

Bottom tab name:

```env
GOOGLE_SHEETS_WORKSHEET_NAME=Calls
```

---

# Final Environment Variables

```env
GOOGLE_SHEETS_SPREADSHEET_ID=1abcXYZ123

GOOGLE_SHEETS_WORKSHEET_NAME=Calls

GOOGLE_SERVICE_ACCOUNT_EMAIL=voice-agent-sheets@gen-lang-client-0054427164.iam.gserviceaccount.com

GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nABC...\n-----END PRIVATE KEY-----\n"
```

---

# Quick sanity test

Before integrating into your voice agent, run a standalone script:

```python
worksheet.append_row([
    "Test User",
    "+233XXXXXXXXX",
    "Hello from AI agent"
])
```

If that works:

* auth is correct
* permissions are correct
* sheet access is correct

Then integrate into your call pipeline.

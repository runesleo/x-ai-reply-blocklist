#!/usr/bin/env python3
"""Validate data/blocklist.json and data/blocklist.csv.

Usage: python3 scripts/validate.py

Checks that both files parse, match row by row, follow the schema described in
README.md, keep `totals` in sync with the rows, link evidence to the listed
account's own posts, and contain no raw contact details. Uses only the Python 3
standard library. Exits 1 and lists every problem found, or exits 0.
"""

import csv
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "data" / "blocklist.json"
CSV_PATH = ROOT / "data" / "blocklist.csv"
JSON_NAME = "data/blocklist.json"
CSV_NAME = "data/blocklist.csv"

SCHEMA_VERSION = 1
TOP_LEVEL_FIELDS = (
    "schema_version",
    "batch",
    "updated_date",
    "observed_date",
    "timezone",
    "sample",
    "accounts",
    "totals",
)
FIELDS = (
    "username",
    "user_id",
    "category",
    "verified",
    "evidence_summary",
    "added_date",
    "status",
    "evidence_urls",
    "batch",
    "source",
)
CATEGORIES = (
    "high_frequency_template_replies",
    "associated_affiliate_replies",
    "affiliate_promotional_replies",
    "ai_generation_trace_replies",
)
STATUSES = ("blocked_by_maintainer", "listed_not_blocked")
SOURCES = ("runes_leo_replies", "same_network_public_trace")
TOTALS_FIELDS = (
    "accounts",
    "verified_accounts",
    "verified_share",
    "by_batch",
    "by_category",
    "by_source",
    "by_status",
)

# Batch 1 was recorded with X's username-free /i/web/status/ permalinks. Later
# batches must use x.com/<username>/status/<id> so the author can be checked.
LEGACY_PERMALINK_BATCHES = ("2026-12-30-v1",)

USERNAME_RE = re.compile(r"[A-Za-z0-9_]{1,15}")
USER_ID_RE = re.compile(r"[1-9][0-9]*")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
BATCH_RE = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})-v([1-9][0-9]*)")
EVIDENCE_URL_RE = re.compile(
    r"https://x\.com/(i/web|[A-Za-z0-9_]{1,15})/status/([1-9][0-9]*)"
)

# These fields already have strict formats above, and usernames or status IDs
# can look like QQ numbers or handles, so the contact patterns skip them.
STRUCTURED_FIELDS = ("username", "user_id", "evidence_urls")

# Full-width forms and the ideographic space map one-to-one onto ASCII, so
# match positions in the normalized text still point into the original.
FULLWIDTH_TO_ASCII = {code: code - 0xFEE0 for code in range(0xFF01, 0xFF5F)}
FULLWIDTH_TO_ASCII[0x3000] = 0x20

_BEFORE = r"(?<![A-Za-z0-9_])"
_AFTER = r"(?![A-Za-z0-9_])"
_BRACKET = r"""[(\[【「『《〔<"'“‘]"""
# Every \s* below directly follows a required token. Stacking optional \s*
# makes a keyword followed by many spaces backtrack exponentially.
_SUFFIX = r"\ufe0f?(?:\s*(?:号码|号|账号|群号|群|频道|ID))?(?:\s*(?:为|是))?"
_SEP = rf"\s*(?::\s*)?(?:{_BRACKET}\s*)?"
_NOT_DATE = r"(?![0-9]{4}-[0-9]{1,2}-[0-9]{1,2})"
# A bare five-digit number before 人 or 名 is a member count, as in "群（12000 人）".
# IDs followed by words such as 名额 or 人工客服 still count.
_NOT_COUNT = r"(?!(?<=(?<![A-Za-z0-9_-])[0-9]{5})\s*[人名])"
_ID = rf"{_NOT_DATE}[A-Za-z0-9][A-Za-z0-9_-]{{4,31}}(?![A-Za-z0-9_-]){_NOT_COUNT}"
# A word after a Chinese keyword counts as a value unless it names a platform,
# as in "微信 Telegram 等联系方式".
_VALUE = rf"{_SUFFIX}{_SEP}@?(?!(?:wechat|weixin|telegram|whatsapp|discord|twitter){_AFTER}){_ID}"
# After a Latin keyword the value needs ':', '@', a digit or '_', so English
# prose such as "Telegram channel" is not flagged.
_STRICT_VALUE = (
    rf"{_SUFFIX}(?:\s*:\s*(?:{_BRACKET}\s*)?@?{_ID}"
    rf"|\s*(?:{_BRACKET}\s*)?@{_ID}"
    rf"|\s*(?:{_BRACKET}\s*)?(?=[A-Za-z0-9_-]{{0,31}}[0-9_]){_ID})"
)

CONTACT_PATTERNS = {
    "email address": [
        r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,24}",
    ],
    "phone number": [
        r"(?<![0-9])(?:\+?86[\s-]?)?1[3-9][0-9](?:[\s-]?[0-9]{4}){2}(?![0-9])",
        r"(?<![0-9A-Za-z])\+[1-9](?![\s().-]*[0-9]{4}-[0-9]{1,2}-[0-9]{1,2})"
        r"(?:[\s().-]{0,2}[0-9]){7,14}(?![0-9])",
        rf"(?:电话|手机|📞|☎|{_BEFORE}(?:tel|phone|whatsapp){_AFTER}){_SUFFIX}{_SEP}"
        rf"{_NOT_DATE}\+?[0-9](?:[\s().-]{{0,2}}[0-9]){{6,}}",
    ],
    "QQ number": [
        rf"(?:扣扣|企鹅|🐧|{_BEFORE}q{{1,2}}(?![A-Za-z_])){_SUFFIX}{_SEP}"
        rf"[1-9][0-9]{{4,11}}(?![0-9]){_NOT_COUNT}",
    ],
    "WeChat ID": [
        rf"(?:微信|威信|薇信|徽信|v信|绿泡泡|(?:加|\+|➕)\s*v{_AFTER}){_VALUE}",
        rf"{_BEFORE}(?:wechat|weixin|vx|wx){_AFTER}{_STRICT_VALUE}",
    ],
    "Telegram handle or link": [
        r"(?<![A-Za-z0-9.-])(?:t|telegram)\.(?:me|dog)/[A-Za-z0-9_+]",
        r"tg://",
        rf"(?:电报|飞机|✈){_VALUE}",
        rf"{_BEFORE}(?:telegram|tg){_AFTER}{_STRICT_VALUE}",
    ],
    "invite code or referral link": [
        rf"(?:邀请码|推荐码|返佣码|注册码|优惠码){_VALUE}",
        rf"{_BEFORE}(?:invite|invitation|referral|ref|promo|affiliate)[\s_-]?"
        rf"(?:code|id){_AFTER}{_STRICT_VALUE}",
        r"[?&](?:ref|r|rcode|code|invite|inviter|invitation|referral|referrer"
        r"|aff|affiliate|promo|clac|vip|channel)(?:_?(?:code|id))?=",
        r"/(?:invite|invitation|referral|ref|join|signup|register)/[A-Za-z0-9_-]{4,}",
    ],
    "link": [
        r"https?://|www\.",
        r"(?<![A-Za-z0-9_.@-])(?:[A-Za-z0-9-]+\.)+"
        r"(?:com|net|org|io|ly|cn|me|ee|co|gg|app|xyz|vip|top|cc|info|link)/[^\s/]",
    ],
}
CONTACT_PATTERNS = {
    kind: re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)
    for kind, patterns in CONTACT_PATTERNS.items()
}
NAME_RE = re.compile(r"[A-Za-z0-9_]{1,40}")
CONTACT_HINT = (
    "Free text must not contain contact details, invite codes or links. Describe them without "
    "the value, e.g. 「与另外 2 个账号共用同一公开简介联系方式」, and put evidence links in "
    "evidence_urls (see README.md)."
)


def contact_spans(text):
    """Return {kind: [(start, end), ...]} for substrings that look like contact details."""
    text = text.translate(FULLWIDTH_TO_ASCII)
    found = {}
    for kind, pattern in CONTACT_PATTERNS.items():
        spans = [match.span() for match in pattern.finditer(text)]
        if spans:
            found[kind] = spans
    return found


def show_names(names):
    """Field names for messages; names that are not plain identifiers or look like contact details stay hidden."""
    return ", ".join(
        name if NAME_RE.fullmatch(name) and not contact_spans(name) else "<hidden name>"
        for name in names
    )


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {show_names([key])}")
        result[key] = value
    return result


def load_json(errors):
    """Return the top-level JSON object, or None after recording why it is unusable."""
    try:
        with JSON_PATH.open(encoding="utf-8") as f:
            document = json.load(f, object_pairs_hook=reject_duplicate_keys)
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{JSON_NAME}: cannot read file: {exc}")
        return None
    except (ValueError, RecursionError) as exc:
        errors.append(f"{JSON_NAME}: invalid JSON: {exc}")
        return None
    if not isinstance(document, dict):
        errors.append(f"{JSON_NAME}: the top level must be an object")
        return None
    return document


def load_csv(errors):
    """Return [(line_number, row), ...] including the header, or None."""
    try:
        with CSV_PATH.open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f, strict=True)
            records = []
            try:
                for row in reader:
                    records.append((reader.line_num, row))
            except csv.Error as exc:
                errors.append(f"{CSV_NAME} line {reader.line_num}: invalid CSV: {exc}")
                return None
            return records
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{CSV_NAME}: cannot read file: {exc}")
    return None


def parse_date(value):
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def parse_batch(value):
    """Return N for a batch named YYYY-MM-DD-vN, or None."""
    match = BATCH_RE.fullmatch(value) if isinstance(value, str) else None
    if match is None or parse_date(match.group(1)) is None:
        return None
    return int(match.group(2))


def is_valid_username(value):
    return isinstance(value, str) and USERNAME_RE.fullmatch(value) is not None


def account_label(index, account):
    label = f"{JSON_NAME} accounts[{index}]"
    if isinstance(account, dict) and is_valid_username(account.get("username")):
        label += f" @{account['username']}"
    return label


def row_label(line, row):
    label = f"{CSV_NAME} line {line}"
    if row and is_valid_username(row[0]):
        label += f" @{row[0]}"
    return label


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def check_document(document, errors):
    """Check the JSON document and return its account list, or None."""
    for key in TOP_LEVEL_FIELDS:
        if key not in document:
            errors.append(f"{JSON_NAME}: missing top-level field {key!r}")
    if "schema_version" in document and document["schema_version"] != SCHEMA_VERSION:
        errors.append(
            f"{JSON_NAME}: schema_version must be {SCHEMA_VERSION}; "
            "update scripts/validate.py together with any schema change"
        )
    accounts = document.get("accounts")
    if not isinstance(accounts, list):
        errors.append(f"{JSON_NAME}: accounts must be a list")
        return None
    check_accounts(accounts, errors)
    check_totals(document.get("totals"), accounts, errors)
    check_metadata(document, accounts, errors)
    return accounts


def check_accounts(accounts, errors):
    first_user_id = {}
    first_username = {}
    first_status = {}
    for index, account in enumerate(accounts):
        where = account_label(index, account)
        if not isinstance(account, dict):
            errors.append(f"{where}: each account must be an object")
            continue

        missing = [field for field in FIELDS if field not in account]
        unknown = sorted(set(account) - set(FIELDS))
        if missing:
            errors.append(f"{where}: missing field(s): {', '.join(missing)}")
        if unknown:
            errors.append(f"{where}: unknown field(s): {show_names(unknown)}")

        username = account.get("username")
        if not is_valid_username(username):
            errors.append(f"{where}: username must be 1-15 letters, digits or underscores, without @")
            username = None
        elif username.lower() in first_username:
            errors.append(
                f"{where}: username duplicates accounts[{first_username[username.lower()]}] "
                "(usernames are compared case-insensitively)"
            )
        else:
            first_username[username.lower()] = index

        user_id = account.get("user_id")
        if not (isinstance(user_id, str) and USER_ID_RE.fullmatch(user_id)):
            errors.append(f"{where}: user_id must be a JSON string of digits, e.g. \"1234567890\"")
        elif user_id in first_user_id:
            errors.append(f"{where}: user_id duplicates accounts[{first_user_id[user_id]}]")
        else:
            first_user_id[user_id] = index

        for field, allowed in (("category", CATEGORIES), ("status", STATUSES), ("source", SOURCES)):
            if account.get(field) not in allowed:
                errors.append(f"{where}: {field} must be one of: {', '.join(allowed)}")

        if not isinstance(account.get("verified"), bool):
            errors.append(f"{where}: verified must be true or false")

        summary = account.get("evidence_summary")
        if not (isinstance(summary, str) and summary.strip()):
            errors.append(f"{where}: evidence_summary must be a non-empty string")

        if parse_date(account.get("added_date")) is None:
            errors.append(f"{where}: added_date must be a date written as YYYY-MM-DD")

        if parse_batch(account.get("batch")) is None:
            errors.append(f"{where}: batch must look like YYYY-MM-DD-vN, e.g. 2026-12-30-v3")

        check_evidence_urls(where, index, account, username, first_status, errors)


def check_evidence_urls(where, index, account, username, first_status, errors):
    urls = account.get("evidence_urls")
    if not isinstance(urls, list) or not urls:
        errors.append(f"{where}: evidence_urls must be a non-empty list of links")
        return
    for position, url in enumerate(urls):
        match = EVIDENCE_URL_RE.fullmatch(url) if isinstance(url, str) else None
        if match is None:
            errors.append(
                f"{where}: evidence_urls[{position}] must be https://x.com/<username>/status/<id> "
                "with nothing after the id"
            )
            continue
        author, status_id = match.groups()
        if author == "i/web":
            if account.get("batch") not in LEGACY_PERMALINK_BATCHES:
                errors.append(
                    f"{where}: evidence_urls[{position}] uses /i/web/status/; "
                    "link to https://x.com/<username>/status/<id> instead"
                )
        elif username is not None and author.lower() != username.lower():
            errors.append(f"{where}: evidence_urls[{position}] is a post by @{author}, not @{username}")
        if status_id in first_status:
            errors.append(
                f"{where}: evidence_urls[{position}] repeats a post already listed in {first_status[status_id]}"
            )
        else:
            first_status[status_id] = f"accounts[{index}]"


def check_totals(totals, accounts, errors):
    where = f"{JSON_NAME} totals"
    if not isinstance(totals, dict):
        errors.append(f"{where}: must be an object")
        return
    rows = [account for account in accounts if isinstance(account, dict)]
    verified = sum(1 for account in rows if account.get("verified") is True)

    # Only valid values are counted, so messages never repeat free text from a bad row.
    def count(field, is_valid):
        return dict(Counter(a[field] for a in rows if is_valid(a.get(field))))

    expected = {
        "accounts": len(accounts),
        "verified_accounts": verified,
        "by_batch": count("batch", lambda value: parse_batch(value) is not None),
        "by_category": count("category", lambda value: value in CATEGORIES),
        "by_source": count("source", lambda value: value in SOURCES),
        "by_status": count("status", lambda value: value in STATUSES),
    }
    unknown = sorted(set(totals) - set(TOTALS_FIELDS))
    if unknown:
        errors.append(f"{where}: unknown field(s): {show_names(unknown)}")
    for key, want in expected.items():
        found = totals.get(key)
        if key not in totals:
            errors.append(f"{where}.{key} is missing; expected {dump(want)}")
        elif same_counts(found, want):
            continue
        elif isinstance(want, int) and type(found) is int:
            errors.append(f"{where}.{key} is {found}, expected {want}")
        else:
            errors.append(f"{where}.{key} does not match the accounts; expected {dump(want)}")

    share = verified / len(accounts) if accounts else 0
    found = totals.get("verified_share")
    # Stored rounded to 4 decimals, so allow half a unit in the last place.
    if "verified_share" not in totals:
        errors.append(f"{where}.verified_share is missing; expected {round(share, 4)}")
    elif not (is_number(found) and abs(found - share) <= 0.00005 + 1e-9):
        shown = dump(found) if is_number(found) else "not a number"
        errors.append(
            f"{where}.verified_share is {shown}, expected {round(share, 4)} "
            "(verified_accounts / accounts)"
        )


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def same_counts(found, want):
    if isinstance(want, int):
        return type(found) is int and found == want
    return (
        isinstance(found, dict)
        and all(type(value) is int for value in found.values())
        and found == want
    )


def check_metadata(document, accounts, errors):
    updated = parse_date(document.get("updated_date"))
    if "updated_date" in document and updated is None:
        errors.append(f"{JSON_NAME}: updated_date must be a date written as YYYY-MM-DD")
    if "observed_date" in document and parse_date(document.get("observed_date")) is None:
        errors.append(f"{JSON_NAME}: observed_date must be a date written as YYYY-MM-DD")

    rows = [account for account in accounts if isinstance(account, dict)]
    added = [d for d in (parse_date(a.get("added_date")) for a in rows) if d]
    if updated and added and max(added) > updated:
        errors.append(
            f"{JSON_NAME}: updated_date {updated} is earlier than the newest added_date {max(added)}"
        )

    batch = document.get("batch")
    numbers = [n for n in (parse_batch(a.get("batch")) for a in rows) if n]
    if "batch" not in document:
        return
    if type(batch) is not int or batch < 1:
        errors.append(f"{JSON_NAME}: batch must be a positive integer (the latest batch number)")
    elif numbers and batch < max(numbers):
        errors.append(f"{JSON_NAME}: batch is {batch}, but accounts include batch v{max(numbers)}")


def check_csv_shape(records, errors):
    """Return the CSV data rows if the header and every row are well formed, or None."""
    if not records:
        errors.append(f"{CSV_NAME}: file is empty")
        return None
    header = records[0][1]
    if header and header[0].startswith("\ufeff"):
        errors.append(f"{CSV_NAME}: starts with a byte order mark (BOM); save it as UTF-8 without BOM")
        return None
    if tuple(header) != FIELDS:
        errors.append(f"{CSV_NAME}: header must be exactly: {','.join(FIELDS)}")
        return None
    data_rows = records[1:]
    well_formed = True
    for line, row in data_rows:
        if not row:
            errors.append(f"{CSV_NAME} line {line}: blank line")
            well_formed = False
        elif len(row) != len(FIELDS):
            errors.append(f"{row_label(line, row)}: expected {len(FIELDS)} fields, found {len(row)}")
            well_formed = False
    return data_rows if well_formed else None


def csv_form(value):
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return ""
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value)


def check_parity(accounts, data_rows, errors):
    if len(data_rows) != len(accounts):
        json_names = {
            a["username"] for a in accounts if isinstance(a, dict) and is_valid_username(a.get("username"))
        }
        csv_names = {row[0] for _, row in data_rows if is_valid_username(row[0])}
        message = f"{CSV_NAME} has {len(data_rows)} rows but {JSON_NAME} has {len(accounts)} accounts"
        only_json = sorted(json_names - csv_names)
        only_csv = sorted(csv_names - json_names)
        if only_json:
            message += f"; only in JSON: {', '.join('@' + n for n in only_json)}"
        if only_csv:
            message += f"; only in CSV: {', '.join('@' + n for n in only_csv)}"
        errors.append(message)
        return
    for index, ((line, row), account) in enumerate(zip(data_rows, accounts)):
        if not isinstance(account, dict):
            continue
        differing = [
            field for field, value in zip(FIELDS, row) if value != csv_form(account.get(field))
        ]
        if differing:
            verb = "differs" if len(differing) == 1 else "differ"
            message = f"{row_label(line, row)}: {', '.join(differing)} {verb} from {JSON_NAME} accounts[{index}]"
            if "evidence_urls" in differing:
                message += " (in CSV, evidence_urls are joined with single spaces)"
            errors.append(message)


def iter_strings(value, path):
    """Yield (label, text) for every string and object key in value, without recursion."""
    stack = [(path, value)]
    while stack:
        path, value = stack.pop()
        if isinstance(value, str):
            yield path, value
        elif isinstance(value, dict):
            for key, item in reversed(list(value.items())):
                label = f"{path}.{show_names([key])}"
                stack.append((label, item))
                stack.append((f"{label} (field name)", key))
        elif isinstance(value, list):
            for index, item in reversed(list(enumerate(value))):
                stack.append((f"{path}[{index}]", item))


def json_free_text(document):
    for key, value in document.items():
        label = f"{JSON_NAME} {show_names([key])}"
        yield f"{label} (field name)", key
        if key != "accounts" or not isinstance(value, list):
            yield from iter_strings(value, label)
            continue
        for index, account in enumerate(value):
            where = account_label(index, account)
            if not isinstance(account, dict):
                yield from iter_strings(account, where)
                continue
            for field, item in account.items():
                label = f"{where} {show_names([field])}"
                yield f"{label} (field name)", field
                if field not in STRUCTURED_FIELDS:
                    yield from iter_strings(item, label)


def csv_free_text(data_rows):
    for line, row in data_rows:
        for field, value in zip(FIELDS, row):
            if field not in STRUCTURED_FIELDS:
                yield f"{row_label(line, row)} {field}", value


def check_contact_details(document, data_rows, errors):
    """Report raw contact details by position only, so CI logs do not repeat them."""
    texts = []
    if isinstance(document, dict):
        texts.extend(json_free_text(document))
    if data_rows:
        texts.extend(csv_free_text(data_rows))
    found = 0
    for where, text in texts:
        for kind, spans in contact_spans(text).items():
            found += 1
            positions = ", ".join(f"{start + 1}-{end}" for start, end in spans)
            errors.append(f"{where}: looks like a raw {kind} at characters {positions}")
    return found


def main():
    errors = []
    document = load_json(errors)
    records = load_csv(errors)
    accounts = check_document(document, errors) if document is not None else None
    data_rows = check_csv_shape(records, errors) if records is not None else None
    if accounts is not None and data_rows is not None:
        check_parity(accounts, data_rows, errors)
    contact_details = check_contact_details(document, data_rows, errors)
    if not errors and (accounts is None or data_rows is None):
        errors.append("validator bug: the data files could not be fully checked")

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        if contact_details:
            print(CONTACT_HINT, file=sys.stderr)
        print(
            f"\n{len(errors)} problem(s) found. Fix them, then run python3 scripts/validate.py again.",
            file=sys.stderr,
        )
        return 1

    urls = [url for account in accounts for url in account["evidence_urls"]]
    legacy = sum(1 for url in urls if "/i/web/status/" in url)
    print(
        f"OK: {len(accounts)} accounts, {len(urls)} evidence URLs ({legacy} legacy /i/web/ links). "
        "JSON and CSV match; schema, totals, links and contact-detail checks passed."
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RecursionError:
        print(f"{JSON_NAME}: values are nested too deeply to check", file=sys.stderr)
        sys.exit(1)

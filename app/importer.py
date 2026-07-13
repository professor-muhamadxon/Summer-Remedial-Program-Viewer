"""Google Sheets CSV import va sinxronlash mantigʻi."""
import csv
import datetime
import io
import json
import urllib.request
import urllib.error

APOSTROPHE_VARIANTS = ["‘", "’", "'", "`", "´"]
CANONICAL_APOSTROPHE = "ʻ"  # ʻ


def normalize_text(value: str) -> str:
    """Turli apostrof belgilarini bitta standart (ʻ, U+02BB) ga keltiradi."""
    if value is None:
        return ""
    result = value
    for variant in APOSTROPHE_VARIANTS:
        result = result.replace(variant, CANONICAL_APOSTROPHE)
    return result.strip()


def parse_amount(raw: str):
    """Buxgalteriya formatidagi summa matnini floatga aylantiradi.

    "  540 000,00   " -> 540000.0
    "  -     "         -> 0.0
    "- 2 160 000,00   " -> -2160000.0
    ""                 -> 0.0
    "0%"                -> "0%" (grant_percent uchun matnligicha qaytadi)
    """
    if raw is None:
        return 0.0
    s = raw.strip()
    if not s:
        return 0.0
    if s.endswith("%"):
        return s
    if s in ("-", "--"):
        return 0.0
    # oddiy va uzluksiz (non-breaking) probellarni olib tashlash
    s = s.replace(" ", "").replace(" ", "")
    if s in ("-", "", "-,00", "-,0"):
        return 0.0
    negative = s.startswith("-")
    if negative:
        s = s[1:]
    if not s or s == "-":
        return 0.0
    s = s.replace(",", ".")
    try:
        value = float(s)
    except ValueError:
        return 0.0
    return -value if negative else value


def _assert_parse_amount():
    cases = [
        ("  540 000,00   ", 540000.0),
        ("  -     ", 0.0),
        ("- 2 160 000,00   ", -2160000.0),
        ("", 0.0),
        ("0%", "0%"),
        ("  1 080 000,00   ", 1080000.0),
    ]
    for raw, expected in cases:
        got = parse_amount(raw)
        assert got == expected, f"parse_amount({raw!r}) = {got!r}, kutilgan {expected!r}"


_assert_parse_amount()


def fetch_csv_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "YozgiMaktab/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"CSV yuklab olinmadi: {exc}") from exc
    return raw.decode("utf-8-sig")


def parse_rows(csv_text: str):
    """CSV matnidan haqiqiy maʼlumot qatorlarini ajratib, dict roʻyxati qaytaradi."""
    reader = csv.reader(io.StringIO(csv_text))
    rows = []
    for row in reader:
        if len(row) < 17:
            continue
        num = row[0].strip()
        jshshir = row[2].strip()
        if not num.isdigit():
            continue
        if not (jshshir.isdigit() and len(jshshir) == 14):
            continue
        rows.append(
            {
                "full_name": normalize_text(row[1]),
                "jshshir": jshshir,
                "phone": row[3].strip(),
                "course": row[4].strip(),
                "group_name": row[5].strip(),
                "direction": normalize_text(row[6]),
                "edu_form": row[7].strip(),
                "debt_subject_count": int(row[8].strip()) if row[8].strip().isdigit() else 0,
                "per_subject_price": parse_amount(row[9]),
                "contract_total": parse_amount(row[10]),
                "grant_percent": row[11].strip(),
                "grant_amount": parse_amount(row[12]),
                "sheet_debt": parse_amount(row[13]),
                "sheet_paid": parse_amount(row[15]),
                "sheet_refunded": parse_amount(row[16]),
            }
        )
    return rows


ROSTER_FIELDS = ["full_name", "phone", "course", "group_name", "direction", "edu_form"]


def sync_students(cur, rows):
    """jshshir boʻyicha sinxronlash. Mavjud bo'lsa yangilaydi, yangi bo'lsa qo'shadi.

    Xodim qoʻlda tuzatgan maydonlar (`manual_overrides`) CSV qiymati bilan
    qayta ustidan yozilmaydi — moliyaviy maydonlar (sheet_paid va h.k.) esa
    doim CSV'dan yangilanadi.
    """
    now = datetime.datetime.now().isoformat(timespec="seconds")
    updated = 0
    added = 0
    skipped = 0

    for row in rows:
        cur.execute(
            "SELECT id, manual_overrides FROM students WHERE jshshir = ?", (row["jshshir"],)
        )
        existing = cur.fetchone()
        if existing:
            try:
                overrides = set(json.loads(existing["manual_overrides"] or "[]"))
            except (json.JSONDecodeError, TypeError):
                overrides = set()

            set_clauses = []
            params = []
            for field in ROSTER_FIELDS:
                if field in overrides:
                    continue
                set_clauses.append(f"{field} = ?")
                params.append(row[field])

            set_clauses += [
                "debt_subject_count = ?", "per_subject_price = ?", "contract_total = ?",
                "grant_percent = ?", "grant_amount = ?", "sheet_debt = ?",
                "sheet_paid = ?", "sheet_refunded = ?", "updated_at = ?",
            ]
            params += [
                row["debt_subject_count"], row["per_subject_price"], row["contract_total"],
                row["grant_percent"], row["grant_amount"], row["sheet_debt"],
                row["sheet_paid"], row["sheet_refunded"], now,
            ]
            params.append(row["jshshir"])

            cur.execute(
                f"UPDATE students SET {', '.join(set_clauses)} WHERE jshshir = ?",
                params,
            )
            updated += 1
        else:
            cur.execute(
                """
                INSERT INTO students (
                    jshshir, full_name, phone, course, group_name, direction,
                    edu_form, debt_subject_count, per_subject_price, contract_total,
                    grant_percent, grant_amount, sheet_debt, sheet_paid,
                    sheet_refunded, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["jshshir"], row["full_name"], row["phone"], row["course"],
                    row["group_name"], row["direction"], row["edu_form"],
                    row["debt_subject_count"], row["per_subject_price"],
                    row["contract_total"], row["grant_percent"], row["grant_amount"],
                    row["sheet_debt"], row["sheet_paid"], row["sheet_refunded"], now,
                ),
            )
            added += 1

    return {"updated": updated, "added": added, "skipped": skipped}


def run_import(cur, url: str):
    csv_text = fetch_csv_text(url)
    rows = parse_rows(csv_text)
    result = sync_students(cur, rows)
    result["total_parsed"] = len(rows)
    return result

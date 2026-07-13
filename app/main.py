"""Yozgi Maktab Toʻlov Nazorati — Flask backend."""
import csv
import datetime
import json
import threading
import webbrowser

from flask import Flask, request, jsonify, render_template, send_file, Response

from .db import init_db, db_cursor
from .importer import run_import, normalize_text, ROSTER_FIELDS
from .paths import resource_path
from . import pdf_gen

app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static"),
)

PORT = 8765
KI_DIRECTION = "Kompyuter injiniringi"
KI_SUBJECT_PRICE = 540000
KI_CSV_PATH = resource_path("data", "ki_debt_subjects.csv")
KI_ORDER_CSV_PATH = resource_path("data", "ki_subjects_order.csv")


# ---------------------------------------------------------------- settings --

def get_setting(cur, key, default=None):
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    return row["value"] if row else default


def set_setting(cur, key, value):
    cur.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def get_my_directions(cur):
    raw = get_setting(cur, "my_directions")
    if not raw:
        return []
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []


def apply_direction_filter(cur, where_clauses, params):
    directions = get_my_directions(cur)
    if directions:
        placeholders = ",".join("?" for _ in directions)
        where_clauses.append(f"direction IN ({placeholders})")
        params.extend(directions)


# ------------------------------------------------------------------ pages --

@app.route("/")
def index():
    return render_template("index.html")


# --------------------------------------------------------------- students --

def compute_student_totals(cur, student_id):
    cur.execute(
        """
        SELECT ss.id, ss.amount_due,
               COALESCE(SUM(CASE WHEN p.is_cancelled = 0 THEN p.amount ELSE 0 END), 0) AS paid
        FROM student_subjects ss
        LEFT JOIN payments p ON p.student_subject_id = ss.id
        WHERE ss.student_id = ?
        GROUP BY ss.id
        """,
        (student_id,),
    )
    rows = cur.fetchall()
    due = sum(r["amount_due"] for r in rows)
    paid = sum(r["paid"] for r in rows)
    return due, paid


def status_for(due, paid):
    if paid <= 0:
        return "toʻlanmagan"
    if abs(paid - due) > 0.01:
        return "qisman"
    return "toʻlangan"


@app.route("/api/students")
def list_students():
    q = normalize_text(request.args.get("q", ""))
    group = request.args.get("group", "").strip()
    direction = request.args.get("direction", "").strip()
    edu_form = request.args.get("edu_form", "").strip()
    status_filter = request.args.get("status", "").strip()
    contacted_filter = request.args.get("contacted", "").strip()
    page = max(1, int(request.args.get("page", 1)))
    per_page = 100

    with db_cursor() as cur:
        where = []
        params = []
        apply_direction_filter(cur, where, params)

        if group:
            where.append("group_name = ?")
            params.append(group)
        if direction:
            where.append("direction = ?")
            params.append(direction)
        if edu_form:
            where.append("edu_form = ?")
            params.append(edu_form)
        if contacted_filter in ("1", "0"):
            where.append("phone_contacted = ?")
            params.append(int(contacted_filter))

        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        cur.execute(f"SELECT * FROM students {where_sql} ORDER BY full_name", params)
        all_students = cur.fetchall()

        results = []
        for s in all_students:
            if q:
                haystack = normalize_text(f"{s['full_name']} {s['group_name']} {s['jshshir']}").lower()
                if q.lower() not in haystack:
                    continue
            due, local_paid = compute_student_totals(cur, s["id"])
            sheet_paid = s["sheet_paid"]
            status = status_for(due, sheet_paid)
            if status_filter and status_filter != status:
                continue
            unallocated = max(0.0, sheet_paid - local_paid)
            results.append(
                {
                    "id": s["id"],
                    "full_name": s["full_name"],
                    "group_name": s["group_name"],
                    "course": s["course"],
                    "direction": s["direction"],
                    "jshshir": s["jshshir"],
                    "phone": s["phone"],
                    "phone_contacted": bool(s["phone_contacted"]),
                    "due": due,
                    "paid": sheet_paid,
                    "debt": max(0.0, due - sheet_paid),
                    "status": status,
                    "unallocated": unallocated,
                }
            )

        total = len(results)
        start = (page - 1) * per_page
        page_items = results[start:start + per_page]

        return jsonify({"items": page_items, "total": total, "page": page, "per_page": per_page})


@app.route("/api/filter-options")
def filter_options():
    """Joriy filtrlarga mos guruh va yoʻnalish variantlarini qaytaradi
    (cascading filter — bitta filtr tanlansa, boshqalari moslariga toraysin)."""
    q = normalize_text(request.args.get("q", ""))
    group = request.args.get("group", "").strip()
    direction = request.args.get("direction", "").strip()
    status_filter = request.args.get("status", "").strip()

    with db_cursor() as cur:
        where = []
        params = []
        apply_direction_filter(cur, where, params)
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        cur.execute(
            f"SELECT id, full_name, jshshir, group_name, direction, sheet_paid FROM students {where_sql}",
            params,
        )
        all_students = cur.fetchall()

        def matches(s, skip_group=False, skip_direction=False):
            if q:
                haystack = normalize_text(f"{s['full_name']} {s['group_name']} {s['jshshir']}").lower()
                if q.lower() not in haystack:
                    return False
            if not skip_group and group and s["group_name"] != group:
                return False
            if not skip_direction and direction and s["direction"] != direction:
                return False
            if status_filter:
                due, _ = compute_student_totals(cur, s["id"])
                if status_for(due, s["sheet_paid"]) != status_filter:
                    return False
            return True

        groups = sorted({s["group_name"] for s in all_students if s["group_name"] and matches(s, skip_group=True)})
        directions = sorted(
            {s["direction"] for s in all_students if s["direction"] and matches(s, skip_direction=True)}
        )

        return jsonify({"groups": groups, "directions": directions})


@app.route("/api/students/<int:student_id>")
def get_student(student_id):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        s = cur.fetchone()
        if not s:
            return jsonify({"error": "Talaba topilmadi"}), 404

        cur.execute(
            """
            SELECT ss.id, ss.amount_due, sub.name AS subject_name, sub.id AS subject_id,
                   COALESCE(SUM(CASE WHEN p.is_cancelled = 0 THEN p.amount ELSE 0 END), 0) AS paid
            FROM student_subjects ss
            JOIN subjects sub ON sub.id = ss.subject_id
            LEFT JOIN payments p ON p.student_subject_id = ss.id
            WHERE ss.student_id = ?
            GROUP BY ss.id
            ORDER BY sub.name
            """,
            (student_id,),
        )
        subjects = []
        for row in cur.fetchall():
            due, paid = row["amount_due"], row["paid"]
            subjects.append(
                {
                    "student_subject_id": row["id"],
                    "subject_id": row["subject_id"],
                    "subject_name": row["subject_name"],
                    "amount_due": due,
                    "amount_paid": paid,
                    "status": status_for(due, paid),
                    "can_delete": paid == 0,
                }
            )

        cur.execute(
            """
            SELECT p.id, p.amount, p.paid_at, p.staff_note, p.is_cancelled, p.cancelled_at,
                   sub.name AS subject_name
            FROM payments p
            JOIN student_subjects ss ON ss.id = p.student_subject_id
            JOIN subjects sub ON sub.id = ss.subject_id
            WHERE ss.student_id = ?
            ORDER BY p.paid_at DESC
            """,
            (student_id,),
        )
        payments = [dict(row) for row in cur.fetchall()]

        total_due = sum(x["amount_due"] for x in subjects)
        local_paid = sum(x["amount_paid"] for x in subjects)
        sheet_paid = s["sheet_paid"]
        total_paid = sheet_paid
        unallocated = max(0.0, sheet_paid - local_paid)

        warning = None
        if s["debt_subject_count"] and len(subjects) != s["debt_subject_count"]:
            warning = (
                f"Diqqat: jadvalda {s['debt_subject_count']} ta fan, "
                f"bu yerda {len(subjects)} ta"
            )

        student_dict = dict(s)
        try:
            student_dict["manual_overrides"] = json.loads(student_dict.get("manual_overrides") or "[]")
        except (json.JSONDecodeError, TypeError):
            student_dict["manual_overrides"] = []

        return jsonify(
            {
                "student": student_dict,
                "subjects": subjects,
                "payments": payments,
                "total_due": total_due,
                "total_paid": total_paid,
                "total_debt": max(0.0, total_due - total_paid),
                "unallocated": unallocated,
                "warning": warning,
            }
        )


@app.route("/api/students/<int:student_id>/report.pdf")
def student_report_pdf(student_id):
    """Bitta talaba uchun fanlar boʻyicha toʻlangan/toʻlanmagan hisobotini PDF qilib beradi."""
    resp = get_student(student_id)
    if isinstance(resp, tuple):
        return resp
    data = resp.get_json()

    pdf_bytes = pdf_gen.generate_student_report_pdf(
        {
            "full_name": data["student"]["full_name"],
            "jshshir": data["student"]["jshshir"],
            "group_name": data["student"]["group_name"],
            "course": data["student"]["course"],
            "direction": data["student"]["direction"],
            "total_due": data["total_due"],
            "total_paid": data["total_paid"],
            "total_debt": data["total_debt"],
            "subjects": data["subjects"],
        }
    )
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"inline; filename=talaba_{student_id}.pdf"},
    )


@app.route("/api/students/<int:student_id>/toggle-contacted", methods=["POST"])
def toggle_contacted(student_id):
    """Xodim talaba bilan telefon orqali bogʻlanganini belgilaydi/bekor qiladi."""
    with db_cursor(commit=True) as cur:
        cur.execute("SELECT phone_contacted FROM students WHERE id = ?", (student_id,))
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Talaba topilmadi"}), 404
        new_value = 0 if row["phone_contacted"] else 1
        cur.execute(
            "UPDATE students SET phone_contacted = ? WHERE id = ?", (new_value, student_id)
        )
        return jsonify({"phone_contacted": bool(new_value)})


@app.route("/api/students/<int:student_id>", methods=["PUT"])
def update_student(student_id):
    """Xodim talaba roʻyxat maʼlumotlarini (ism, telefon, guruh va h.k.) qoʻlda
    tuzatadi. Tuzatilgan maydonlar keyingi CSV importda ustidan yozilmaydi."""
    body = request.get_json(force=True)

    with db_cursor(commit=True) as cur:
        cur.execute(
            f"SELECT manual_overrides, {', '.join(ROSTER_FIELDS)} FROM students WHERE id = ?",
            (student_id,),
        )
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Talaba topilmadi"}), 404

        try:
            overrides = set(json.loads(row["manual_overrides"] or "[]"))
        except (json.JSONDecodeError, TypeError):
            overrides = set()

        set_clauses = []
        params = []
        for field in ROSTER_FIELDS:
            if field not in body:
                continue
            value = (body.get(field) or "").strip()
            current_value = row[field] or ""
            if value == current_value:
                continue
            set_clauses.append(f"{field} = ?")
            params.append(value)
            overrides.add(field)

        if not set_clauses:
            return jsonify({"ok": True, "manual_overrides": sorted(overrides)})

        set_clauses.append("manual_overrides = ?")
        params.append(json.dumps(sorted(overrides), ensure_ascii=False))
        params.append(student_id)

        cur.execute(f"UPDATE students SET {', '.join(set_clauses)} WHERE id = ?", params)
        return jsonify({"ok": True, "manual_overrides": sorted(overrides)})


@app.route("/api/students/<int:student_id>/subjects", methods=["POST"])
def add_student_subject(student_id):
    body = request.get_json(force=True)
    subject_name = (body.get("subject_name") or "").strip()
    amount_due = body.get("amount_due")

    if not subject_name:
        return jsonify({"error": "Fan nomi kiritilmagan"}), 400
    try:
        amount_due = float(amount_due)
    except (TypeError, ValueError):
        return jsonify({"error": "Summa notoʻgʻri"}), 400
    if amount_due < 0:
        return jsonify({"error": "Summa manfiy boʻlishi mumkin emas"}), 400

    with db_cursor(commit=True) as cur:
        cur.execute("SELECT id FROM students WHERE id = ?", (student_id,))
        if not cur.fetchone():
            return jsonify({"error": "Talaba topilmadi"}), 404

        cur.execute("SELECT id FROM subjects WHERE name = ?", (subject_name,))
        subj = cur.fetchone()
        if subj:
            subject_id = subj["id"]
        else:
            cur.execute(
                "INSERT INTO subjects (name, default_price) VALUES (?, ?)",
                (subject_name, amount_due),
            )
            subject_id = cur.lastrowid

        cur.execute(
            "SELECT id FROM student_subjects WHERE student_id = ? AND subject_id = ?",
            (student_id, subject_id),
        )
        if cur.fetchone():
            return jsonify({"error": "Bu fan allaqachon biriktirilgan"}), 400

        cur.execute(
            "INSERT INTO student_subjects (student_id, subject_id, amount_due) VALUES (?, ?, ?)",
            (student_id, subject_id, amount_due),
        )
        return jsonify({"id": cur.lastrowid}), 201


@app.route("/api/student-subjects/<int:ss_id>", methods=["DELETE"])
def delete_student_subject(ss_id):
    with db_cursor(commit=True) as cur:
        cur.execute(
            "SELECT COALESCE(SUM(CASE WHEN is_cancelled = 0 THEN amount ELSE 0 END), 0) AS paid "
            "FROM payments WHERE student_subject_id = ?",
            (ss_id,),
        )
        row = cur.fetchone()
        if row["paid"] and row["paid"] > 0:
            return jsonify({"error": "Toʻlovi bor fanni oʻchirib boʻlmaydi"}), 400

        cur.execute("DELETE FROM student_subjects WHERE id = ?", (ss_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "Topilmadi"}), 404
        return jsonify({"ok": True})


@app.route("/api/student-subjects/<int:ss_id>/payments", methods=["POST"])
def add_payment(ss_id):
    body = request.get_json(force=True)
    try:
        amount = float(body.get("amount"))
    except (TypeError, ValueError):
        return jsonify({"error": "Summa notoʻgʻri"}), 400
    if amount <= 0:
        return jsonify({"error": "Summa 0 dan katta boʻlishi kerak"}), 400
    staff_note = (body.get("staff_note") or "").strip()

    with db_cursor(commit=True) as cur:
        cur.execute(
            "SELECT ss.student_id, st.sheet_paid FROM student_subjects ss "
            "JOIN students st ON st.id = ss.student_id WHERE ss.id = ?",
            (ss_id,),
        )
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Fan-talaba yozuvi topilmadi"}), 404

        _, current_paid = compute_student_totals(cur, row["student_id"])
        unallocated = row["sheet_paid"] - current_paid
        if amount > unallocated + 0.01:
            return jsonify(
                {
                    "error": (
                        f"Taqsimlanmagan mablagʻdan (buxgalteriya boʻyicha) koʻp: "
                        f"taqsimlanmagan {unallocated:.2f} soʻm, kiritilgan {amount:.2f} soʻm"
                    )
                }
            ), 400

        paid_at = datetime.datetime.now().isoformat(timespec="seconds")
        cur.execute(
            "INSERT INTO payments (student_subject_id, amount, paid_at, staff_note) "
            "VALUES (?, ?, ?, ?)",
            (ss_id, amount, paid_at, staff_note),
        )
        return jsonify({"id": cur.lastrowid, "paid_at": paid_at}), 201


@app.route("/api/payments/<int:payment_id>/cancel", methods=["POST"])
def cancel_payment(payment_id):
    with db_cursor(commit=True) as cur:
        cur.execute("SELECT id FROM payments WHERE id = ?", (payment_id,))
        if not cur.fetchone():
            return jsonify({"error": "Toʻlov topilmadi"}), 404
        cancelled_at = datetime.datetime.now().isoformat(timespec="seconds")
        cur.execute(
            "UPDATE payments SET is_cancelled = 1, cancelled_at = ? WHERE id = ?",
            (cancelled_at, payment_id),
        )
        return jsonify({"ok": True})


@app.route("/api/payments/<int:payment_id>/receipt.pdf")
def payment_receipt(payment_id):
    with db_cursor() as cur:
        cur.execute(
            """
            SELECT p.id, p.amount, p.paid_at, p.staff_note,
                   ss.id AS ss_id, ss.amount_due,
                   sub.name AS subject_name,
                   st.full_name, st.jshshir, st.group_name
            FROM payments p
            JOIN student_subjects ss ON ss.id = p.student_subject_id
            JOIN subjects sub ON sub.id = ss.subject_id
            JOIN students st ON st.id = ss.student_id
            WHERE p.id = ?
            """,
            (payment_id,),
        )
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Toʻlov topilmadi"}), 404

        cur.execute(
            "SELECT COALESCE(SUM(CASE WHEN is_cancelled = 0 THEN amount ELSE 0 END), 0) AS paid "
            "FROM payments WHERE student_subject_id = ?",
            (row["ss_id"],),
        )
        subject_total_paid = cur.fetchone()["paid"]

    pdf_bytes = pdf_gen.generate_receipt_pdf(
        {
            "receipt_no": row["id"],
            "paid_at": row["paid_at"],
            "student_name": row["full_name"],
            "jshshir": row["jshshir"],
            "group_name": row["group_name"],
            "subject_name": row["subject_name"],
            "amount": row["amount"],
            "subject_total_paid": subject_total_paid,
            "subject_due": row["amount_due"],
            "staff_note": row["staff_note"],
        }
    )
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"inline; filename=kvitansiya_{row['id']}.pdf"},
    )


# ---------------------------------------------------------------- subjects --

@app.route("/api/subjects")
def list_subjects():
    q = request.args.get("q", "").strip()
    with db_cursor() as cur:
        if q:
            cur.execute(
                "SELECT id, name, default_price FROM subjects WHERE name LIKE ? ORDER BY name",
                (f"%{q}%",),
            )
        else:
            cur.execute("SELECT id, name, default_price FROM subjects ORDER BY name")
        return jsonify([dict(row) for row in cur.fetchall()])


# --------------------------------------------------- kompyuter injiniringi --

def load_ki_csv():
    rows = []
    try:
        with open(KI_CSV_PATH, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
    except FileNotFoundError:
        pass
    return rows


def load_ki_canonical_order():
    """Oʻquv reja tartibida (1-kurs, semestr boʻyicha) standart fan tartibi."""
    order = []
    try:
        with open(KI_ORDER_CSV_PATH, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                order.append(row["subject_name"].strip())
    except FileNotFoundError:
        pass
    return order


@app.route("/api/ki-import", methods=["POST"])
def ki_import():
    """HEMIS'dan tayyorlangan KI qarzdor fanlar roʻyxatini (bundle qilingan
    CSV) asosiy talabalar bazasiga F.I.Sh + Guruh boʻyicha bogʻlaydi."""
    rows = load_ki_csv()
    if not rows:
        return jsonify({"error": "KI maʼlumot fayli topilmadi"}), 500

    with db_cursor(commit=True) as cur:
        matched_students = set()
        subjects_added = 0
        unmatched = []
        seen_unmatched = set()

        for row in rows:
            full_name = normalize_text(row["full_name"])
            group_name = row["group_name"].strip()
            subject_name = row["subject_name"].strip()

            cur.execute(
                "SELECT id FROM students WHERE full_name = ? AND group_name = ?",
                (full_name, group_name),
            )
            student = cur.fetchone()
            if not student:
                key = (full_name, group_name)
                if key not in seen_unmatched:
                    seen_unmatched.add(key)
                    unmatched.append({"full_name": full_name, "group_name": group_name})
                continue

            student_id = student["id"]
            matched_students.add(student_id)

            cur.execute("SELECT id FROM subjects WHERE name = ?", (subject_name,))
            subj = cur.fetchone()
            if subj:
                subject_id = subj["id"]
            else:
                cur.execute(
                    "INSERT INTO subjects (name, default_price) VALUES (?, ?)",
                    (subject_name, KI_SUBJECT_PRICE),
                )
                subject_id = cur.lastrowid

            cur.execute(
                "SELECT id FROM student_subjects WHERE student_id = ? AND subject_id = ?",
                (student_id, subject_id),
            )
            if cur.fetchone():
                continue

            cur.execute(
                "INSERT INTO student_subjects (student_id, subject_id, amount_due) VALUES (?, ?, ?)",
                (student_id, subject_id, KI_SUBJECT_PRICE),
            )
            subjects_added += 1

        return jsonify(
            {
                "matched": len(matched_students),
                "subjects_added": subjects_added,
                "unmatched": unmatched,
                "unmatched_count": len(unmatched),
            }
        )


@app.route("/api/ki-subjects/priority", methods=["GET"])
def get_ki_priority():
    unique_subjects = load_ki_canonical_order()
    if not unique_subjects:
        # Zaxira: agar tartib fayli topilmasa, qarzdorlik CSV'dan olinadi
        # (tartib bu holda kafolatlanmaydi).
        rows = load_ki_csv()
        for row in rows:
            name = row["subject_name"].strip()
            if name not in unique_subjects:
                unique_subjects.append(name)

    with db_cursor() as cur:
        cur.execute(
            "SELECT subject_name FROM ki_subject_priority ORDER BY priority_order"
        )
        saved = [r["subject_name"] for r in cur.fetchall()]

    ordered = [s for s in saved if s in unique_subjects]
    remaining = [s for s in unique_subjects if s not in ordered]
    return jsonify({"order": ordered + remaining})


@app.route("/api/ki-subjects/priority", methods=["POST"])
def save_ki_priority():
    body = request.get_json(force=True)
    order = body.get("order") or []
    if not isinstance(order, list):
        return jsonify({"error": "order roʻyxat boʻlishi kerak"}), 400

    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM ki_subject_priority")
        for idx, name in enumerate(order):
            cur.execute(
                "INSERT INTO ki_subject_priority (subject_name, priority_order) VALUES (?, ?)",
                (name, idx),
            )
        return jsonify({"ok": True})


@app.route("/api/ki-distribute", methods=["POST"])
def ki_distribute():
    """Kompyuter injiniringi talabalarining buxgalteriya toʻlagan (sheet_paid)
    lekin hali taqsimlanmagan pulini xodim belgilagan ustuvorlik tartibida
    fanlarga avtomatik taqsimlaydi. Qayta ishga tushirish xavfsiz — faqat
    joriy taqsimlanmagan qoldiq ishlatiladi."""
    with db_cursor(commit=True) as cur:
        cur.execute(
            "SELECT subject_name FROM ki_subject_priority ORDER BY priority_order"
        )
        priority_order = [r["subject_name"] for r in cur.fetchall()]
        priority_index = {name: i for i, name in enumerate(priority_order)}

        cur.execute("SELECT id, sheet_paid FROM students WHERE direction = ?", (KI_DIRECTION,))
        students = cur.fetchall()

        now = datetime.datetime.now().isoformat(timespec="seconds")
        students_affected = 0
        total_distributed = 0.0

        for s in students:
            student_id = s["id"]
            sheet_paid = s["sheet_paid"]

            _, local_paid = compute_student_totals(cur, student_id)
            unallocated = sheet_paid - local_paid
            if unallocated <= 0.01:
                continue

            cur.execute(
                """
                SELECT ss.id, ss.amount_due, sub.name AS subject_name,
                       COALESCE(SUM(CASE WHEN p.is_cancelled = 0 THEN p.amount ELSE 0 END), 0) AS paid
                FROM student_subjects ss
                JOIN subjects sub ON sub.id = ss.subject_id
                LEFT JOIN payments p ON p.student_subject_id = ss.id
                WHERE ss.student_id = ?
                GROUP BY ss.id
                """,
                (student_id,),
            )
            subject_rows = sorted(
                cur.fetchall(),
                key=lambda r: priority_index.get(r["subject_name"], len(priority_order)),
            )

            remaining = unallocated
            student_distributed = 0.0
            for sr in subject_rows:
                if remaining <= 0.01:
                    break
                subject_remaining_due = sr["amount_due"] - sr["paid"]
                if subject_remaining_due <= 0.01:
                    continue
                amount = min(remaining, subject_remaining_due)
                cur.execute(
                    "INSERT INTO payments (student_subject_id, amount, paid_at, staff_note) "
                    "VALUES (?, ?, ?, ?)",
                    (sr["id"], amount, now, "Avtomatik taqsimlash"),
                )
                remaining -= amount
                student_distributed += amount

            if student_distributed > 0:
                students_affected += 1
                total_distributed += student_distributed

        return jsonify(
            {
                "students_affected": students_affected,
                "total_distributed": total_distributed,
            }
        )


# ----------------------------------------------------------------- import --

@app.route("/api/import", methods=["POST"])
def do_import():
    with db_cursor(commit=True) as cur:
        url = get_setting(cur, "csv_url")
        if not url:
            return jsonify({"error": "CSV URL sozlanmagan"}), 400
        try:
            result = run_import(cur, url)
        except Exception as exc:  # noqa: BLE001
            return jsonify({"error": f"Import xatoligi: {exc}"}), 500
        set_setting(cur, "last_import_at", datetime.datetime.now().isoformat(timespec="seconds"))
        return jsonify(result)


@app.route("/api/directions")
def list_directions():
    with db_cursor() as cur:
        cur.execute(
            "SELECT DISTINCT direction FROM students WHERE direction IS NOT NULL AND direction != '' ORDER BY direction"
        )
        all_directions = [row["direction"] for row in cur.fetchall()]
        selected = get_my_directions(cur)
        return jsonify({"all": all_directions, "selected": selected})


# ---------------------------------------------------------------- settings --

@app.route("/api/settings", methods=["GET"])
def get_settings():
    with db_cursor() as cur:
        return jsonify(
            {
                "csv_url": get_setting(cur, "csv_url", ""),
                "my_directions": get_my_directions(cur),
                "last_import_at": get_setting(cur, "last_import_at", ""),
            }
        )


@app.route("/api/settings", methods=["POST"])
def save_settings():
    body = request.get_json(force=True)
    with db_cursor(commit=True) as cur:
        if "csv_url" in body:
            set_setting(cur, "csv_url", (body.get("csv_url") or "").strip())
        if "my_directions" in body:
            directions = body.get("my_directions") or []
            if not isinstance(directions, list):
                return jsonify({"error": "my_directions roʻyxat boʻlishi kerak"}), 400
            set_setting(cur, "my_directions", json.dumps(directions, ensure_ascii=False))
        return jsonify({"ok": True})


# ------------------------------------------------------------------- stats --

def _stats_query(cur, group, direction, date_from, date_to):
    where = []
    params = []
    apply_direction_filter(cur, where, params)
    if group:
        where.append("st.group_name = ?")
        params.append(group)
    if direction:
        where.append("st.direction = ?")
        params.append(direction)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    payment_where = ""
    payment_params = []
    if date_from:
        payment_where += " AND p.paid_at >= ?"
        payment_params.append(date_from)
    if date_to:
        payment_where += " AND p.paid_at <= ?"
        payment_params.append(date_to + "T23:59:59")

    query = f"""
        SELECT st.id AS student_id, st.group_name,
               ss.id AS ss_id, ss.amount_due,
               COALESCE((
                   SELECT SUM(p.amount) FROM payments p
                   WHERE p.student_subject_id = ss.id AND p.is_cancelled = 0 {payment_where}
               ), 0) AS paid
        FROM students st
        JOIN student_subjects ss ON ss.student_id = st.id
        {where_sql}
    """
    cur.execute(query, params + payment_params)
    return cur.fetchall()


@app.route("/api/stats")
def stats():
    group = request.args.get("group", "").strip()
    direction = request.args.get("direction", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    with db_cursor() as cur:
        rows = _stats_query(cur, group, direction, date_from, date_to)

        total_due = sum(r["amount_due"] for r in rows)
        total_paid = sum(r["paid"] for r in rows)

        by_group = {}
        for r in rows:
            g = r["group_name"] or "-"
            entry = by_group.setdefault(g, {"due": 0.0, "paid": 0.0})
            entry["due"] += r["amount_due"]
            entry["paid"] += r["paid"]

        groups = [
            {
                "group_name": g,
                "due": v["due"],
                "paid": v["paid"],
                "debt": max(0.0, v["due"] - v["paid"]),
            }
            for g, v in sorted(by_group.items())
        ]

        where = []
        params = []
        apply_direction_filter(cur, where, params)
        if group:
            where.append("st.group_name = ?")
            params.append(group)
        if direction:
            where.append("st.direction = ?")
            params.append(direction)
        if date_from:
            where.append("p.paid_at >= ?")
            params.append(date_from)
        if date_to:
            where.append("p.paid_at <= ?")
            params.append(date_to + "T23:59:59")
        where.append("p.is_cancelled = 0")
        where_sql = "WHERE " + " AND ".join(where)

        cur.execute(
            f"""
            SELECT p.id, p.amount, p.paid_at, p.staff_note,
                   st.full_name, st.group_name, sub.name AS subject_name
            FROM payments p
            JOIN student_subjects ss ON ss.id = p.student_subject_id
            JOIN students st ON st.id = ss.student_id
            JOIN subjects sub ON sub.id = ss.subject_id
            {where_sql}
            ORDER BY p.paid_at DESC
            LIMIT 500
            """,
            params,
        )
        payments_list = [dict(row) for row in cur.fetchall()]

        return jsonify(
            {
                "total_due": total_due,
                "total_paid": total_paid,
                "total_debt": max(0.0, total_due - total_paid),
                "groups": groups,
                "payments": payments_list,
            }
        )


@app.route("/api/stats/export.csv")
def stats_export_csv():
    group = request.args.get("group", "").strip()
    direction = request.args.get("direction", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    with db_cursor() as cur:
        rows = _stats_query(cur, group, direction, date_from, date_to)
        by_group = {}
        for r in rows:
            g = r["group_name"] or "-"
            entry = by_group.setdefault(g, {"due": 0.0, "paid": 0.0})
            entry["due"] += r["amount_due"]
            entry["paid"] += r["paid"]

    lines = ["Guruh,Jami qarz,Toʻlangan,Qoldiq"]
    for g, v in sorted(by_group.items()):
        debt = max(0.0, v["due"] - v["paid"])
        lines.append(f"{g},{v['due']:.2f},{v['paid']:.2f},{debt:.2f}")
    csv_text = "﻿" + "\n".join(lines)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=statistika.csv"},
    )


@app.route("/api/export/student-subjects.csv")
def export_student_subjects_csv():
    """Har bir talaba uchun har bir fan boʻyicha toʻlangan/toʻlanmagan holatini
    alohida qator qilib chiqaradi (guruh/yoʻnalish filtri bilan)."""
    group = request.args.get("group", "").strip()
    direction = request.args.get("direction", "").strip()

    with db_cursor() as cur:
        where = []
        params = []
        apply_direction_filter(cur, where, params)
        if group:
            where.append("st.group_name = ?")
            params.append(group)
        if direction:
            where.append("st.direction = ?")
            params.append(direction)
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""

        cur.execute(
            f"""
            SELECT st.full_name, st.group_name, st.direction, st.jshshir,
                   sub.name AS subject_name, ss.amount_due,
                   COALESCE(SUM(CASE WHEN p.is_cancelled = 0 THEN p.amount ELSE 0 END), 0) AS paid
            FROM students st
            JOIN student_subjects ss ON ss.student_id = st.id
            JOIN subjects sub ON sub.id = ss.subject_id
            LEFT JOIN payments p ON p.student_subject_id = ss.id
            {where_sql}
            GROUP BY ss.id
            ORDER BY st.full_name, sub.name
            """,
            params,
        )
        rows = cur.fetchall()

    def esc(v):
        v = str(v) if v is not None else ""
        if "," in v or '"' in v or "\n" in v:
            v = '"' + v.replace('"', '""') + '"'
        return v

    lines = ["F.I.Sh,JSHSHIR,Guruh,Yoʻnalish,Fan,Belgilangan summa,Toʻlangan summa,Qoldiq,Holat"]
    for r in rows:
        due = r["amount_due"]
        paid = r["paid"]
        status = status_for(due, paid)
        debt = max(0.0, due - paid)
        lines.append(
            f"{esc(r['full_name'])},{esc(r['jshshir'])},{esc(r['group_name'])},{esc(r['direction'])},"
            f"{esc(r['subject_name'])},{due:.2f},{paid:.2f},{debt:.2f},{status}"
        )

    csv_text = "﻿" + "\n".join(lines)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=talaba_fanlar.csv"},
    )


@app.route("/api/stats/report.pdf")
def stats_report_pdf():
    group = request.args.get("group", "").strip()
    direction = request.args.get("direction", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    with db_cursor() as cur:
        rows = _stats_query(cur, group, direction, date_from, date_to)
        total_due = sum(r["amount_due"] for r in rows)
        total_paid = sum(r["paid"] for r in rows)
        by_group = {}
        for r in rows:
            g = r["group_name"] or "-"
            entry = by_group.setdefault(g, {"due": 0.0, "paid": 0.0})
            entry["due"] += r["amount_due"]
            entry["paid"] += r["paid"]
        groups = [
            {"group_name": g, "due": v["due"], "paid": v["paid"], "debt": max(0.0, v["due"] - v["paid"])}
            for g, v in sorted(by_group.items())
        ]

    filter_parts = []
    if direction:
        filter_parts.append(f"Yoʻnalish: {direction}")
    if group:
        filter_parts.append(f"Guruh: {group}")
    if date_from or date_to:
        filter_parts.append(f"Sana: {date_from or '...'} - {date_to or '...'}")
    filter_desc = ", ".join(filter_parts) if filter_parts else None

    pdf_bytes = pdf_gen.generate_report_pdf(
        {
            "filter_desc": filter_desc,
            "total_due": total_due,
            "total_paid": total_paid,
            "total_debt": max(0.0, total_due - total_paid),
            "groups": groups,
        }
    )
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": "inline; filename=hisobot.pdf"},
    )


@app.route("/api/groups")
def list_groups():
    with db_cursor() as cur:
        where = []
        params = []
        apply_direction_filter(cur, where, params)
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        cur.execute(f"SELECT DISTINCT group_name FROM students {where_sql} ORDER BY group_name", params)
        return jsonify([row["group_name"] for row in cur.fetchall()])


# ------------------------------------------------------------------- main --

def open_browser():
    webbrowser.open(f"http://127.0.0.1:{PORT}")


def main():
    init_db()
    threading.Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=PORT, debug=False)


if __name__ == "__main__":
    main()

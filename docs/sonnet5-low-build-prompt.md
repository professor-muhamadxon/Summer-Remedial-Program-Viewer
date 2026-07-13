# PROMPT: Yozgi Maktab Toʻlov Nazorati Ilovasi — toʻliq qurish topshirigʻi

Sen tajribali Python dasturchisisan. Quyidagi topshiriqni **aniq yozilganidek**
bajar. Hech narsani oʻzingcha oʻzgartirma, texnologiya tanlama — hammasi shu
hujjatda belgilab qoʻyilgan. Har bir bosqichni tugatib, keyingisiga oʻt.

---

## 1. NIMA QURILADI

OTM registrator ofisi uchun **lokal desktop ilova**: yozgi maktabga qolgan
talabalarning fan toʻlovlarini qayd etish, kuzatish va hisobot qilish.

- Bitta `.exe` fayl (PyInstaller `--onefile`), oʻrnatishsiz ishlaydi (Windows).
- Ishga tushganda `127.0.0.1:8765` da Flask server koʻtariladi va standart
  brauzerda `http://127.0.0.1:8765` avtomatik ochiladi (`webbrowser.open`).
- Barcha maʼlumot lokal SQLite faylda (`data.db`, `.exe` yonida).
- Internet FAQAT «Yangilash» tugmasi bosilganda ishlatiladi (Google Sheets CSV
  yuklab olish). Boshqa hech qanday tashqi soʻrov boʻlmasin.
- Interfeys tili — oʻzbek lotin.

## 2. TEXNOLOGIYALAR (oʻzgartirilmaydi)

| Qism | Tanlov |
| --- | --- |
| Backend | Flask (oddiy, bitta process) |
| Frontend | Bitta HTML sahifa + vanilla JavaScript + CSS (framework YOʻQ, build step YOʻQ) |
| Baza | `sqlite3` (stdlib) |
| CSV | `csv` (stdlib), pandas ISHLATILMASIN |
| HTTP yuklab olish | `requests` |
| PDF | `reportlab` |
| Paketlash | PyInstaller `--onefile --add-data` |

Loyiha tuzilishi:

```
app/
  main.py          # Flask app, barcha route'lar, ishga tushirish
  db.py            # SQLite ulanish, schema yaratish, migratsiya
  importer.py      # CSV yuklab olish va import mantigʻi
  pdf_gen.py       # kvitansiya va hisobot PDF
  static/
    app.js
    style.css
  templates/
    index.html     # yagona sahifa (SPA)
requirements.txt
build.bat          # PyInstaller build skripti
```

## 3. BAZA SXEMASI (aynan shu DDL bilan yarat)

```sql
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jshshir TEXT NOT NULL UNIQUE,          -- 14 xonali, yagona kalit
    full_name TEXT NOT NULL,
    phone TEXT,
    course TEXT,                           -- "1-kurs", "2-kurs" ...
    group_name TEXT,
    direction TEXT,                        -- yoʻnalish
    edu_form TEXT,                         -- Kunduzgi / Sirtqi / Masofaviy
    debt_subject_count INTEGER DEFAULT 0,  -- CSV: "Qarzdor fanlar soni"
    per_subject_price REAL DEFAULT 0,      -- CSV: bir fan narxi
    contract_total REAL DEFAULT 0,         -- CSV: yillik kontrakt summasi
    grant_percent TEXT,                    -- CSV: Grand/Foizda (matn sifatida)
    grant_amount REAL DEFAULT 0,           -- CSV: Grand/Summada
    sheet_debt REAL DEFAULT 0,             -- CSV: shartnoma qarzdorlik
    sheet_paid REAL DEFAULT 0,             -- CSV: toʻlov qilingan (faqat maʼlumot)
    sheet_refunded REAL DEFAULT 0,         -- CSV: qaytarilgan (faqat maʼlumot)
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    default_price REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS student_subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id),
    subject_id INTEGER NOT NULL REFERENCES subjects(id),
    amount_due REAL NOT NULL,
    UNIQUE(student_id, subject_id)
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_subject_id INTEGER NOT NULL REFERENCES student_subjects(id),
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL,                 -- ISO 8601, lokal vaqt
    staff_note TEXT,
    is_cancelled INTEGER DEFAULT 0,
    cancelled_at TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
```

`settings` jadvalida ikkita kalit ishlatiladi:
- `csv_url` — Google Sheets CSV export manzili;
- `my_directions` — xodim tanlagan yoʻnalishlar (JSON massiv, masalan
  `["Iqtisodiyot", "Tarix"]`).

Hisoblanadigan qiymatlar (bazada saqlanmaydi, SQL'da hisoblanadi):
- fan boʻyicha toʻlangan = shu `student_subject` ning `is_cancelled = 0`
  toʻlovlari yigʻindisi;
- fan holati: toʻlangan (paid ≥ due), qisman (0 < paid < due), toʻlanmagan (paid = 0);
- talaba umumiy qarzi = fanlar `amount_due` yigʻindisi − toʻlanganlar.

MUHIM: toʻlov yozuvi HECH QACHON oʻchirilmaydi (`DELETE` yoʻq). Faqat
`is_cancelled = 1` qilinadi.

## 4. CSV IMPORT — ANIQ SPETSIFIKATSIYA

Manba: Google Sheets'ning ochiq CSV export URL'i. URL `settings` jadvalida
(`key='csv_url'`) saqlanadi, sozlamalar boʻlimidan kiritiladi.

Haqiqiy fayl formati (namuna `docs/Ёзги мактаб 2025_2026-свод - 2025_2026-Ёзги мактаб.csv`):

- 1-qator — sarlavha, 2–3-qatorlar — ost-sarlavha/boʻsh. **Sarlavhalarga
  ishonma**: ustunlarni NOMI boʻyicha emas, **INDEKSI boʻyicha** oʻqi.
- Maʼlumot qatori deb faqat quyidagini qabul qil: `row[0]` butun son VA
  `row[2]` aynan 14 ta raqamdan iborat. Qolgan barcha qatorlar tashlab yuboriladi.
- Ustun indekslari:

| Indeks | Maʼno | Bazadagi ustun |
| --- | --- | --- |
| 1 | Toʻliq ismi | full_name |
| 2 | JSHSHIR (14 raqam) | jshshir |
| 3 | Telefon | phone |
| 4 | Kurs | course |
| 5 | Guruh | group_name |
| 6 | Yoʻnalish | direction |
| 7 | Taʼlim shakli | edu_form |
| 8 | Qarzdor fanlar soni | debt_subject_count |
| 9 | Bir fan narxi | per_subject_price |
| 10 | Yillik kontrakt summasi | contract_total |
| 11 | Grant foizi | grant_percent |
| 12 | Grant summasi | grant_amount |
| 13 | Shartnoma qarzdorligi | sheet_debt |
| 15 | Toʻlov qilingan (jadval boʻyicha) | sheet_paid |
| 16 | Qaytarilgan summa | sheet_refunded |

- **Summa parseri** (alohida funksiya `parse_amount(s: str) -> float` yoz va
  unit-test qil): kiruvchi qiymatlar shunday koʻrinishda boʻladi:
  `"  540 000,00   "`, `"  -     "`, `"- 2 160 000,00   "`, `""`, `"0%"`.
  Algoritm: trim → boʻsh yoki faqat `-` boʻlsa `0.0` → `%` belgisi boʻlsa matnligicha
  qoldir (faqat grant_percent uchun) → oddiy va uzluksiz (non-breaking, U+00A0)
  probellarni olib tashla → boshidagi `-` ni minus deb ol → `,` ni `.` ga
  almashtir → `float`.
- **Ism normalizatsiyasi**: fayldagi apostroflar aralash (`‘` U+2018, `’` U+2019,
  `'` U+0027). Saqlashda hammasini `ʻ` (U+02BB) ga keltir. Qidiruvda ham
  solishtirishdan oldin ikkala tomonni shu normalizatsiyadan oʻtkaz.
- **Sinxronlash algoritmi** (`jshshir` boʻyicha):
  1. Bazada bor → students qatorini yangila. `student_subjects` va `payments`
     jadvallariga TEGILMAYDI.
  2. Bazada yoʻq → yangi student qoʻshiladi.
  3. CSV'da yoʻq, bazada bor → HECH NARSA qilinmaydi (oʻchirilmaydi).
- Import tranzaksiya ichida bajarilsin; xato boʻlsa rollback va foydalanuvchiga
  xato matni koʻrsatilsin.
- Natija xabari: «Yangilandi: N, qoʻshildi: M, oʻtkazib yuborildi: K».
- CSV'dagi `sheet_paid` — **buxgalteriya tomonidan qabul qilingan umumiy toʻlov
  summasi** (haqiqiy pul manbai). Bu qiymat lokal toʻlovlarga avtomatik
  AYLANTIRILMAYDI — xodimning vazifasi shu summani (`unallocated = sheet_paid −
  hozirgi lokal toʻlovlar yigʻindisi`) talabaning fanlariga qoʻlda taqsimlash.
  Har bir toʻlov kiritilganda backend `unallocated` dan oshib ketmasligini
  tekshirsin (agar oshsa 400 xato: "Taqsimlanmagan mablagʻdan koʻp"). `sheet_paid`
  qayta import qilinganda yangilanadi (buxgalter yangi toʻlov kiritsa), shunda
  `unallocated` ham avtomatik oʻsadi.
- Import DOIM barcha yoʻnalishlarni oladi — xodimning yoʻnalish tanlovi
  (4.1-boʻlim) importga taʼsir qilmaydi, u faqat koʻrsatish filtri.

### 4.1 Xodimning yoʻnalishlari («Mening yoʻnalishlarim»)

Har bir xodim (har bir kompyuter/`.exe` nusxasi) roʻyxatdagi barcha yoʻnalishlar
ichidan FAQAT oʻzi javob beradigan bir nechtasini tanlab oladi:

- Sozlamalarda «Mening yoʻnalishlarim» boʻlimi: bazadagi barcha
  yoʻnalishlar (`SELECT DISTINCT direction FROM students ORDER BY direction`)
  checkbox roʻyxati sifatida chiqadi, tanlanganlari `settings.my_directions`
  ga JSON massiv qilib saqlanadi.
- Tanlov saqlangach BUTUN ILOVA shu filtrda ishlaydi: talabalar roʻyxati,
  qidiruv, statistika va eksportlar faqat tanlangan yoʻnalishdagi talabalarni
  koʻrsatadi. Filtrlash SERVER tomonda bajarilsin (`WHERE direction IN (...)`),
  frontend'da emas.
- `my_directions` boʻsh yoki saqlanmagan boʻlsa — hamma yoʻnalish koʻrinadi,
  lekin sahifa tepasida sariq banner chiqadi: «Yoʻnalishlaringizni tanlang»
  (bosilsa sozlamalar boʻlimiga olib oʻtadi).
- Talabalar tabidagi yoʻnalish select filtri ham faqat tanlangan yoʻnalishlarni
  variant qilib beradi.
- Sarlavha (header) qismida tanlangan yoʻnalishlar soni/nomlari koʻrsatilsin,
  masalan: «Yoʻnalishlar: Iqtisodiyot, Tarix (2)».

## 5. API ENDPOINTLAR (Flask, JSON)

| Metod va yoʻl | Vazifa |
| --- | --- |
| `GET /` | index.html |
| `GET /api/students?q=&group=&direction=&status=` | qidiruv + filtr. `q` ism/guruh/JSHSHIR boʻyicha (apostrof-normalizatsiya bilan, case-insensitive). Har qatorda: id, ism, guruh, jami qarz, toʻlangan, holat. `my_directions` filtri DOIM avtomatik qoʻllanadi |
| `GET /api/students/<id>` | profil: talaba maydonlari + fanlari (har birida due, paid, status) + toʻlovlar tarixi |
| `POST /api/students/<id>/subjects` | body: `{subject_name, amount_due}`. Fan `subjects` da boʻlmasa yaratiladi (default_price = amount_due) |
| `DELETE /api/student-subjects/<id>` | faqat bitta ham toʻlovi boʻlmasa oʻchirishga ruxsat; aks holda 400 |
| `POST /api/student-subjects/<id>/payments` | body: `{amount, staff_note}`. Javobda payment id — kvitansiya uchun |
| `POST /api/payments/<id>/cancel` | `is_cancelled=1`, `cancelled_at` yoziladi |
| `GET /api/payments/<id>/receipt.pdf` | kvitansiya PDF |
| `GET /api/subjects?q=` | autocomplete uchun fan nomlari |
| `POST /api/import` | CSV yuklab olib sinxronlash, natija JSON |
| `GET /api/directions` | bazadagi barcha yoʻnalishlar + qaysilari tanlangani |
| `GET/POST /api/settings` | csv_url va my_directions oʻqish/saqlash |
| `GET /api/stats?group=&direction=&date_from=&date_to=` | jami qarz / toʻlangan / qoldiq (umumiy va guruh kesimida) + davr boʻyicha toʻlovlar roʻyxati. `my_directions` filtri DOIM avtomatik qoʻllanadi |
| `GET /api/stats/export.csv` | statistika CSV (UTF-8 BOM bilan, Excel ochishi uchun) |
| `GET /api/stats/report.pdf` | statistik hisobot PDF |

## 6. INTERFEYS (bitta sahifa, 3 boʻlim — tab)

**Tab 1 — Talabalar (asosiy):**
- Tepada katta qidiruv maydoni (autofocus, har harfda real-time filtr,
  300 ms debounce), yonida guruh va yoʻnalish select filtrlari, «Yangilash»
  tugmasi va oxirgi import vaqti.
- Jadval: F.I.Sh, guruh, kurs, jami qarz, toʻlangan, qoldiq, holat belgisi
  (qizil = toʻlanmagan, sariq = qisman, yashil = toʻliq). Katta shrift (16px+),
  qator bosilsa profil ochiladi.
- ~4 700 talaba boʻladi: server 100 tadan sahifalab bersin.

**Tab 2 — Talaba profili (modal yoki panel):**
- Talaba maʼlumotlari + «Jadval boʻyicha: qarzdor fanlar soni N, toʻlangan X»
  (CSV'dan kelgan maʼlumot).
- Agar biriktirilgan fanlar soni CSV'dagi `debt_subject_count` dan farq qilsa —
  sariq ogohlantirish chiziqchasi: «Diqqat: jadvalda N ta fan, bu yerda M ta».
- Fanlar roʻyxati: nomi, summa, toʻlangan, holat, «Toʻlov» tugmasi.
- «Fan qoʻshish» formasi: fan nomi (datalist autocomplete `/api/subjects` dan,
  tanlanganda narxi avtomatik toʻladi, lekin oʻzgartirsa boʻladi) + summa.
- Toʻlov formasi: summa (qisman ruxsat, 0 dan katta, qoldiqdan oshsa ogohlantirish
  lekin taqiq YOʻQ) + xodim izohi. Saqlangach kvitansiya PDF yangi tabda ochiladi.
- Toʻlovlar tarixi: sana, fan, summa, izoh, holat; har qatorda «Bekor qilish»
  (tasdiq soʻraladi). Bekor qilingan qator oʻchik/ustidan chizilgan koʻrinadi.

**Tab 3 — Statistika:**
- Filtr: yoʻnalish, guruh, sana oraligʻi.
- Kartochkalar: jami qarz, jami toʻlangan, qoldiq.
- Guruh kesimida jadval + davr boʻyicha toʻlovlar roʻyxati (buxgalteriya uchun).
- «CSV yuklab olish» va «PDF hisobot» tugmalari.
- Sozlamalar shu tabda pastda: (1) CSV URL maydoni; (2) «Mening
  yoʻnalishlarim» — checkbox roʻyxat + «Saqlash» tugmasi (4.1-boʻlimga qarang).

Dizayn: toza, oq fon, tizim shriftlari, ortiqcha bezaksiz. Hamma matnlar
oʻzbek lotin alifbosida, `oʻ/gʻ` uchun U+02BB, tutuq uchun U+02BC ishlatilsin
(masalan: «Toʻlov», «Maʼlumot», «Qoʻshish»).

## 7. PDF

**Kvitansiya** (A5): sarlavha «TOʻLOV KVITANSIYASI», kvitansiya № (payment id),
sana-vaqt, talaba F.I.Sh, JSHSHIR, guruh, fan nomi, toʻlov summasi (raqam va
soʻz bilan emas — faqat raqam, `1 080 000,00 soʻm` formatida), shu fan boʻyicha
jami toʻlangan / qoldiq, xodim izohi, imzo joyi.

**Statistik hisobot** (A4): sarlavha, filtr tavsifi, umumiy kartochka
raqamlari, guruh kesimidagi jadval.

Kirill/lotin harflar toʻgʻri chiqishi uchun reportlab'ga TTF shrift
(`DejaVuSans.ttf`) qoʻshib registratsiya qil va PyInstaller'ga `--add-data`
bilan kirit.

## 8. QURISH TARTIBI (shu ketma-ketlikda ishla)

1. `db.py` — schema + ulanish. `parse_amount` bilan birga `importer.py` ni yoz,
   `parse_amount` uchun 6 ta test holatini oddiy `assert` bilan tekshir.
2. `main.py` — barcha API endpointlar (avval JSON, UI keyin).
3. `index.html` + `app.js` + `style.css` — uch tab.
4. `pdf_gen.py` — kvitansiya, keyin hisobot.
5. `build.bat`:
   ```bat
   pyinstaller --onefile --name YozgiMaktab ^
     --add-data "app/templates;app/templates" ^
     --add-data "app/static;app/static" ^
     --add-data "app/fonts;app/fonts" ^
     app/main.py
   ```
   PyInstaller ichida resurslarga yoʻl `sys._MEIPASS` orqali olinsin;
   `data.db` esa DOIM `.exe` yonida (`os.path.dirname(sys.executable)`) tursin —
   `_MEIPASS` ichida EMAS, aks holda maʼlumot yoʻqoladi.

## 9. QABUL MEZONLARI (oʻzing tekshirib chiq)

- [ ] Namuna CSV import qilinganda ~4 694 talaba kiradi, dublikatsiz.
- [ ] Import ikkinchi marta bosilsa: «yangilandi 4694, qoʻshildi 0» va mavjud
      toʻlovlar joyida qoladi.
- [ ] `"- 2 160 000,00   "` → `-2160000.0`, `"  -     "` → `0.0` parse boʻladi.
- [ ] `O'G'LI`, `O‘G‘LI`, `OʻGʻLI` yozib qidirilsa ham bir xil talaba topiladi.
- [ ] Qisman toʻlov: 540 000 dan 200 000 toʻlansa holat «qisman», qoldiq 340 000.
- [ ] Toʻlov bekor qilinsa summalar qayta hisoblanadi, yozuv bazada qoladi.
- [ ] Kvitansiya PDF ochiladi, oʻzbekcha harflar toʻgʻri koʻrinadi.
- [ ] Sozlamalarda 2 ta yoʻnalish tanlansa: talabalar roʻyxati, qidiruv va
      statistika faqat shu 2 yoʻnalishni koʻrsatadi; tanlov olib tashlansa
      hammasi qaytadan koʻrinadi.
- [ ] Yoʻnalish tanlangan holda import qilinsa ham BARCHA yoʻnalishdagi
      talabalar bazaga tushadi (filtr faqat koʻrsatishga taʼsir qiladi).
- [ ] Internet oʻchiq holda ilova toʻliq ishlaydi (importdan tashqari).
- [ ] `.exe` toza Windows mashinada Python oʻrnatilmagan holda ishga tushadi.

# Summer Remedial Program Viewer

A comprehensive digital management system designed for Higher Education
Institutions (HEIs) to streamline, track, and monitor the summer credit
recovery process for academic failed students.

## Key Features

* **Academic Monitoring**: Track student registration, attendance, and
  grading in summer remedial courses.
* **Financial Routing**: Automatically route and allocate student tuition
  payments directly to their respective failed subjects.
* **Student Tracking**: Real-time status dashboards for students retaking
  specific modules.
* **Automated Reports**: Generate comprehensive academic and financial
  audits for university administration.

---

# Yozgi Maktab Toʻlov Nazorati

OTM (Oliy Taʼlim Muassasasi) registrator ofisi xodimlari uchun yozgi maktabga
qolib ketgan talabalarning fanlar boʻyicha toʻlovlarini boshqarish, kuzatish
va hisobotini yuritish uchun **lokal desktop ilova**.

Bitta ishga tushuvchi `.exe` fayl (Windows), oʻrnatishsiz ishlaydi, butun
amaliy ish (toʻlov qayd etish, tarix, hisobot) **lokal bazada, internetsiz**
bajariladi. Internet faqat "Yangilash" tugmasi bosilganda, Google Sheets'dan
talabalar roʻyxatini yuklab olish uchun ishlatiladi.

## Asosiy imkoniyatlar

- **Talabalar roʻyxati**: tez qidiruv (F.I.Sh, guruh, JSHSHIR boʻyicha),
  guruh / yoʻnalish / taʼlim shakli / holat boʻyicha bir-biriga bogʻlangan
  (cascading) filtrlar
- **Google Sheets CSV import**: mavjud talaba yangilanadi, toʻlov tarixi
  saqlanib qoladi; xodim qoʻlda tuzatgan maydonlar keyingi importda ustidan
  yozilmaydi
- **Fan biriktirish va toʻlov**: xodim fan nomini yozadi (avtomatik taklif
  bilan) va summasini kiritadi (tayyor tanlovlar yoki qoʻlda); qisman toʻlovga
  ruxsat
- **Buxgalteriya toʻlovi asosida holat**: talaba holati (toʻlangan / qisman /
  toʻlanmagan) buxgalteriya jadvalidagi haqiqiy toʻlov summasiga qarab
  hisoblanadi
- **Kompyuter injiniringi fanlarini avtomatik import**: HEMIS'dan tayyorlangan
  qarzdor fanlar roʻyxati F.I.Sh + Guruh boʻyicha talabalarga bogʻlanadi
- **Avtomatik taqsimlash**: buxgalteriya toʻlagan, lekin hali fanlarga
  taqsimlanmagan summa xodim belgilagan ustuvorlik tartibida avtomatik
  taqsimlanadi
- **Telefon bilan bogʻlanish belgisi**: xodim talaba bilan bogʻlanganini
  belgilaydi, shu boʻyicha filtrlaydi
- **PDF hujjatlar**: har bir toʻlovdan keyin kvitansiya, guruh kesimidagi
  statistik hisobot, bitta talaba uchun toʻliq fanlar hisoboti
- **Eksport**: guruh kesimida CSV/PDF, talaba-fan tafsilotlari CSV, bitta
  talaba uchun alohida PDF

## Texnik stack

| Qism | Texnologiya |
| --- | --- |
| Backend | Python + Flask |
| Frontend | Vanilla HTML/CSS/JavaScript (build step yoʻq) |
| Baza | SQLite (bitta fayl) |
| PDF | ReportLab (tizim Arial shrifti orqali) |
| Paketlash | PyInstaller (`--onefile`) |

## Loyiha tuzilishi

```
app/
  main.py          # Flask ilova, barcha API endpointlar
  db.py            # SQLite schema va migratsiya
  importer.py      # Google Sheets CSV import mantigʻi
  pdf_gen.py       # Kvitansiya va hisobot PDF generatsiyasi
  paths.py         # PyInstaller bilan ishlaydigan yoʻl aniqlash
  data/            # Bundle qilingan statik resurslar (KI fanlar roʻyxati)
  static/          # app.js, style.css
  templates/        # index.html
docs/              # Texnik topshiriq va qoʻllanmalar (maxfiy maʼlumotlar
                     .gitignore orqali repoga tushmaydi)
scripts/           # Bir martalik maʼlumot tayyorlov skriptlari
run_app.py         # Kirish nuqtasi (.exe va `python run_app.py` uchun)
build.bat          # PyInstaller build skripti
```

## Ishga tushirish (dasturchi muhiti)

```bash
pip install -r requirements.txt
python run_app.py
```

Brauzer avtomatik `http://127.0.0.1:8765` manzilida ochiladi.

## `.exe` qurish

```bash
build.bat
```

Natija: `dist/YozgiMaktab.exe` — mustaqil ishga tushuvchi fayl, `data.db`
uni ishga tushirgan papkada avtomatik yaratiladi.

## Sozlash

Ilova ichidagi **Sozlamalar** boʻlimida:

1. **Google Sheets CSV URL** — talabalar roʻyxati manbai. Google Sheets'ni
   `Fayl → Baham koʻrish → Vebga eʼlon qilish → CSV` shaklida eʼlon qilib,
   olingan havolani kiriting.
2. **Mening yoʻnalishlarim** — xodim faqat javobgar boʻlgan yoʻnalish(lar)ni
   tanlaydi, butun ilova (roʻyxat, statistika, eksport) shu filtrda ishlaydi.

### CSV formati (namuna, haqiqiy maʼlumot emas)

| № | F.I.Sh | JSHSHIR | Telefon | Kurs | Guruh | Yoʻnalish | Taʼlim shakli | Qarzdor fanlar soni |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MISOLOV MISOL MISOLOVICH | 12345678901234 | 998901234567 | 1-kurs | KI_25-01 | Kompyuter injiniringi | Kunduzgi | 3 |

`JSHSHIR` — yagona kalit, import shu boʻyicha mavjud talabani yangilaydi
yoki yangisini qoʻshadi (toʻlov tarixi hech qachon oʻchirilmaydi).

## Kompyuter injiniringi fanlarini tayyorlash

HEMIS'dan olingan `.xlsx` fayl (oʻzlashtirish qaydnomasi) asosida bundle
qilingan CSV yaratish uchun:

```bash
python scripts/prepare_ki_subjects.py
```

Bu skript `docs/hemis_kunduzgi_fanlar.xlsx` faylini oʻqib,
`app/data/ki_debt_subjects.csv` va `app/data/ki_subjects_order.csv`
fayllarini yangilaydi (ikkalasi ham `.exe`ga avtomatik bundle qilinadi).

## Maxfiylik

Ilova internetga **faqat** "Yangilash" tugmasi bosilganda chiqadi. Talabalar
maʼlumoti (JSHSHIR, telefon, toʻlov tarixi) faqat lokal `data.db` faylida
saqlanadi va hech qayerga yuborilmaydi. `docs/` papkasidagi haqiqiy CSV/XLSX
manba fayllari `.gitignore` orqali versiya nazoratidan chiqarib tashlangan.

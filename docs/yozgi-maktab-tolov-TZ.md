# TZ: Yozgi Maktab Toʻlov Nazorati Ilovasi

## 1. Umumiy maqsad

OTM (Oliy Taʼlim Muassasasi) registrator ofisi xodimlari uchun yozgi maktabga qolib ketgan talabalarning fanlar boʻyicha toʻlovlarini boshqarish, kuzatish va hisobotini yuritish uchun **lokal desktop ilova** (standalone `.exe`).

Manba maʼlumot Google Sheets'da yuritiladi (talabalar roʻyxati, qolgan fanlari), ilova esa bu maʼlumotni CSV orqali import qiladi va **butun amaliy ish (toʻlov qayd etish, tarix, hisobot) lokal bazada, internetsiz** ishlaydi.

## 2. Texnik stack

- **Backend**: Python (FastAPI yoki Flask) — lokal serverda ishga tushadi (masalan `127.0.0.1:PORT`)
- **Frontend**: brauzerda ochiladigan veb-interfeys (PWA yondashuvi), backend bilan bir xil `.exe` ichida paketlanadi
- **Baza**: SQLite (bitta fayl, oson backup, tashqi server shart emas)
- **Paketlash**: PyInstaller (yoki tengdoshi) orqali bitta ishga tushuvchi `.exe` fayl — oʻrnatishsiz, muammosiz ishga tushishi kerak (Windows uchun birinchi navbatda)
- **Internet aloqasi**: FAQAT "Yangilash" tugmasi bosilganda, foydalanuvchi bergan Google Sheets CSV export URL manziliga soʻrov yuboriladi. Boshqa hech qanday holatda dastur tashqariga chiqmaydi (maxfiylik talabi).

## 3. Maʼlumotlar modeli (boshlangʻich, CSV namunasi bilan aniqlashtiriladi)

### 3.1 Talaba (Students)
- `id` (lokal, avtomatik)
- `hemis_id` / `jshshir` — **noyob kalit**, CSV bilan sinxronlashda talabani aniqlash uchun
- F.I.Sh
- Guruh / yoʻnalish (statistik hisobot uchun muhim)
- Telefon (agar CSV'da boʻlsa)
- boshqa CSV ustunlari (aniq ustunlar keyin qoʻshiladi)

### 3.2 Fanlar (Subjects)
- `id`
- Fan nomi
- Standart narx (birinchi marta qoʻlda kiritiladi, keyin autocomplete uchun ishlatiladi)

### 3.3 Talaba-Fan bogʻlanishi (StudentSubjects)
- `student_id`
- `subject_name` (yozilganda mavjud fanlar taklif qilinadi — autocomplete)
- `amount_due` — belgilangan summa
- `amount_paid` — jami toʻlangan summa (toʻlovlar yigʻindisidan hisoblanadi)
- `status` — toʻlangan / qisman toʻlangan / toʻlanmagan (avtomatik hisoblanadi)

### 3.4 Toʻlovlar tarixi (Payments)
- `id`
- `student_subject_id`
- `amount` — toʻlov summasi (qisman toʻlov ruxsat etiladi)
- `paid_at` — sana/vaqt
- `staff_note` — kim kiritdi (erkin matn yoki tanlov)
- `is_cancelled` — bekor qilingan toʻlovlarni belgilash uchun (oʻchirilmaydi, faqat bekor qilinadi — audit uchun)

## 4. Funksional talablar

### 4.1 CSV Import / Yangilash
- Bosh sahifada "Yangilash" tugmasi
- Google Sheets'ning ochiq CSV export URL manzilini sozlamalarda saqlash imkoniyati
- Bosilganda: URL'dan CSV yuklab olinadi → `hemis_id`/`jshshir` boʻyicha solishtiriladi:
  - Mavjud talaba → maʼlumotlari yangilanadi, **toʻlov tarixi saqlanib qoladi**
  - Yangi talaba → qoʻshiladi
- Import natijasi haqida qisqa xabar (nechta yangilandi, nechta qoʻshildi)

### 4.2 Dashboard (asosiy ekran)
- Talabalarni qidirish: F.I.Sh, guruh, JSHSHIR/HEMIS ID boʻyicha, **maksimal tez va qulay** (real-time filter, katta shrift, minimal bosishlar)
- Har bir talaba qatorida: ism, guruh, umumiy qarz, toʻlangan, qolgan holat (rangli belgi: qizil/sariq/yashil)

### 4.3 Talaba profili / Toʻlov qilish
- Talabani tanlaganda: uning barcha fanlari va toʻlov holati koʻrinadi
- **Fanga biriktirish**: xodim fan nomini yozadi (mavjud boʻlsa autocomplete taklif qiladi) + summasini kiritadi
- **Toʻlov kiritish**: fan tanlanadi, toʻlov summasi kiritiladi (qisman toʻlovga ruxsat)
- Har bir toʻlovdan keyin PDF kvitansiya generatsiya qilinadi (4.5 ga qarang)
- Xato kiritilgan toʻlovni **bekor qilish** imkoniyati (yozuv oʻchirilmaydi, faqat "bekor qilingan" deb belgilanadi)

### 4.4 Statistika / Hisobotlar
- Yoʻnalish/guruh boʻyicha filtrlash
- Jami qarz, jami toʻlangan, qolgan qarz — umumiy va guruh kesimida
- Kunlik/davr boʻyicha toʻlovlar roʻyxati (buxgalteriya kunlik qoʻlda solishtirishi uchun)
- Excel/CSV yoki PDF koʻrinishida eksport qilish imkoniyati

### 4.5 PDF Generatsiya
- **Toʻlov kvitansiyasi**: talaba F.I.Sh, fan nomi, toʻlangan summa, sana, xodim izohi — har bir toʻlovdan keyin generatsiya qilinadi (xodim oʻzi uchun saqlaydi/chop etadi)
- **Statistik hisobot**: yoʻnalish/guruh boʻyicha jamlangan maʼlumot, xodimlar uchun

## 5. Muhim cheklovlar

- Ilova internetga faqat CSV import paytida chiqadi, boshqa hech qachon
- Bir nechta kompyuterda mustaqil ishlaydi, sinxronizatsiya shart emas — har biri oʻz lokal bazasiga ega
- CSV import mavjud toʻlov tarixini hech qachon oʻchirmasligi kerak
- Ilova `.exe` sifatida ishga tushishi kerak, alohida Python oʻrnatish yoki muhit sozlash talab qilinmasin

## 6. Keyingi qadam (development davomida aniqlashtiriladi)

- CSV'ning aniq ustun tuzilishi (namuna fayl asosida) — bu maydonlar modelini aniq belgilaydi
- Windows uchun test qilinadigan `.exe` build jarayoni
- PDF kvitansiya va hisobot dizayni (shablon)


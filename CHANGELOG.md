# Oʻzgarishlar tarixi

Format [Keep a Changelog](https://keepachangelog.com/) asosida.

## [Unreleased]

### Qoʻshildi
- Talabalar boʻlimidagi asosiy toolbar'ga «💰 Taqsimlash» tugmasi — KI fanlar
  tabiga oʻtmasdan toʻgʻridan-toʻgʻri taqsimlashni ishga tushirish
- Telefon bilan bogʻlanish belgisi: har bir talaba uchun ✅/☎️ tugma va shu
  boʻyicha filtr (Bogʻlanildi / Bogʻlanilmadi)
- Talabalar filtriga «Taʼlim shakli» (Kunduzgi/Sirtqi/Masofaviy) qoʻshildi
- Alohida **«Qidiruv»** boʻlimi: talabani topib, uning qarzdor/toʻlangan
  fanlari, toʻlovlar tarixi va PDF hisobotini bitta joyda koʻrish
- Eksport boʻlimida bitta talabani qidirib, aynan shu talaba uchun PDF
  yuklab olish imkoniyati
- Bitta talaba uchun toʻliq fanlar hisoboti (PDF)
- Talaba-fan tafsilotlari CSV eksporti — har bir talaba uchun har bir fan
  boʻyicha toʻlangan/toʻlanmagan holati alohida qatorda

### Oʻzgartirildi
- Umumiy toʻlov holati (toʻlangan/qisman/toʻlanmagan) endi buxgalteriya
  toʻlagan summaga (`sheet_paid`) asoslanadi, xodim taqsimlagan summaga emas
- KI fanlar ustuvorligining standart tartibi endi oʻquv reja tartibida
  (1-kurs birinchi, har bir kursda semestr boʻyicha) — avval talabalar
  qarzdorlik qatorlariga bogʻliq tasodifiy tartibda edi
- Talaba profilidagi «Tahrirlash» tugmasi joyi — modal oynaning yopish (X)
  tugmasi bilan toʻqnashmasligi uchun chapga suriladi
- Statistika/Eksport/Sozlamalar bitta tabdan uchta alohida boʻlimga
  ajratildi

### Tuzatildi
- Talaba umumiy holati hisoblanishida fanlar hali biriktirilmagan
  (`due = 0`) holatda buxgalteriya toʻlovi mavjud boʻlsa ham notoʻgʻri
  «toʻlangan» koʻrsatilishi

## [0.2.0] — Kompyuter injiniringi avtomatlashtirish

### Qoʻshildi
- HEMIS'dan olingan oʻzlashtirish qaydnomasini (`.xlsx`) bundle qilingan
  CSV'ga aylantiruvchi tayyorlov skripti (`scripts/prepare_ki_subjects.py`)
- Sozlamalarda «Kompyuter injiniringi import» tugmasi — qarzdor fanlar
  roʻyxatini F.I.Sh + Guruh boʻyicha talabalarga avtomatik biriktiradi
- «KI fanlar» boʻlimi: xodim fanlar ustuvorligini (↑/↓ bilan) belgilaydi
- «Taqsimlash» funksiyasi: buxgalteriya toʻlagan, lekin taqsimlanmagan
  mablagʻni ustuvorlik tartibida fanlarga avtomatik yozadi (qayta ishga
  tushirish xavfsiz — ortiqcha toʻlov yozilmaydi)

## [0.1.0] — Boshlangʻich versiya

### Qoʻshildi
- Talabalar roʻyxati: qidiruv, guruh/yoʻnalish/holat boʻyicha bir-biriga
  bogʻlangan (cascading) filtrlar, sahifalash
- Google Sheets CSV import: mavjud talaba yangilanadi, yangi talaba
  qoʻshiladi, toʻlov tarixi saqlanib qoladi
- Fan biriktirish va qisman toʻlovga ruxsat beruvchi toʻlov kiritish
- Toʻlovni bekor qilish (audit uchun yozuv saqlanadi, faqat belgilanadi)
- Har bir toʻlovdan keyin PDF kvitansiya
- Statistika: guruh kesimida jami qarz/toʻlangan/qoldiq, davr boʻyicha
  toʻlovlar roʻyxati
- CSV/PDF eksport
- «Mening yoʻnalishlarim» — xodim faqat javobgar boʻlgan yoʻnalish(lar)ni
  tanlab, butun ilovani shu filtrda ishlatishi
- Talaba maʼlumotlarini JSHSHIR/guruh boʻyicha qoʻlda tahrirlash — tuzatilgan
  maydonlar keyingi CSV importda ustidan yozilmaydi
- Buxgalteriya toʻlagan umumiy summani (`sheet_paid`) fanlarga taqsimlashda
  taqsimlanmagan mablagʻdan oshib ketmaslik nazorati
- PyInstaller orqali bitta `.exe` fayl sifatida paketlash

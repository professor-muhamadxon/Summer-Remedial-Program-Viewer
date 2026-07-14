Bu papka ilova ichiga bundle qilinadigan (.exe fayliga qo'shiladigan)
fanlar bo'yicha statik ma'lumotlarni saqlaydi. Papka tarkibi .gitignore
orqali versiya nazoratidan chiqarilgan, chunki fayllarda talabalarning
F.I.Sh va guruh nomlari bo'ladi.

Kutilayotgan fayllar:

  ki_debt_subjects.csv
    Har bir (kurs, talaba, guruh, fan) uchun bir qator — talaba shu
    fandan qarzdor ekanini bildiradi. Ustunlar: kurs,full_name,
    group_name,subject_name

  ki_subjects_order.csv
    Kompyuter injiniringi fanlarining standart (o'quv reja) tartibi.
    Ustun: subject_name

Ikkala fayl ham scripts/prepare_ki_subjects.py skripti orqali
docs/hemis_kunduzgi_fanlar.xlsx asosida avtomatik yaratiladi:

    python scripts/prepare_ki_subjects.py

Ilova bu fayllarni app/main.py dagi KI_CSV_PATH va KI_ORDER_CSV_PATH
orqali o'qiydi (paths.resource_path("data", ...)). build.bat bu papkani
--add-data "app/data;data" bilan .exe ichiga bundle qiladi.

Loyihani yangi joyda ishga tushirishdan oldin, avval yuqoridagi skriptni
ishga tushirib, shu ikki faylni generatsiya qiling.

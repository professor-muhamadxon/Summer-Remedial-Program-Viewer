Bu papka bir martalik maʼlumot tayyorlov skriptlarini saqlaydi. Papka
tarkibi .gitignore orqali versiya nazoratidan chiqarilgan, chunki
skriptlar muassasaga xos manba fayllar (masalan HEMIS eksportlari)
bilan ishlaydi va ularning kodi yoki natijasi maxfiy tuzilmani ochib
qo'yishi mumkin.

Kutilayotgan skript:

  prepare_ki_subjects.py
    docs/hemis_kunduzgi_fanlar.xlsx faylini (HEMIS'dan olingan
    Kompyuter injiniringi kunduzgi talabalarining oʻzlashtirish
    qaydnomasi) oʻqiydi va undan faqat 0 ball (yaʼni qarzdor) boʻlgan
    fanlarni ajratib, ilova ichiga bundle qilinadigan sodda CSV
    formatiga aylantiradi:

      app/data/ki_debt_subjects.csv     — talaba boʻyicha qarzdor fanlar
      app/data/ki_subjects_order.csv    — fanlarning standart tartibi

    Ishga tushirish:

        python scripts/prepare_ki_subjects.py

    Talab qilinadigan kutubxona: openpyxl (requirements.txt ichida bor).

xlsx manba fayli yangilansa (yangi oʻquv yili, yangi guruhlar va h.k.),
shu skriptni qayta ishga tushirib, app/data/ ichidagi fayllarni yangilang.

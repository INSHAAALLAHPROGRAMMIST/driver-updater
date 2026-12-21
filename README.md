# Driver Updater

Windows drayverlarini faqat rasmiy Microsoft manbalaridan yangilaydigan, reklamasiz va bepul dastur.

Sahifasi va yuklab oliş: [asqotar.uz/ilova/driver-updater](https://asqotar.uz/ilova/driver-updater/)

<img src="docs/ekran-yangilash.png" width="420" alt="Driver Updater: yangilaş bölimi"> <img src="docs/ekran-qidiruv.png" width="420" alt="Driver Updater: drayver qidiriş"> <img src="docs/ekran-offline.png" width="420" alt="Driver Updater: internetsiz kompyuter"> <img src="docs/ekran-zaxira.png" width="420" alt="Driver Updater: zaxira">

## Nima qiladi

| Sahifa | Imkoniyat |
|---|---|
| Yangilash | Windows Update'dagi yangi drayverlarni topadi va o'rnatadi. Avval tiklash nuqtasi tuzishi mumkin. |
| Offline kompyuter | Internetsiz kompyuterning qurilmalar ro'yxatini oladi, boshqa kompyuterda ularga drayver yuklaydi, keyin o'rnatadi. |
| Zaxira | O'rnatilgan uchinchi tomon drayverlarini nusxalaydi va qayta tiklaydi. |

### Offline kompyuter uchun

1. Internetsiz kompyuterda **Ro'yxatni saqlash**: ish stolida `qurilmalar.json` paydo bo'ladi.
2. Faylni internetli kompyuterga olib o'ting, **Ro'yxatni ochish**, qurilmalarni belgilang, **Tanlanganlarni yuklash**.
3. Ish stolidagi `Drayverlar\INF` papkasini fleshkada qaytarib, **Papkadan o'rnatish**.

Drayver [Microsoft Update Catalog](https://www.catalog.update.microsoft.com/) dan tanlanganda quyidagilar tekshiriladi:

- paket o'sha kompyuterning Windows build'iga va arxitekturasiga mos;
- qurilmaning Hardware ID'si paket ro'yxatida bor;
- o'rnatilgan ishlab chiqaruvchi drayveridan yangiroq (drayver sanasi va versiyasi bo'yicha);
- yuklangan faylning SHA-256 yig'indisi katalogdagi bilan bir xil.

## Yuklab olish

Tayyor `DriverUpdater.exe` [Releases](https://github.com/INSHAAALLAHPROGRAMMIST/driver-updater/releases/latest) sahifasida. Python o'rnatish shart emas. EXE raqamli imzolanmagan, shuning uchun Windows SmartScreen ogohlantirishi mumkin.

## Ishga tushirish

Windows 10/11 va Python 3.10+ kerak.

```powershell
pip install -r requirements.txt
```

```powershell
python -m driverup
```

O'rnatish, zaxira va tiklash uchun administrator huquqi kerak; dasturda buning tugmasi bor.

Bitta EXE yig'ish: `build_exe.bat` (natija `dist\DriverUpdater.exe`).

## Sinovlar

```powershell
python -m pytest
```

## Tuzilishi

```
driverup/
  devices.py    qurilmalarni yig'ish, ro'yxat fayli, qidiruv so'zlari
  match.py      Windows build mosligi va "yangiroqmi" qoidalari
  catalog.py    Microsoft Update Catalog bilan ishlash
  fetcher.py    mos paketni tanlash va yuklash
  winupdate.py  Windows Update API
  pnp.py        pnputil va expand
  system.py     buyruqlar, yo'llar, administrator, jurnal
  ui/           oyna, har sahifa alohida faylda
tests/          sof mantiq sinovlari (internet kerak emas)
```

## Nima sinalgan, nima sinalmagan

Windows 10 (build 19045) noutbukida sinalgan: qurilmalarni o'qish, Windows Update qidiruvi, katalogdan paket tanlash, bitta paketni yuklash, tekshirish va ochish, oynaning ochilishi.

**Qo'lda sinalmagan:** drayver o'rnatish, zaxira olish, tiklash, tiklash nuqtasi va Windows 11. Muhim kompyuterda ishlatishdan oldin tiklash nuqtasi va zaxira oling.

## Cheklovlar

- Katalogning rasmiy API'si yo'q, dastur uning sahifalarini o'qiydi. Sayt o'zgarsa, `catalog.py` yangilanishi kerak.
- Har bir so'rovning faqat birinchi 25 natijasi ko'riladi, shuning uchun mos paket bo'lsa ham topilmasligi mumkin.
- Katalog paket sahifasida ko'pi bilan 300 ta Hardware ID ko'rsatadi.

Jurnal: `%APPDATA%\DriverUpdater\driverup.log`.

## Litsenziya

[Hippocratic License 3.0 va qo'shimcha shartlar](LICENSE) ([o'zbekcha tushuntirish](LICENSE-uz.md)).

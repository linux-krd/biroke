<div align="center">

<img src="icons/safe-pin-svgrepo-com.png" width="96" alt="bîroke">

# bîroke

Sticky notes for the Ubuntu desktop

[کوردی](#ku) | [فارسی](#fa) | [العربية](#ar) | [English](#en)

</div>

---
![](https://github.com/linux-krd/biroke/blob/main/Screenshot_From_2026-12-26_01-13-50.jpg)
---
<a id="ku"></a>
<div dir="rtl">

## کوردی

**bîroke** بەرنامەیەکی سادەی تێبینیی لکاوە بۆ دێسکتۆپی ئوبونتو.

- چەندین تێبینی، لەگەڵ پاشەکەوتکردنی خۆکار
- قفڵکردنی شوێنی تێبینی
- حەوت ڕەنگ
- نووسین لە ڕاست بۆ چەپ و چەپ بۆ ڕاست
- لیستی ئەرک: `[ ]` و `[X]`
- فۆنتی Vazir و IBM Plex
- کوردی، فارسی، عەرەبی و ئینگلیزی

**دامەزراندن:** فایلی `.deb` لە بەشی Releases دابەزێنە و ئەم فەرمانە جێبەجێ بکە:

</div>

```bash
sudo apt install ./biroke_1.3.1_all.deb
```

---

<a id="fa"></a>
<div dir="rtl">

## فارسی

**bîroke** یک برنامه‌ی ساده‌ی یادداشت چسبان برای دسکتاپ اوبونتو است.

- چند یادداشت هم‌زمان، با ذخیره‌ی خودکار
- قفل کردن جای یادداشت
- هفت رنگ
- نوشتن راست به چپ و چپ به راست
- فهرست کارها: `[ ]` و `[X]`
- فونت‌های Vazir و IBM Plex
- کوردی، فارسی، عربی و انگلیسی

**نصب:** فایل `.deb` را از بخش Releases دانلود و این دستور را اجرا کنید:

</div>

```bash
sudo apt install ./biroke_1.3.1_all.deb
```

---

<a id="ar"></a>
<div dir="rtl">

## العربية

**bîroke** تطبيق بسيط للملاحظات اللاصقة على سطح مكتب أوبونتو.

- عدة ملاحظات مع الحفظ التلقائي
- قفل موضع الملاحظة
- سبعة ألوان
- الكتابة من اليمين إلى اليسار ومن اليسار إلى اليمين
- قوائم المهام: `[ ]` و `[X]`
- خطّا Vazir و IBM Plex
- الكردية والفارسية والعربية والإنجليزية

**التثبيت:** نزّل ملف `.deb` من قسم Releases ثم نفّذ الأمر:

</div>

```bash
sudo apt install ./biroke_1.3.1_all.deb
```

---

<a id="en"></a>

## English

**bîroke** is a simple sticky-note app for the Ubuntu desktop.

- Multiple notes, saved automatically
- Lock a note in place
- Seven colors
- Right-to-left and left-to-right writing
- Task lists: `[ ]` and `[X]`
- Vazir and IBM Plex fonts
- Kurdish, Persian, Arabic and English

**Install:** download the `.deb` file from Releases, then run:

```bash
sudo apt install ./biroke_1.3.1_all.deb
```

**Run from source:**

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 librsvg2-common
python3 biroke.py
```

To use the bundled fonts from source, copy `fonts/*.ttf` to `~/.local/share/fonts/`.

| Shortcut | Action |
|---|---|
| `Ctrl` + `N` | New note |
| `Ctrl` + `T` | Toggle task on the current line |

Notes are stored in `~/.local/share/biroke/notes.json`.

---

## Credits

Fonts: [Vazirmatn](https://github.com/rastikerdar/vazirmatn) and [IBM Plex](https://github.com/IBM/plex), both under the SIL Open Font License. Some icons come from [SVG Repo](https://www.svgrepo.com).

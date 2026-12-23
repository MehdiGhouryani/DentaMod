# DentaMod

طراحی مفهومی اپلیکاتور ماژولار بی‌حسی دندان‌پزشکی با دو گریپ قابل‌تعویض · نسخهٔ ۰٫۷

**[دانلود بستهٔ دانشگاهی](https://github.com/MehdiGhouryani/DentaMod/raw/refs/heads/main/submission/DentaMod-07.zip)** · [نقشه‌های A3](submission/Drawings-A3.pdf) · [گزارش دوصفحه‌ای](submission/Report-FA.pdf)

پس از استخراج، `CAD/DentaMod07.step` را در SolidWorks باز کنید. مدل آموزشی است و برای استفادهٔ بالینی طراحی نشده است.

![نمای انفجاری مجموعهٔ ۱۱ قطعه‌ای](src/exploded.jpg)

برای بازسازی مدل با CadQuery 2.7 و فونت DejaVu Sans، دستور `python src/build.py` را اجرا کنید. سپس با ReportLab 4.4 و `python src/review.py` قطعات مجزا و برگهٔ بازبینی را بسازید.

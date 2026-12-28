# Brief to Cut برای سازندگان ویدئوی یوتیوب

[English](README.md) · [نمونهٔ سناریوی فارسی](skills/brief-to-cut/references/example-fa.json)

با یک موضوع شروع کن و سناریو، متن روی تصویر، طرح هر صحنه، عنوان، توضیحات، زیرنویس و نسخهٔ قابل بازبینی ویدئو را بگیر. خروجی عمودی یا افقی است. زبان پیش‌فرض انگلیسی است. [نمونه‌های هر هشت زبان](docs/languages.md) را ببین.

## کدام مسیر را انتخاب کنم؟

- **Simple Mode** برای ساخت داخل ChatGPT است. اگر ویدیوی اصلی و شورت‌ها را به شکل فایل MP4 گرفته‌ای، همان‌ها را بازبینی و ذخیره کن. لازم نیست برای ساخت دوبارهٔ آن‌ها پایتون نصب کنی.
- **Automation Mode** برای ساخت منظم و آپلود زمان‌بندی‌شده است. می‌توانی [فایل‌های آماده را مستقیم وارد صف کنی](skills/brief-to-cut/references/channel.md#use-an-existing-mp4) یا تولید قسمت‌های بعدی را به برنامه بسپاری. هنگام اجرا باید یک کامپیوتر یا سرور روشن باشد.

### مدل‌های پیشنهادی برای شروع

در ChatGPT برای سناریو و طراحی پلان‌ها **GPT-6.3 Astra با سطح Medium** را امتحان کن. سطح Light برای ایده‌پردازی سریع مناسب است. برای مقایسه، همان ۳۰ ثانیهٔ اول را با همان منابع و فایل‌ها به **GPT-6.2 Sol با سطح High** بده. مدل را از بین گزینه‌های موجود در حساب خودت انتخاب کن.

| تنظیم تولید با API | سناریو | تصویرسازی |
| --- | --- | --- |
| Auto | برای ویدیوی اصلی Quality و برای شورت Balanced | متناسب با همان انتخاب |
| Quality | GPT-6.3 Astra · High | GPT Image 2.6 Sunburst · High |
| Balanced | GPT-6.2 Sol · Medium | GPT Image 2.6 Flare · Medium |
| Economy | GPT-6.1 Terra · Medium | GPT Image 2.6 Flare · Low |

این‌ها پیشنهادهای شروع‌اند. برای ویدیوی فارسی قبل از تولید کامل، تلفظ و هماهنگی زیرنویس را روی یک نمونهٔ کوتاه بسنج. در حالت پرداختی می‌توانی صدای `marin` و `cedar` را مقایسه کنی. [راهنمای مدل‌ها و هزینه‌ها](skills/brief-to-cut/references/model-guide.md) را بخوان. هزینهٔ API جدا از اشتراک ChatGPT است و مدل پیش‌فرض خط فرمان Economy است.

برای [گویندگی اختیاری OpenAI](docs/voice.md#openai) از مدل `gpt-realtime-2.1-mini` استفاده می‌شود. در محیط پایتون پروژه `python -m pip install "websockets>=14.2,<17"` را اجرا کن. اگر واژه‌های متن برگشتی با سناریو فرق داشته باشند، ضبط متوقف می‌شود. پیش از تأیید، به تلفظ نام‌ها و عددها گوش بده. برای ویدیوی آماده به این نصب یا پرداخت نیازی نداری.

## از ایده تا آپلود خودکار یوتیوب

[دانلود برنامه‌ریز آفلاین](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/planner.html) · [راهنمای کامل انگلیسی](skills/brief-to-cut/references/channel.md) · [اتصال حساب گوگل](skills/brief-to-cut/references/channel.md#5-connect-your-youtube-channel)

۱. فایل برنامه‌ریز را در مرورگر باز کن. هر ایده را در یک خط بنویس. منطقهٔ زمانی، تاریخ شروع و فاصلهٔ تکرار را انتخاب کن. با فاصلهٔ سه‌روزه، روز چهارم نوبت ایدهٔ دوم است. وقتی ایده‌ها تمام شوند، برنامه متوقف می‌شود.

۲. برای هر ویدیو سه زمان جداگانه تنظیم کن. در برنامهٔ نمونه، ویدیوی ۸ دقیقه‌ای ساعت ۸ صبح ساخته می‌شود، ساعت ۱۶ خصوصی آپلود می‌شود و ساعت ۱۹ برای انتشار عمومی تنظیم شده است. سه شورت ۳۵، ۴۰ و ۴۵ ثانیه‌ای هم ساعت‌های خودشان را دارند. روز صفر همان تاریخ شروع است. برای تست، گزینهٔ **Keep private** را برای همه فعال کن.

۳. پس از [نصب ابزارهای اجرا](skills/brief-to-cut/references/channel.md#1-install-the-local-tools)، فایل `schedule.json` را کنار `agent.py` قرار بده و دستورهای زیر را در محیط پایتون فعال اجرا کن.

~~~sh
python agent.py channel prepare runs/channel --from-file schedule.json
python agent.py channel plan runs/channel
~~~

۴. اگر MP4 آماده داری، در برنامه‌ریز گزینهٔ **Use finished MP4s** را بزن و دستور ورود فایل‌ها را با نام و عنوان خودت اجرا کن. برای ساخت ویدیوی جدید، در هر پوشه متن `prompt.md` را به ChatGPT بده. خروجی سناریو را با نام `plan.json` ذخیره کن و تصاویر یا ویدیوهای مجاز را در `assets` بگذار. سپس [ساخت زمان‌بندی‌شده](skills/brief-to-cut/references/channel.md#4-build-the-videos) را اجرا کن. تولید خودکار متن و تصویر با API اختیاری و هزینه‌دار است.

۵. برای اولین بار می‌توانی [نمونهٔ خصوصی ۲۴ ثانیه‌ای](skills/brief-to-cut/references/channel.md#2-try-a-private-practice-short) را اجرا کنی. برای ارسال، در مرورگر وارد حساب گوگل شو، نام و شناسهٔ کانال را بررسی کن و [هر ویدیو را جداگانه تأیید کن](skills/brief-to-cut/references/channel.md#6-review-and-approve-one-upload). در پنجرهٔ جداگانه از همان پوشه و محیط فعال، دستور زیر را اجرا کن.

~~~sh
python agent.py channel watch runs/channel --upload
~~~

تا پایان ساخت و ارسال، کامپیوتر باید روشن و برنامه در حال اجرا باشد. نتیجهٔ آپلود و زمان انتشار را در **YouTube Studio → Content** بررسی کن. پس از پذیرش زمان‌بندی، خود یوتیوب انتشار را انجام می‌دهد. برای توقف ارسال‌های بعدی از Ctrl+C استفاده کن. ویدیوهای ارسال‌شده را در خود استودیو مدیریت کن.

## تکرار یک تدوین با مدل‌های مختلف

مدل‌های مختلف می‌توانند با همان درخواست، متن، ترتیب پلان‌ها و تصاویر متفاوتی انتخاب کنند. برای حفظ سبک، تنظیمات کارگردانی و صدا را ذخیره کن. برای تکرار یک تدوین مشخص، هنگام رندر از `--freeze` و برای بازسازی آفلاین از `replay` استفاده کن. تغییر فونت یا نسخهٔ ابزارها ممکن است فایل نهایی را تغییر بدهد. نسخهٔ اصلی ویدیو را نگه دار.

[انتخاب مدت دلخواه](skills/brief-to-cut/references/direction.md#requested-runtime) · [جست‌وجو و بررسی فیلم](skills/brief-to-cut/references/direction.md#choose-the-opening-and-the-footage) · [بازسازی تدوین](skills/brief-to-cut/references/direction.md#replay-a-saved-edit)

## انتخاب سبک و کارگردانی

[انتخاب‌گر آفلاین](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/director.html) را دانلود و در مرورگر باز کن. در حالت Auto تنظیمات باقی‌مانده را برنامه انتخاب می‌کند. در حالت Ask me از تو دربارهٔ انتخاب‌های باز می‌پرسد. متن را در چت کپی کن یا تنظیمات، نسبت تصویر و مدت را در فایل direction.json ذخیره کن.

[راهنمای اجرای نسخهٔ جدید](skills/brief-to-cut/references/direction.md) شامل کلیپ واقعی، نقشهٔ متحرک، نمایش سند و نمودار است. برای رندر این موارد به Node.js، نصب وابستگی‌ها با npm ci در پوشهٔ skills/brief-to-cut/scripts و FFmpeg نیاز داری. رسانهٔ مجاز هر پلان را باید آماده کرد.

## آزمایش بازسازی تصویر

[ویدئوی ۳۶ ثانیه‌ای](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.4.0/visual-experiment.mp4) · [نسخهٔ جدید افزونه](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/brief-to-cut.zip) · [اجرای آزمایش روی عکس دلخواه](docs/experiment.md)

برنامه فقط از روی لبه‌ها، ۷۸۴ تکهٔ یک عکس را کنار هم می‌چیند. مدل MobileNet V2 تصویر را قبل و بعد از بازسازی تشخیص می‌دهد. ویدئو نتیجهٔ واقعی را با انیمیشن نمایش می‌دهد و جای قطعات اشتباه را با عکس اصلی مقایسه می‌کند. این آزمایش فعلاً روایت انگلیسی دارد.

## صداگذاری خودکار

[انتخاب‌گر صدا](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/voice-studio.html) را دانلود کن و در مرورگر باز کن. می‌توانی به ۹ نمونهٔ صدای مصنوعی گوش بدهی، لهجه، سرعت و موسیقی را انتخاب کنی و فایل `voice.json` را ذخیره کنی. نمونه‌ها به انگلیسی، اسپانیایی، فرانسوی و پرتغالی برزیل هستند.

[نمونهٔ آمریکایی](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4) · [نمونهٔ بریتانیایی](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-uk.mp4) · [راهنمای نصب و صداگذاری](docs/voice.md)

بعد از نصب Kokoro، برای ساخت پیش‌نمایش و ویدئوی انگلیسی این دستورها را اجرا کن.

~~~sh
python3 agent.py preview --voice kokoro --accent british --gender male --music glow --out runs/listen
python3 agent.py demo --profile runs/listen/voice.json --render --out runs/narrated
~~~

برای پیش‌نمایش فارسی می‌توانی از `python3 agent.py preview --voice espeak --lang fa --out runs/fa-test` در صورت نصب صدای فارسی eSpeak NG استفاده کنی. Kokoro در این نسخه فارسی ندارد. برای تنظیم لحن و احساس با OpenAI به کلید API و اعتبار جداگانه نیاز داری. در ElevenLabs لهجه به گویندهٔ انتخابی وابسته است.

## شروع بدون هزینهٔ API

پایتون نسخهٔ ۳٫۱۰ به بالا کافی است. برای ساخت ویدئو به FFmpeg و FFprobe با پشتیبانی از libass و libx264 و فونت فارسی نیاز داری.

~~~sh
git clone https://github.com/letmefind/ChatGPT-YouTube-AI-Agent.git
cd ChatGPT-YouTube-AI-Agent
python3 agent.py demo --lang fa
python3 agent.py demo --lang fa --render --out runs/first
~~~

فایل `runs/first/index.html` را باز کن. نمونهٔ پیش‌فرض بی‌صداست و با پنج تصویر توضیح می‌دهد چرا ماه در عکس کوچک دیده می‌شود. برای رفتن به هر صحنه روی عنوان آن بزن. در همان پوشه ویدئو، کاور، زیرنویس و سناریوی قابل ویرایش را می‌بینی. برای هر خروجی یک پوشهٔ تازه انتخاب کن.

## استفاده با ChatGPT

[بستهٔ آمادهٔ افزونه](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/brief-to-cut.zip) را بگیر یا آن را خودت بساز. با اجرای `python3 tools/package.py` بستهٔ افزونه در `dist/brief-to-cut.zip` ساخته می‌شود. در نسخهٔ وب اگر گزینهٔ **Plugins → Add ZIP file** را داری، همین بسته را وارد کن. برای Codex می‌توانی پوشهٔ `skills/brief-to-cut` را به `.agents/skills/` در پروژه‌ات کپی کنی.

نمونهٔ درخواست برای دستیار

> موضوعات اخیر شبکهٔ خانگی را بررسی کن. سه آزمایش جدید پیشنهاد بده. از بهترین ایده یک شورت فارسی ۴۰ ثانیه‌ای بساز. دو شروع امتیازدهی‌شده، سه جفت عنوان و کاور و فایل سناریو را بده. قبل از انتشار توقف کن.

اگر امکان نصب افزونه یا اجرای پایتون در چت را نداری، دستور زیر یک درخواست آماده برای ChatGPT می‌سازد.

~~~sh
python3 agent.py draft "چرا تماس تصویری با اینترنت سریع گیر می‌کند؟" --lang fa --out runs/prompt.md
~~~

محتوای فایل را به ChatGPT بده. فقط JSON پاسخ را در `runs/plan.json` ذخیره کن و دستور زیر را اجرا کن.

~~~sh
python3 agent.py build runs/plan.json --assets runs/media --render --out runs/my-video
~~~

برای افزودن فایل‌های خودت، عکس و صدای هر صحنه را با نام‌های `01.jpg` و `01.wav`، سپس `02.jpg` و `02.wav` در یک پوشه بگذار و `--assets runs/media --voice files` را به دستور ساخت اضافه کن. زمان هر صحنه از طول صدا مشخص می‌شود و زمان‌بندی کلمه‌ها تقریبی است.

## تولید خودکار

این مسیر ممکن است هزینه داشته باشد. کلیدها را فقط در متغیرهای محیطی قرار بده. کلید شخصی را در چت، کد یا گیت‌هاب ننویس.

~~~sh
python3 agent.py produce "شبکه خانگی" --lang fa --research --region SE --images --voice elevenlabs --out runs/pilot
~~~

- `OPENAI_API_KEY` برای تولید سناریو، تصویر یا گویندگی از طریق API شرکت OpenAI لازم است.
- `YOUTUBE_API_KEY` برای جست‌وجوی ویدئوهای تازه لازم است. با `--research` عنوان‌های عمومی برای ایده‌پردازی به OpenAI ارسال می‌شوند.
- برای گویندگی ابری، `ELEVENLABS_API_KEY` و `ELEVENLABS_VOICE_ID` را تنظیم کن. در صورت نصب eSpeak NG می‌توانی از `--voice espeak` استفاده کنی.
- با حذف `--images` از گرافیک متحرک و با حذف `--voice elevenlabs` از خروجی بی‌صدا استفاده می‌شود.

نسخهٔ قابل بازبینی در `runs/pilot/review/index.html` است. تصاویر ثابت با نوشته و حرکت ترکیب می‌شوند. اصالت محتوا، صحت ادعاها، تلفظ و مجوز رسانه‌ها را بررسی کن. امتیازها موفقیت ویدئو را پیش‌بینی نمی‌کنند.

**ساخت و تأیید آپلود دو مرحلهٔ جداگانه‌اند.** ارسال با مجوز حساب یوتیوب و تأیید نسخهٔ بازبینی‌شده انجام می‌شود. [راهنمای کامل اتصال‌ها، حریم خصوصی و انتشار](docs/guide.md#upload-only-after-review) را بخوان.

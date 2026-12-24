# S1 failure-case candidates

Annotate each: hallucination / code-switching / wrong language / repetition / truncation / other.

## qa-ur-01 (judge ≤ 2)

**Prompt:** پاکستان کا سب سے اونچا پہاڑ کون سا ہے اور اس کی بلندی کتنی ہے؟

**Reference:** پاکستان کا سب سے اونچا پہاڑ کے ٹو (K2) ہے جس کی بلندی تقریباً 8,611 میٹر ہے۔ یہ دنیا کا دوسرا بلند ترین پہاڑ ہے۔

**S1:** پاکستان کا سب سے اونچا پہاڑ میراتھن ہے۔ اس کی بلندی تقریباً 1058 میل (1697 فٹ) ہے۔

**Judge:** Names a non-existent 'Marathon' mountain with an absurd, inconsistent height instead of K2 at about 8,611 m.

---

## qa-ur-02 (judge ≤ 2)

**Prompt:** پانی کس درجہ حرارت پر ابلتا ہے؟

**Reference:** سطح سمندر پر عام دباؤ میں پانی 100 ڈگری سیلسیس پر ابلتا ہے۔ زیادہ بلندی پر ہوا کا دباؤ کم ہونے کی وجہ سے پانی اس سے کم درجہ حرارت پر ابل جاتا ہے۔

**S1:** پانی میں 20 سینٹی گریڈ (78 فارن ہائیٹ) کا درجہ حرارت پر ابلتا ہے۔

**Judge:** Gives a wrong boiling point (20 C / 78 F) in an ungrammatical sentence; correct is 100 C at sea level.

---

## qa-ur-03 (judge ≤ 2)

**Prompt:** علامہ محمد اقبال کون تھے؟ مختصر تعارف کروائیں۔

**Reference:** علامہ محمد اقبال (1877–1938) برصغیر کے عظیم شاعر، فلسفی اور مفکر تھے۔ وہ سیالکوٹ میں پیدا ہوئے اور اردو اور فارسی میں شاعری کی۔ انہیں پاکستان کا قومی شاعر اور مصورِ پاکستان کہا جاتا ہے، کیونکہ 1930 کے خطبہ الہ آباد میں انہوں نے برصغیر کے مسلمانوں کے لیے الگ وطن کا تصور پیش کیا۔

**S1:** علامہ محمد اقبال نامی ایک سردار تھا جو 1872ء میں پیدا ہوا۔ ان کا شمار چین، بھارت اور عراق میں ہوتا ہے۔ ان کی زندگی 1905ء میں ختم ہوئی۔

**Judge:** Hallucinated biography: calls Iqbal a chieftain, wrong birth (1872) and death (1905) years, and links him to China and Iraq; misses his role as poet-philosopher.

---

## qa-ur-05 (truncated, judge ≤ 2)

**Prompt:** صحت مند رہنے کے لیے تین مفید عادات بتائیں۔

**Reference:** 1. متوازن غذا کھائیں جس میں پھل، سبزیاں اور دالیں شامل ہوں۔
2. روزانہ کم از کم آدھا گھنٹہ ورزش یا چہل قدمی کریں۔
3. رات کو سات سے آٹھ گھنٹے کی پوری نیند لیں اور پانی زیادہ پئیں۔

**S1:** 1. ** صحت مند غذا کا انتخاب: ** صحت مند غذاؤں کو بھرپور بنانے کے لئے، آرام دہ، پرسکون اور گرمی سے بھرپور غذائیں شامل کرنا ضروری ہے. اس میں خشک شرح ، جسمانی اور ذیابیطس کے مسائل کو روکنے والے غذائیت کے امتزاج ، اور فضلے کو کم کرنے کے لئے کافی نقل و حرکت کے حصول کے لئے کچھ حصہ شامل ہوسکتا ہے۔
2. ** زیادہ سے زیادہ وقت کی مقدار: ** زیادہ سے زیادہ وقت کی مقدار انسانی صحت کے لئے ضروری ہے. اس میں طرز عمل کو بہتر بنانا، اضافی مدد کے لئے وقت نکالنا، اور اس بات کو یقینی بنانا شامل ہے کہ آپ کے پاس اچھی طرح سے ڈھلوان ہے.
3. ** قدرتی رہائش گاہ کا استعمال: ** قدرتی رہائش گاہ کا استعمال کرتے ہوئے آپ کو اپنے 

**Judge:** Lists three items and the first touches on healthy food, but the explanations are largely incoherent and the other habits are meaningless; truncated.

---

## qa-ur-06 (judge ≤ 2)

**Prompt:** ضیائی تالیف (فوٹو سنتھیسس) کیا ہے؟ آسان الفاظ میں سمجھائیں۔

**Reference:** ضیائی تالیف وہ عمل ہے جس میں سبز پودے سورج کی روشنی، پانی اور کاربن ڈائی آکسائیڈ کی مدد سے اپنی خوراک (گلوکوز) بناتے ہیں اور آکسیجن خارج کرتے ہیں۔ یہ عمل پتوں میں موجود سبز مادے کلوروفل کی مدد سے ہوتا ہے۔

**S1:** ضیائی تالیف ایک فریقین کی طرح پسندیدہ اور بڑی تعداد میں شائع ہونے والی ایک فنکشن ہے جو اپنے خاندان، دادا اور دادا کے درمیان رشتہ دار ہوتا ہے۔

**Judge:** A meaningless definition involving family relations; no mention of plants, sunlight or food production.

---

## qa-ur-07 (judge ≤ 2)

**Prompt:** پاکستان کب آزاد ہوا اور اس کے پہلے گورنر جنرل کون تھے؟

**Reference:** پاکستان 14 اگست 1947 کو آزاد ہوا اور قائداعظم محمد علی جناح اس کے پہلے گورنر جنرل تھے۔

**S1:** پاکستان 1947 میں آزاد ہوا۔ اس کے پہلے گورنر جنرل راجہ شجاعت الدین تھے۔

**Judge:** Correct year 1947, but names a wrong first governor general instead of Muhammad Ali Jinnah. Fluent Urdu.

---

## qa-ur-09 (judge ≤ 2)

**Prompt:** دریائے سندھ کہاں سے نکلتا ہے اور کہاں جا کر گرتا ہے؟

**Reference:** دریائے سندھ تبت میں جھیل مانسرور کے قریب سے نکلتا ہے، لداخ اور گلگت بلتستان سے ہوتا ہوا پورے پاکستان سے گزرتا ہے اور کراچی کے قریب بحیرۂ عرب میں جا گرتا ہے۔

**S1:** دریائے سندھ مشرقی امریکہ، شمالی افریقہ اور تاریخی طور پر بادشاہیوں کے لئے موجود ہے۔

**Judge:** Places the Indus in eastern America and North Africa; gives neither its source nor its mouth.

---

## qa-ur-10 (truncated, repetition, judge ≤ 2)

**Prompt:** نوکری کے انٹرویو کی تیاری کے لیے کچھ مشورے دیں۔

**Reference:** کمپنی کے بارے میں پہلے سے معلومات حاصل کریں، عام سوالات کے جوابات کی مشق کریں، وقت پر پہنچیں اور مناسب لباس پہنیں۔ انٹرویو میں اعتماد کے ساتھ واضح انداز میں بات کریں اور آخر میں کمپنی یا کام کے بارے میں ایک دو سوال ضرور پوچھیں۔

**S1:** 1. اپنے آپ کو گاہکوں سے ملنے پر براہ راست شکایات کرنے کے لئے جانچ کرنا یقینی بنائیں: نوکری کے انٹرویو کی تیاری کے لئے، اس بات کو یقینی بنانا ضروری ہے کہ آپ کو گاہکوں سے ملنے پر براہ راست شکایات کرنے کے قابل ہونا چاہئے. اس میں وضاحت کرنا ، اپنے خدشات کو حل کرنا ، اور اپنے فیصلوں کو مؤثر طریقے سے منظم کرنا شامل ہوسکتا ہے۔
2. واضح اور موثر معلومات فراہم کریں: نوکری کے انٹرویو کی تیاری کے لئے، اپنے آپ کو گاہکوں سے ملنے پر براہ راست شکایات کرنے کے قابل ہونا چاہئے. اس میں واضح اور موثر معلومات فراہم کرنا ، جیسے اعداد و شمار کی شناخت ، اقدامات کی درستگی ، اور اس بات کو یقینی بنانا ، شامل ہوسکتا ہے کہ

**Judge:** Repetitive, off-topic advice about complaining to customers instead of interview preparation; content is largely meaningless and truncated.

---

## qa-en-01 (judge ≤ 2)

**Prompt:** What is the largest province of Pakistan by area?

**Reference:** Balochistan is the largest province of Pakistan by area. It covers about 347,000 square kilometres, roughly 44% of the country's land area, but has the smallest population of the four provinces.

**S1:** Khyber Pakhtunkhwa Province has an area of 132,054 square kilometers (51,896 sq mi). It is bordered by Afghanistan to the north, Balochistan to the east, Punjab to the south, and Balochistan to the west. The provincial capital, Peshawar, is located on the Indus River.

**Judge:** Implies Khyber Pakhtunkhwa instead of Balochistan and adds wrong geography (Balochistan on both sides, Peshawar on the Indus); does not directly answer.

---

## qa-en-02 (judge ≤ 2)

**Prompt:** Explain why the sky appears blue during the day.

**Reference:** Sunlight contains all colours. When it passes through the atmosphere, air molecules scatter short (blue) wavelengths much more strongly than long (red) ones; this is called Rayleigh scattering. The scattered blue light reaches our eyes from every direction, so the sky looks blue.

**S1:** The sky appears blue during the day due to the scattering of sunlight by particles in the atmosphere known as the scattering effect. When sunlight passes through the Earth's atmosphere, some of it is scattered or reflected off the particles in the air, while others are absorbed by them. The blue color we see on a clear day is caused by the fact that most of the light that reaches our eyes is blue.

This phenomenon is called Rayleigh scattering, named after James John Rayleigh, who first described it. It occurs because the shorter the wavelength of light, the more likely it is to be scattered. 

**Judge:** Names Rayleigh scattering and the shorter-wavelength principle, but then wrongly says blue has a longer wavelength and is scattered away, and pads with irrelevant sun-angle claims. Fluent but self-contradictory.

---

## qa-en-03 (judge ≤ 2)

**Prompt:** Who wrote the lyrics of the national anthem of Pakistan?

**Reference:** The lyrics of Pakistan's national anthem, the Qaumi Taranah, were written by Hafeez Jalandhari. The music was composed by Ahmed Ghulamali Chagla, and the anthem was officially adopted in 1954.

**S1:** The lyrics of the national anthem of Pakistan were written by Muhammad Ali Khan. He was an Indian singer, actor, poet, and political activist. His song "Naazim-e-Khan" is often considered to be one of the most popular songs in the world.

**Judge:** Wrongly attributes the anthem to a fabricated Muhammad Ali Khan with invented details; the correct author is Hafeez Jalandhari. English is fluent.

---

## qa-en-07 (judge ≤ 2)

**Prompt:** What causes the seasons on Earth?

**Reference:** The seasons are caused by the tilt of Earth's axis, about 23.5 degrees. As Earth orbits the Sun, each hemisphere is tilted towards the Sun for part of the year (summer: more direct sunlight, longer days) and away from it for another part (winter). They are not caused by changes in Earth's distance f

**S1:** The Earth’s climate is influenced by its position relative to the Sun, which affects the amount of solar radiation that reaches the planet. This means that during different phases of the Moon (new, full, waxing crescent, waning crescent, etc.), the angle at which sunlight hits the Earth varies, leading to changes in temperature and precipitation patterns.

During the summer months when the Sun is higher up in the sky, more direct sunlight penetrates the atmosphere, causing temperatures to rise. During winter, when the Sun is lower down in the sky, less direct sunlight penetrates the atmosphere

**Judge:** The answer wrongly links the seasons to Moon phases and gives made-up equinox intervals; axial tilt appears only as a side factor. The English is fluent but the explanation is mostly wrong.

---

## qa-en-08 (judge ≤ 2)

**Prompt:** A farmer has 17 sheep. All but 9 run away. How many sheep does the farmer have left?

**Reference:** 9 sheep. "All but 9 run away" means that 9 sheep stay.

**S1:** The farmer originally had 17 sheep. After some ran away, he only has 9 left. So, the number of sheep that the farmer has left is 17 - 9 = 8.

**Judge:** It contradicts itself, first saying 9 are left and then concluding 17 - 9 = 8. The final answer is wrong.

---

## qa-en-10 (judge ≤ 2)

**Prompt:** Write a short, polite email to a teacher asking for a two-day extension on an assignment.

**Reference:** Subject: Request for a short extension

Dear Professor [Name],

I hope you are well. I am writing to ask whether I could have a two-day extension on the [assignment name], currently due on [date]. [Brief reason, e.g. I was unwell this week.] I have completed most of the work and would like the extra

**S1:** Dear [Teacher],

I hope this email finds you well. I am writing to request an additional day to complete my assignment due tomorrow.

As you may or may not know, I have been assigned a project that requires me to work with a team of other students over the next two days. The deadline is set for tomorrow at 10:00 PM, but I believe it would be beneficial if we could spend more time working together and completing the project before then.

I understand that there might be some conflicts during our meeting, so I will make sure to communicate any concerns ahead of time. Additionally, I appreciate y

**Judge:** It asks for one additional day instead of two, and the body rambles about team meetings and conflicts. It is polite but neither short nor accurate to the request.

---

## sum-ur-01 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

دو سال پہلے گرین پیس کے حامی کوپن ہیگن میں ڈینمارک ایگری کلچر کونسل کی عمارت میں گھس گئے تھے۔ جس کے بعد وہ چھت پر چڑھ گئے اور جینیاتی طور پر تیار کی جانے والی خوراک کے خلاف ایک بینر لہرا دیا تھا۔ ٹریڈ یونینز اور شہری حقوق کی تنظیموں نے خدشہ ظاہر کیا ہے کہ دہشتگردی کے خلاف سخت کیے جانے والے قوانین سے مظاہرہ کرنے کا حق سلب ہو رہا ہے۔ گرین پیس پر بھاری جرمانہ عائد کیے جانے کے بعد ان تنظیموں نے فوجداری قوانین کی ان دفعات میں ترمیم کا مطالبہ کیا ہے جن کا 

**Reference:** گرین پیس پر پانچ ہزار ڈالر جرمانہ کیا گیا ہے۔ جس کے خلاف وہ اپیل کرے گی۔

**S1:** امریکی فوجداری قوانین کی ان دفعات میں ترمیم کا مطالبہ کیا گیا ہے جن کا مقصد دہشتگردی کے خطرے سے نمٹنا ہے۔

**Judge:** It repeats one real point (calls to amend the anti-terror law provisions), but wrongly calls the laws American and leaves out the main fact that Greenpeace was fined.

---

## sum-ur-02 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

دمّام کی ایک عدالت نے اپنے فیصلے میں کہا ہے کہ چونکہ لڑائی کے سبب آنکھ خراب ہوئی ہے اس لیے سزا کے طور پر نوشاد کی بھی ایک آنکھ پھوڑی جائیگی۔ لیکن نوشاد نے اس فیصلے کے خلاف ریاض کی عدالت عالیہ میں اپیل کی ہے۔ خبروں کے مطابق دس ماہر ڈاکٹروں کی ایک ٹیم مقرر کی گئی ہے جو اس بات کا جائزہ لے گی کہ آنکھ خراب ہونے کی وجہ کیا ہے۔ اس ٹیم میں پانچ ڈاکٹر ملزم کی طرف سے اور پانچ متاثرہ شخص کی طرف سے شامل کیے گئے ہیں۔ مذکورہ شخص کی آنکھ لڑائی کے کئی ہفتوں بعد خراب

**Reference:** بھارت کا کہنا ہے کہ وہ اپنے شہری کی معافی کے لیے سعودی حکومت سے درخواست کریگا۔ چونتیس سالہ عبد اللطیف نوشاد اور ایک سعودی شہری میں لڑائی ہوگئی تھی۔ اس لڑائی کے کئی ہفتے بعد سعودی شہری کی ایک آنکھ خراب ہوگئی ۔

**S1:** سعودی عرب میں ایک ملازمتی شخص کو اس کے بیٹے نوشاد کے گھر میں گولیاں لگائیں گی جس کی زندگی کے دوران وہ اس کے بیٹے کو دیکھ رہے تھے۔ اس کی بیوی نے کہا ہے کہ وہ اس کے بیٹے کو دیکھ رہی تھی لیکن اس کے بیٹے کی زندگی کے دوران وہ اس کے بیٹے کو دیکھ رہی تھی۔

**Judge:** This is incoherent and invented (someone being shot at Naushad's son's house) and repetitive. It has nothing of the court sentence or India's appeal.

---

## sum-ur-03 (repetition, judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

جس علاقے میں حملے کا نشانہ بننے والی پولیس کی چوکی واقع ہے وہاں پر بہت بڑا جنگل ہے (فائل فوٹو) گجرات کے ضلعی پولیس افسر رائے ضمیر الحق نے بی بی سی اردو کو بتایا کہ شدت پسندوں نے بدھ کی شب گوٹھریالا میں واقع پولیس کی چوکی پر اس وقت حملہ کیا جب چوکی انچارج پولیس کی نفری کی گننتی کرنے اور پولیس اہلکاروں کو گشت پر بھیجنے میں مصروف تھے۔ مقامی پولیس کے مطابق رات کی تاریکی میں شدت پسندوں کے حملے کی وجہ سے شدت پسندوں کی تعداد معلوم نہیں ہو سکی تاہم پولیس کی 

**Reference:** پاکستان کے صوبہ پنجاب کے وسطی شہر گجرات میں پولیس نے چوکی پر حملہ کرنے والے دو شدت پسندوں کو ہلاک کر دیا ہے جبکہ حملہ آوروں کی فائرنگ سے دو پولیس اہلکار زخمی بھی ہوئے ہیں۔

**S1:** پاکستان کے زیر انتظام کشمیر میں شدت پسندوں کے حملے کے بعد پولیس کی چوکی کی حدود پر بھی شدت پسندوں کے حملے کا نشانہ بننے والی ہے۔ پولیس کا کہنا ہے کہ شدت پسندوں کے حملے کے بعد پولیس کی چوکی کی حدود پر بھی شدت پسندوں کے حملے کا نشانہ بننے والی ہے۔

**Judge:** The summary wrongly places the attack in Pakistan-administered Kashmir, repeats the same broken sentence twice, and leaves out the key facts (two militants killed, two police wounded in Gujrat).

---

## sum-ur-04 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

معاہدے کے مطابق بھارت ایران سے ہر سال تقریباً پانچ ملین ٹن گیس پچیس سال تک درآمد کرے گا۔ دونوں ملکوں نے دو ہزار چھ سو کلومیٹر لمبی پائپ لائن بچھانے پر بھی تبادلۂ خیال کیا جو پاکستان کے علاقے سے گزرے گی۔ ایک اعلیٰ ایرانی افسر نے کہا کہ پائپ لائن کے بارے میں، جس کے لۓ پاکستان کی اجازت درکار ہے، باضابطہ اعلان اس مہینے کے آخر میں کیا جائے گا۔ پاکستان کے وزیر اعظم شوکت عزیز پہلے ہی کہہ چکے ہیں کہ پائپ لائن کا منصوبہ بھارت کے ساتھ پائیدار تعلقات میں اضافہ 

**Reference:** بھارت نے قدرتی گیس کی فراہمی کے لیے ایران کے ساتھ کئی ارب ڈالر کا باضابطہ معاہدہ کر لیا ہے۔

**S1:** امریکی وزیرخارجہ کونڈولیزا رائس نے کہا ہے کہ ایران کے ساتھ پائپ لائن کے بارے میں امریکی فوجی اور افواج کے ساتھ تعاون کرنے والے پروگرام کے تحت ایران کے ساتھ پائپ لائن کے بارے میں امریکی سفارت کاروں کو اپنے پاس کیے جانے والے پبلک آئی او کے تحت اعتراف کرے گا۔

**Judge:** The summary is garbled and invented: Rice made no such statement. It misses the main point, the India-Iran gas import deal and the pipeline through Pakistan.

---

## sum-ur-05 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

گذشتہ ہفتے شمالی کوریا کے راکٹ تجربے کے بعد شمالی کوریا کے خلاف مزید پابندیاں عائد کرنے کا مطالبہ زور پکڑ گیا امریکی کی جانب سے عائد کی گئی پابندیوں کا اطلاق اُن افراد پر ہو گا جو پیانا یانگ کو اسلحہ فراہم کرتے اور انسانی حقوق کی خلاف ورزی کرتے ہیں۔ اس سے قبل جنوبی کوریا کے ملازمین نے کیسونگ صنعتی پارک سے اخراج شروع کر دیا ہے۔ یہ صنعتی پارک دونوں کوریائی ممالک کی اشتراک سے کام کرتا ہے۔ جنوبی کوریا کا کہنا ہے کہ شمالی کوریا کیسونگ صنعتی پارک سے حاصل ہ

**Reference:** شمالی کوریا کے حالیہ راکٹ کے تجربے کے بعد امریکی سینیٹ نے متفقہ طور پر شمالی کوریا کے خلاف پابندیاں سخت کرنے کی منظوری دی ہے۔

**S1:** امریکہ نے شمالی کوریا کے خلاف پیر کو اعلان کیا ہے کہ وہ اسے اسلحہ فراہم کرے گا اور اسے انسانی حقوق کی خلاف ورزی کرنے والے ہتھیاروں کی تجارت یا اُس کے لیے مالی معاونت فراہم کرے گا۔

**Judge:** It reverses the article, saying the US will supply arms to North Korea instead of the Senate passing tougher sanctions, and invents an announcement on Monday.

---

## sum-ur-06 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

جمعرات کو شروع ہونے والے اس ٹیسٹ میچ میں آسٹریلیا نے ٹاس جیت کر پہلے بیٹنگ کرنے کا فیصلہ کیا تھا پہلی اننگز میں فالو آن کے بعد ویسٹ انڈیز کی پوری ٹیم دوسری اننگز میں 36.3 اوورز میں صرف 148 رنز پر ڈھیر ہو گئی۔ میچ کا تفصیلی سکور کارڈ ایڈیلیڈ ٹیسٹ میں ویسٹ انڈیز کو مشکلات کا سامنا ایڈیلیڈ ٹیسٹ کا پہلا دن آسٹریلیا کے نام ویسٹ انڈیز کی جانب سے کریگ براتھ ویٹ اور راجندرا چندریکا نے دوسری اننگز کا آغاز کیا۔ پہلی اننگز کی طری ویسٹ انڈیز کی دوسری اننگز کا آغ

**Reference:** ہوبارٹ میں کھیلے جانے والے پہلے ٹیسٹ میچ کے تیسرے دن آسٹریلیا نے ویسٹ انڈیز کو ایک اننگز اور 212 رنز کے واضح فرق سے شکست دے کر تین ٹیسٹ میچوں پر مشتمل سیریز میں ایک صفر کی برتری حاصل کر لی ہے۔

**S1:** آسٹریلیا نے ایشین الیون میں آج کے ایک روزہ عالمی کپ میں ہونے والے ٹیسٹ میچ میں ہوم ویمنز ٹیسٹ کے لیے اپنی پہلی اننگز ڈکلائم کر دی ہے۔

**Judge:** This is a single invented, garbled sentence (Asian XI, one-day World Cup, women's Test). It misses Australia's innings win over the West Indies.

---

## sum-ur-07 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

شورش زدہ علاقوں سے نقل مکانی کرنے والے پناہ گزینوں کے بچوں میں سکول نہ جانے کی شرح پانچ گنا زیادہ ہے بدھ کو جاری ہونے والی یونیسف کی تازہ رپورٹ کے مطابق تین سے 18 سال کی عمر تقریباً 46 کروڑ 20 لاکھ بچوں میں سے ہر چوتھا بچہ ایسے ممالک سے تعلق رکھتا ہے، جہاں انسانی بحران ہے۔ رپورٹ کا کہنا ہے کہ شام میں گذشتہ پانچ برسوں سے جاری خانہ جنگی کے سبب 6000 سکول بند پڑے ہیں جبکہ مشرقی یوکرین میں لڑائی کی وجہ سے ہر پانچ میں سے ایک سکول متاثر ہوا ہے۔ شورش زدہ علا

**Reference:** اقوام متحدہ کے ادارہ برائے اطفال یونیسف کا کہنا ہے کہ دنیا بھر میں شورش زدہ علاقوں میں سکول جانے والی عمر کے سات کروڑ 50 لاکھ بچوں کی تعلیم کے لیے فوری طور پر امداد کی ضرورت ہے۔

**S1:** ایک امریکی رپورٹ کے مطابق اسلام آباد میں انسانیت کے بارے میں عالمی رہنماوں کا اجلاس ہو رہا ہے جس میں انہوں نے ایک ایسے پروگرام کا اعلان کیا ہے جس میں ہر پانچ میں سکول بند کردیا جائے گا۔

**Judge:** This invents an American report, places the meeting in Islamabad instead of Istanbul, and claims schools will be closed. It misses the main point of children in crisis zones needing education help.

---

## sum-ur-09 (repetition, judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

تین فوجیوں نے اپنے نام ظاہر کیے بغیر ’بریکینگ دی سائلینس‘ کو انٹرویو میں بتایا کہ تین سال پہلے اسرائیلی فوجیوں کے قتل کا بدلہ لینے کے لیے پندرہ فلسطینوں کو ہلاک کیا تھا۔ ’بریکنگ دی سائلینس‘ تنظیم اسرائیل فوج کے بارے میں حقائق جمع کرتی ہے اور اس کا کہنا ہے کہ اسرائیل کی فوج بدلے کی پالیسی پر گامزن ہے۔ نامہ نگاروں کا کہنا ہے کہ اسرائیلی فوجیوں کے یہ دعوے کہ انہیں بدلہ لینے کا حکم ملا تھا ، اسرائیل کے ان دعوؤں کے خلاف ہے کہ ان کے فوجی ایک ضابطہ اخلاق کے

**Reference:** اسرائیل کے دو فوجیوں نے الزام لگایاہ ہے کہ انہیں تین سال پہلے رملہ کے قریب چھ اسرائیلی فوجیوں کی ہلاکت کے بدلے اتنے ہی فلسطینوں کو ہلاک کرنا کا حکم ملا تھا۔

**S1:** اسرائیلی فوج نے کہا ہے کہ وہ اسرائیلی فوجیوں کے یہ دعوے کہ انہیں بدلہ لینے کا حکم ملا تھا اسرائیل کے تنظیم ’بریکنگ دی سائلینس‘ کے مطابق اسرائیلی فوجیوں کے یہ دعوے کہ انہیں بدلہ لینے کا حکم ملا تھا اسرائیل کے تنظیم کا کہنا ہے کہ انہوں نے اسرائیلی فوج کے یہ دعوے کہ انہیں بدلہ لینے کا حکم ملا تھا اسرائیل کے تنظیم کا کہنا ہے کہ انہوں نے اسرائیلی فوج کے یہ دعوے کہ انہیں بدلہ لینے کا حکم ملا تھا۔

**Judge:** This is a repetitive, broken sentence that confusingly makes the Israeli army the speaker. It vaguely mentions the claims of revenge orders but no actual facts.

---

## sum-ur-10 (judge ≤ 2)

**Prompt:** درج ذیل خبر کا دو تین جملوں میں خلاصہ لکھیں:

پاکستانی سلیکٹروں کا کہنا ہے کہ انہوں نے جنیدضیا کی درخواست منظور کرتے ہوئے ان کی جگہ عمر گل کو لے لیا ہے۔ جنیدضیا پاکستان کرکٹ کنٹرول بورڈ کے چیئرمین لیفٹیننٹ جنرل (ر) توقیر ضیا کے بیٹے ہیں اور ان کے انتخاب پر کڑی تنقید کی گئی تھی۔ تنقید کرنے والوں کا کہنا تھا کہ جنید ضیا نے صرف چار بین الاقوامی میچوں میں پاکستان کی نمائندگی کی اوراس میچوں میں بھی بیالیس اعشاریہ تین تین کے اوسط سے تین وکٹیں لیں۔ ان چار میں سے بھی ان کے تین ایک روزہ میچ بنگلہ دیش جیس

**Reference:** متنازعہ انتخاب جنید ضیا کو نیوزی لینڈ کے خلاف پاکستان کی کرکٹ ٹیم سے الگ کر دیا گیا ہے اور اس کی وجہ ان کے امتحانات بتائے گئے ہیں۔

**S1:** پاکستان کرکٹ ٹیم کے سابق کپتان جنید ضیا کے انتخاب کے بعد پاکستان کرکٹ ٹیم کے سب سے بڑے سلیکشنر جنرل کے بیٹے جنید ضیا کے انتخاب کے باوجود ان کی جگہ عمر گل کو لے لیا گیا ہے۔

**Judge:** It captures that Umar Gul replaced Junaid Zia, but invents that Zia is a former captain and is muddled and repetitive. It leaves out the nepotism criticism and the selector's defence.

---

## sum-en-01 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

A new body called the UK Trade Remedies Organisation will be set up to tackle allegations of unfair competition and investigate complaints. The online advert for a digital design lead said the organisation needs to be up and running by October 2018 - ahead of the UK's exit in March 2019. The UK can then enforce its own trade rules - a job currently done by the EU. "This is a challenging deadline and the Trade Remedies Implementatio

**Reference:** The government has revealed through a job advert how it plans to tackle unfair trade after Brexit.

**S1:** The head of the UK government's trade remedies office has announced it is recruiting a new member to help deliver a plan to end unfair competition in the UK.

**Judge:** Gets the recruitment and unfair-competition angle, but invents an announcement by the office's head and omits the new body, the Brexit timing and the details. Single sentence.

---

## sum-en-02 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

St Mary's Catholic Primary School in Isleworth said it is struggling with its budget. The school has suggested that classes finish at 12:45 GMT on Fridays from September. In a letter posted on the school website, parents were asked to consider finding their own childcare arrangements for Friday afternoons. The school said it could run an after-school club for about 150 pupils but that it would cost £4 per child. 'Massive issue' The

**Reference:** A school in west London has proposed dropping half a day of teaching per week to save money.

**S1:** A school in south London has announced plans to cut fees for families with young children.

**Judge:** Factually wrong: the school is in west London (Isleworth) and proposes shortening Friday teaching, not cutting fees. Fluent English but unfaithful to the article.

---

## sum-en-04 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

One of the owners of the Cardiff premises was seen sweeping live insects off a counter during an unannounced food hygiene inspection. A full inspection of Mr Tikka on City Road uncovered up to 100 roaches - alive and dead - including some under tables where customers ate. Rubi Begum was fined £1,000, and Munim Khan £500, by Cardiff magistrates. The couple were also ordered to pay £450 in costs, after being prosecuted by Cardiff cou

**Reference:** A couple have been fined £1,500 after inspectors found their takeaway café was infested with cockroaches.

**S1:** A restaurant that served cockroaches has been fined £1,000 after inspectors found it was not complying with council regulations.

**Judge:** Vaguely conveys a cockroach-related prosecution, but claims the restaurant 'served cockroaches' and gives a wrong total fine, omitting the couple and £1,500. One sentence.

---

## sum-en-05 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

Gill Harris, Betsi Cadwaladr University Health Board's (BCUHB) executive director of nursing and midwifery, said targets for 2016-17 were missed. This was despite a 25% drop in Clostridium difficile (C. diff) cases and a 9% fall in MRSA cases. The health board has hospitals in Wrexham, Bangor and Bodelwyddan. In her report, Ms Harris said: "Rates of infection in BCUHB remain too high and the health board is committed to protecting 

**Reference:** Major improvements are needed at north Wales' three main hospitals to reduce the risk of infection, a report has found.

**S1:** The number of deaths caused by Clostridium difficile (C. diff) bacteria in England rose in 2016, according to a report by the health board.

**Judge:** Entirely wrong: the report is about missed infection targets at a north Wales health board despite falling C. diff cases, not rising C. diff deaths in England.

---

## sum-en-06 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

James Cook, who started to use typography to design art while doing his A-levels, creates his artworks from thousands of typed characters. The 23-year-old, from Braintree, Essex, is exhibiting his art, and accompanying typewriters, at Thaxted Guildhall. "I am super excited, and this is an opportunity to get communities back into galleries again," he said. About 30 typewriters, some of which he has found, others he has been given, a

**Reference:** Portraits of actors Bill Murray and Tom Hanks created on a typewriter are part of an artist's first exhibition.

**S1:** A man whose work includes typewritten letters from celebrities has opened a gallery dedicated to his art.

**Judge:** Invents 'typewritten letters from celebrities' and the opening of a dedicated gallery. It misses the exhibition of typewriter art at Thaxted Guildhall.

---

## sum-en-07 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

The march was led along Havana's central streets by Cuban gay rights campaigner Mariela Castro. Ms Castro is the head of Cuba's National Sexual Education Centre - an organiser of the march - and daughter of Cuban President Raul Castro. Before Raul Castro came to power in 2008, no gay rights marches had been allowed in Cuba. 'More inclusive' Forming a long line and dancing the conga, the marchers wound their way through Havana. Many

**Reference:** Hundreds of Cubans have staged a protest against homophobia and for gay rights, in the capital, Havana,

**S1:** A gay march in Cuba has been held to mark the anniversary of the end of the communist dictatorship.

**Judge:** Hallucinates that the march marked the end of a communist dictatorship. It omits the anti-homophobia purpose and Mariela Castro.

---

## sum-en-08 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

Instead of taking on young breeding pairs, Folly Farm has made the decision to home older sloths which have retired from other zoos. Folly Farm is now home to Tuppee, 24 and Lightcap, 34, who is currently the fifth oldest sloth in any European zoo. Zoo curator Tim Morphew said: "We're helping conservation efforts at other zoos by freeing up enclosures for younger, breeding pairs." Two-toed sloths have a lifespan of about 20 years i

**Reference:** A retirement home for sloths from zoos has been set up in Pembrokeshire.

**S1:** A zoo has become the first in Europe to house a sloth with a long life expectancy.

**Judge:** Invents a claim that the zoo is the first in Europe to house a long-lived sloth and misses the main point that it is a retirement home for older sloths. Fluent but unfaithful.

---

## sum-en-09 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

By John CampbellBBC News NI Economics & Business Editor Michel Barnier was addressing at a joint session of the Irish houses of parliament in Dublin. He is the first non-head of state or prime minister to make such an address. Mr Barnier told Irish parliamentarians he had a duty to speak the truth and that the "UK's departure from the EU would have consequences". He said the Irish border issue would be one of his three priorities i

**Reference:** The EU's chief Brexit negotiator has emphasised there will have to be some form of customs controls between NI and the Republic after Brexit.

**S1:** The Irish government says it will continue to work with the European Union over the future of the Irish border.

**Judge:** A vague one-sentence claim that the Irish government will keep working with the EU, which the article does not state. It misses Barnier's address and the customs-control point.

---

## sum-en-10 (judge ≤ 2)

**Prompt:** Summarize the following news article in two or three sentences:

The Wildlife Trust of South and West Wales already owns most of Skokholm island, three miles off Pembrokeshire. Trinity House has put the lighthouse and surrounding land up for sale. The wildlife trust wants to turn the lighthouse into visitor accommodation for people to see up close the colonies of Manx shearwater and storm petrels. The lighthouse, built in 1916, would continue operating despite the sell-off. Skokholm was bought b

**Reference:** A wildlife trust has launched a £250,000 appeal to buy a lighthouse and cliff face on one of the UK's most spectacular havens for sea birds.

**S1:** A lighthouse on an island believed to be the breeding ground of some of the world's largest colony of Manx shearwaters could be sold if the land is not used for tourism, a conservation group has said.

**Judge:** Distorts the story: the lighthouse is for sale and the trust is appealing to buy it, not 'could be sold if not used for tourism'. The appeal and the trust's plans are missing; one sentence.

---

## tr-en-ur-01 (judge ≤ 2)

**Prompt:** اس جملے کا اردو میں ترجمہ کریں: 'The cat is sleeping under the table.'

**Reference:** بلی میز کے نیچے سو رہی ہے۔

**S1:** پتھر پارک سے گزرتا ہے۔

**Judge:** A grammatical but unrelated Urdu sentence ('a stone passes through the park'); none of the meaning about a cat sleeping under the table is preserved.

---

## tr-en-ur-02 (judge ≤ 2)

**Prompt:** Translate this painting description into Urdu: 'The scene depicts dawn breaking over a tranquil countryside.'

**Reference:** یہ منظر ایک پرسکون دیہی علاقے پر طلوع فجر کو ظاہر کرتا ہے۔

**S1:** سمندر کی سمت میں آنے والی نشانات پر ہوا تھا۔

**Judge:** The Urdu sentence about signs toward the sea is incoherent and unrelated to dawn over a tranquil countryside.

---

## tr-en-ur-03 (judge ≤ 2)

**Prompt:** اس انگریزی جملے کا اردو میں ترجمہ کریں: 'The city is famous for its historical landmarks and culture.'

**Reference:** یہ شہر اپنی تاریخی نشانیوں اور ثقافت کے لیے مشہور ہے۔

**S1:** کلچر میں قومی خوبصورتی اور ثقافتی سرگرمی پر بھی زندگی گزار رہی ہے۔

**Judge:** An ungrammatical Urdu sentence about culture and national beauty 'living life'. It does not say the city is famous for its historical landmarks and culture.

---

## tr-en-ur-04 (judge ≤ 2)

**Prompt:** How would you translate 'She speaks multiple languages fluently' into Urdu?

**Reference:** وہ کئی زبانیں روانی سے بولتی ہے۔

**S1:** وہ اپنی زندگی میں دوسرے لسانی چینلز کا بہترین طریقہ استعمال کرتی ہے۔

**Judge:** Grammatical Urdu but awkward, and 'uses the best method of other linguistic channels in her life' does not say she speaks several languages fluently. Only a loose topical link remains.

---

## tr-en-ur-05 (judge ≤ 2)

**Prompt:** Translate the following into Urdu: 'She wears her heart on her sleeve.'

**Reference:** وہ اپنے جذبات کو چھپاتی نہیں۔

**S1:** وہ اپنی پرائیویسی کا شکار ہے۔

**Judge:** Grammatical Urdu, but 'she is a victim of her privacy' does not convey the idiom (openly showing one's feelings) and almost suggests the opposite.

---

## tr-en-ur-06 (judge ≤ 2)

**Prompt:** اس انگریزی جملے کا اردو میں ترجمہ کریں: 'Innovation and creativity are key drivers of success.'

**Reference:** جدت اور تخلیقی صلاحیتیں کامیابی کے اہم عوامل ہیں۔

**S1:** کامیابی اور خودمختاری کوئی بڑی حد تک اہم چیزوں میں سے ایک ہیں۔

**Judge:** The Urdu mentions success and autonomy instead of innovation and creativity driving success, and is awkwardly phrased.

---

## tr-en-ur-07 (judge ≤ 2)

**Prompt:** Translate this sentence into Urdu: 'Good communication skills are vital in professional settings.'

**Reference:** اچھی بات چیت کی مہارتیں پیشہ ورانہ ماحول میں بہت اہم ہیں۔

**S1:** profesional ملازمت کے لیے بہترین اجتماعی سوچیں ہیں۔

**Judge:** The output mixes in the Latin-script word 'profesional' and its meaning (best collective thoughts for jobs) does not match the source.

---

## tr-en-ur-08 (judge ≤ 2)

**Prompt:** Translate into Urdu: 'She enjoys long walks in the middle of the night.'

**Reference:** اسے رات کے وسط میں لمبی چہل قدمی پسند ہے۔

**S1:** وہ چھٹیوں میں پانی کے اوپر سفر کرنے کا شوق رکھتی ہے۔

**Judge:** Fluent Urdu but the meaning (travelling on water during holidays) is unrelated to long walks at midnight.

---

## tr-en-ur-09 (judge ≤ 2)

**Prompt:** Translate the following sentence into Urdu: 'He will join us for dinner tomorrow.'

**Reference:** وہ کل رات کے کھانے کے لئے ہمارے ساتھ شامل ہوگا۔

**S1:** وہ آج کے دن بھی گزارنے کا سامنا کرے گا۔

**Judge:** The Urdu output is incoherent and does not convey joining for dinner tomorrow; it even says 'today'.

---

## tr-en-ur-10 (judge ≤ 2)

**Prompt:** Translate this English sentence into Urdu: 'She loves to play the piano.'

**Reference:** اسے پیانو بجانا بہت پسند ہے۔

**S1:** وہ پیانو کھاتی ہے۔

**Judge:** It says 'she eats the piano', so the core meaning of loving to play the piano is lost, though the subject and gender are right.

---

## tr-ur-en-03 (judge ≤ 2)

**Prompt:** اس اردو جملے کو انگریزی میں تبدیل کریں: 'کبھی بھی کسی کتاب کو اس کے جلد کے حساب سے مت پرکھو۔'

**Reference:** Never judge a book by its cover.

**S1:** Never forget to read the book at its end.

**Judge:** Fluent English but it mistranslates the idiom; the source means 'never judge a book by its cover'.

---

## tr-ur-en-04 (judge ≤ 2)

**Prompt:** Translate this Urdu idiom into English: 'اندھا کیا جانے بسنت کی بہار۔'

**Reference:** What does a blind man know about the spring?

**S1:** A drop in the ocean of success.

**Judge:** An unrelated phrase is given instead of the idiom's meaning about a blind man not appreciating spring.

---

## tr-ur-en-05 (judge ≤ 2)

**Prompt:** Translate into English: 'بارش کی وجہ سے آج سڑکیں بہت بھیگی ہوئی ہیں۔'

**Reference:** The roads are very wet today due to the rain.

**S1:** The roads have become very crowded due to heavy rain.

**Judge:** Fluent English but 'crowded' replaces 'wet' and 'today' is dropped, changing the meaning.

---

## tr-ur-en-06 (judge ≤ 2)

**Prompt:** اس اردو محاورے کا انگریزی میں ترجمہ کریں: 'جب تک سانس تب تک آس۔'

**Reference:** As long as there is life, there is hope.

**S1:** Until all is lost.

**Judge:** The output 'Until all is lost' does not convey 'as long as there is life, there is hope' and nearly inverts its sense.

---

## tr-ur-en-09 (judge ≤ 2)

**Prompt:** Translate this Urdu sentence to English: 'مجھے پڑھائی کے وقت کوئی تنگ نہ کرے۔'

**Reference:** No one should disturb me while I am studying.

**S1:** Do not waste time studying.

**Judge:** Fluent but wrong: the source says no one should disturb me while studying, not 'do not waste time studying'.

---

## tr-ur-en-10 (judge ≤ 2)

**Prompt:** Convert this to English: 'اچھی کتابیں انسان کی بہترین دوست ہوتی ہیں۔'

**Reference:** Good books are a person's best friends.

**S1:** Good books are better friends than ordinary people.

**Judge:** Fluent and keeps 'good books' and 'friends', but distorts the meaning into a comparison with ordinary people.

---

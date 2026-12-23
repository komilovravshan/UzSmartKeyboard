# UzSmartKeyboard · R7.7 Professional

Windows’da özbekça matn teriş uçun oflayn yordamçi. `shoshilinch` → **şoşilinç** · `o‘quvchi` → **öquvçi** · `yangi` → **yaŋi**

**[Windows uçun R7.7 ni yuklab oliş · EXE](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R7.7/UzSmartKeyboard-Setup-R7.7.exe)**　·　[Reliz](https://github.com/komilovravshan/UzSmartKeyboard/releases/tag/R7.7)　·　[SHA-256](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R7.7/SHA256SUMS.txt)　·　[GPL-3.0](LICENSE)

| Fayl | Tarkibi |
|---|---|
| [Örnatgiç · 181,62 MiB](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R7.7/UzSmartKeyboard-Setup-R7.7.exe) | 32 va 64 bitli komponentlar. Python alohida kerak emas. |
| [Töliq paket · 330,80 MiB](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R7.7/UzSmartKeyboard-R7.7-Full.zip) | Kod, SQLite bazalari, KenLM 3, DLL, resurslar va örnatgiç. Avval `START-R7.7.txt` ni öqiŋ. |
| [Manba kodi · 10,47 MiB](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R7.7/UzSmartKeyboard-R7.7-Source.zip) | Python, C/C++, testlar, dizayn, luğat manbalari va talablar. Yirik bazalar va tayyor model kirmaydi. |

> Windows 10/11 x64 asosiy sinov muhiti. Örnatgiç raqamli imzolanmagan. Windows himoyasini öçirmaŋ. Maxfiy ma’lumot kiritişdan avval OFF ni bosiŋ.

## Tez boşlaş

1. Avvalgi nusxa işlayotgan bölsa, tizim patnisidagi Ö belgisidan dasturdan çiqiŋ.
2. R7.7 ni örnatiŋ. ON holatida Bloknotda `shahar choy yangi` deb yoziŋ va boş joy bosiŋ.
3. **Şahar çoy yaŋi** natijasini tekşiriŋ. Birinçi harf sozlamaga boğliq.

**Ctrl + Alt + K** — yoqiş yoki pauza. **Ctrl + Alt + S** — sozlamalar. **Ctrl + Alt + R** — mos muharrirda belgilangan matnni ögiriş. Muhim hujjatlarda avval nusxada sinaŋ.

R7.7 R8.1.2 AutostartFix asosida tayyorlangan. [Python modullari](src), [testlar](tests), [luğat manbalari](data) va [örnatiş skriptlari](installer) repozitoriyda. Dizayn va native manbalar töliq saqlangan nusxa uçun yuqoridagi manba ZIP’ini tanlaŋ. GitHub avtomatik yaratgan Source code arxivlari tarkibi farq qiladi.

## R7.7 da nimalar özgardi?

- **Fon rejimi.** Dastur matn maydonini aniqlay olmasa, tekşiruvçi oqimni qayta işga tuşiradi. Oddiy tanaffus qayta ulanişga sabab bölmaydi. OFF holati saqlanadi.
- **Matn tahriri.** Ikki probel orasida vaqt çegarasi yöq. Nuqta, qavs va qöştirnoqdan keyingi boş harf qoidalari yaŋilandi.
- **Luğat.** Apostrof variantlari birxillaştirildi. Oddiy rejimda GitHub, shell va cache kabi atamalar saqlanadi. KenLM 3 noaniq variantlarni baholaydi.
- **Moslik.** TSF javobi noaniq bölsa, ikki marta almaştirişni oldini oliş uçun zaxira usuli işga tuşmaydi. Bunday vaziyatda söz özgarmay qolişi mumkin.

Windows va Office’da uzoq muddatli barqarorlik sinovlari yakunlanmagan. [GitHub Actions](https://github.com/komilovravshan/UzSmartKeyboard/actions) orqali avtomatik yiğiş holatini tekşiriŋ.

<details>
<summary>Arxiv · R8.1.2 AutostartFix yöriqnomasi va eski reliz</summary>

## Avvalgi R8.1.2 talqini · Windows x64

Quyidagi örnatgiç, sinov natijalari va yöriqnoma R8.1.2 ga tegişli.

<p align="center"><a href="https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/UzSmartKeyboard-Setup-R8.1.2-AutostartFix-x64.exe"><strong>R8.1.2 ni yuklab oliş · 177,9 MB</strong></a>　|　<a href="https://github.com/komilovravshan/UzSmartKeyboard/releases/tag/R8.1.2-AutostartFix">Reliz</a>　|　<a href="https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/UzSmartKeyboard-Source-R8.1.2-AutostartFix.zip">R8.1.2 manba kodi</a></p>

UzSmartKeyboard Windows’da özbekça yozayotganingizda harf birikmalarini **ş, ç, ö, ğ, ŋ** ga ögiradi. Internet, API kaliti va alohida Python örnatiş talab qilinmaydi. Yozayotgan matniŋiz qurilmada qayta işlanadi.

> [!IMPORTANT]
> **R8.1.2 AutostartFix.** Örnatgiç raqamli imzolanmagan. Windows himoyasini öçirmaŋ. Muallif bu talqinni Windows’da sinab kördi; turli Windows va Office versiyalaridagi moslikni alohida tekşiriş tavsiya etiladi. Muhim hujjatlarni avval nusxada sinaŋ.

## R8.1.2 da nima yaŋilandi?

- Windows bilan avtomatik işga tuşiş va ON/OFF holati qayta işlandi.
- Oyna oçilmasdan almaştirişni boşlaş, Win+L dan qaytiş va UI Automation tiklanişi yaxşilandi.
- 31 ta avtomatik test ötdi; muallif Windows’da ham sinab kördi.
- Diagnostika: `%LOCALAPPDATA%\UzSmartKeyboard\startup-status.json`.

## Birinçi sinov

1. Eski versiya işlayotgan bölsa, soat yonidagi **Ö** belgisini öŋ tugma bilan bosib, **Dasturdan çiqiş**ni tanlaŋ.
2. Örnatgiçni işga tuşiriŋ. Windows bilan birga işga tuşişni örnatiş vaqtida tanlaş mumkin.
3. Dastur **ON** holatida ekanini tekşiriŋ. Bloknotda `shoshilinch` deb yozib, probel bosiŋ. Natija **şoşilinç** bölişi kerak.

| Siz yozasiz | Kutilgan natija | Qaysi qoida işlaydi? |
|---|---|---|
| `O'qituvchilarning yangi g'oyasi` | **Öqituvçilarniŋ yaŋi ğoyasi** | Bir sözda bir neçta almaştiriş |
| `qogoz` | **qoğoz** | Tuşib qolgan apostrofni tiklaş |
| `ordaklarimizga` | **ördaklarimizga** | Özak va qöşimçalarni taniş |
| `eshikni ochdi` | **eşikni oçdi** | Oldingi sözga qarab tanlaş |
| `chiroqlar ochdi` | **çiroqlar öçdi** | Köplik şaklini hisobga oliş |
| `bilaan` | **bilan** | Aqlli imlo tuzatiş |

Kontekst yetarli bölmasa, apostrofni özingiz qöyiŋ. Masalan, `o'chdi` yozuvi **öçdi** ma’nosini aniq bildiradi.

## Boşqariş

| Tugma | Vazifa |
|---|---|
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>K</kbd> | Avtomatik ögirişni yoqiş yoki öçiriş |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>S</kbd> | Sozlamalarni oçiş |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd> | Mos muharrirda belgilangan matnni ögiriş |
| <kbd>Ctrl</kbd> + <kbd>Z</kbd> | Muharrir qöllasa, oxirgi amalni bekor qiliş |
| <kbd>X</kbd> | Oynani yaşiriş. ON holatida dastur fonda işlaydi |

### Sozlamalarni özingizga moslaŋ

- **Harflar.** `sh`, `ch`, `ng`, `o'` va `g'` qoidalarini alohida yoqiŋ yoki öçiriŋ.
- **Inglizça matn.** «Inglizça sözlarni ham ögiriş» dastlab yoqilgan. `chat` → **çat**, `shop` → **şop**. Ularni asl holida saqlaş uçun bu sozlamani öçiriŋ.
- **Aqlli yoziş.** KenLM 3, apostrofni tiklaş, imlo tuzatiş, gapni katta harfdan boşlaş va ikki probel orqali nuqta qöyişni alohida boşqariŋ.
- **Şaxsiy luğat.** Söz va natijani kiritiŋ. Ismni himoyalaş uçun uni ikkala maydonga bir xil yoziŋ. Luğatni JSON fayliga saqlaş va undan tiklaş mumkin.
- **Dasturlar.** Ilova guruhini tanlaŋ. Kerak bölsa, dastur fayli yoki oyna sarlavhasidagi sayt nomini istisnoga qöşiŋ.
- **Kiritiş usuli.** Avval **Avtomatik** rejimni sinaŋ. **Tez** Unicode orqali, **Bufer orqali** esa Ctrl + V bilan işlaydi. TSF — ixtiyoriy Windows matn xizmati.

## Hujjatlar va ilovalar

| Muhit | Qanday foydalaniladi? |
|---|---|
| Word | Nusxada matnni yoki Ctrl + A bilan butun hujjatni belgilaŋ. Ctrl + Alt + R ni bosiŋ. Tahlil har 500 ta birlikda holatni tekşiradi. Amal tugagunça oynani almaştirmaŋ. |
| PowerPoint | Slaydni tahrirlaş rejimida matn içiga bosiŋ. Ögiriş uçun matnni yoki bitta matn blokini belgilaŋ. Slayd namoyişida işlamaydi. |
| Excel va klassik Outlook | Excel’da matnli kataklarni belgilaŋ. Formulalar ötkazib yuboriladi. Outlook’da xat muharriri bilan ulaniş tajribaviy. |
| Chrome, Edge, Firefox, YouTube, HEMIS | Natija brauzer va sayt matn maydonini Windows’ga qanday taqdim etişiga boğliq. Manzil satrida qöşimça çeklovlar bor. |
| Telegram, AyuGram, WhatsApp | Oxirgi sözni tekşiriş uçun yuborişdan oldin probel bosiŋ. Ayrim Yuboriş tugmalari tanilmasligi mumkin. |

**Tayyor fayl uçun** soat yonidagi Ö menyusidan **Faylni ögiriş…** ni tanlaŋ. Natijani alohida nusxaga saqlaŋ. Şriftlar, jadvallar va murakkab formatlarni tekşiriŋ.

<details>
<summary><strong>Fayl formatlari va çeklovlar</strong></summary>

| Tur | Keŋaytmalar |
|---|---|
| Word | DOCX, DOCM, DOTX, DOTM |
| Excel | XLSX, XLSM, XLTX, XLTM |
| PowerPoint | PPTX, PPTM, POTX, POTM |
| Matn | TXT, MD, CSV |

Eski DOC, XLS, PPT va PDF fayllari bevosita ögirilmaydi. Word’da himoyalangan va özgarişlar kuzatilayotgan hujjatlar çeklangan. 500 sözdan uzun tanlovlar mumkin, ammo butun tanlov xotirada saqlanadi.

</details>

## Luğat va til modeli

**7 197 271** — bazada qayd etilgan keŋaytirilgan söz şakllari soni. Bitta özakdan bir neçta şakl hosil böladi. Masalan, **ördak**, **ördaklar** va **ördaklarimizga**.

| R8 bazasidagi körsatkiç | Soni |
|---|---:|
| Özbekça asosiy sözlar | 86 953 |
| Özbekça söz şakllari jadvali | 972 255 |
| Apostrofsiz tiklaş yozuvlari | 113 774 |
| Inglizça va tibbiy birliklar | 610 589 |
| Terminologiya jadvali | 1 022 541 |
| Takrorlari olib taşlangan luğat birliklari | 1 459 742 |

Guruhlar kesişadi. Ularni qöşib umumiy son çiqarilmaydi. Ilmiy va tibbiy atamalar uçun [MeSH 2026](https://www.nlm.nih.gov/databases/download/mesh.html) va [OpenAlex](https://github.com/ourresearch/openalex-topic-classification) materiallaridan foydalanilgan. Atamalar röyxati tibbiy ta’riflarni öz içiga olmaydi.

**KenLM 3** oldingi ikki sözgaça tayanib ayrim variantlarni baholaydi. Özak, qöşimça va istisno qoidalari ham tanlovga ta’sir qiladi. R8 tarkibida KenLM 5 yöq.

## Maxfiylik va nosozliklar

Dastur joriy söz va qisqa kontekstni tezkor xotirada qayta işlaydi. Avtomatik ögirişda yozuvlar tarixi diskka saqlanmaydi. Bufer rejimida matn parçasi Windows bufer tarixida qolişi mumkin. Himoyalangan maydonlarni taniş ilovaga boğliq. **Parol, karta yoki maxfiy matn kiritişdan oldin OFF ni tanlaŋ.**

Win + L yoki uyqudan keyin ON körinsa ham almaştiriş işlamasa, OFF/ON qilişdan **oldin** Sozlamalar → Yöriqnoma → **Diagnostikani saqlaş (JSON)** ni tanlaŋ. [Muammo yuborişda](https://github.com/komilovravshan/UzSmartKeyboard/issues/new) ilova va Windows versiyasini, takrorlaş qadamlari hamda kutilgan natijani yoziŋ. Maxfiy matn yubormaŋ.

## Dasturçilar uçun

R8.1.2 niŋ aynan şu yiğilmasiga tegişli [manba ZIP](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/UzSmartKeyboard-Source-R8.1.2-AutostartFix.zip) va [reliz va sinov qöllanmasi](https://github.com/komilovravshan/UzSmartKeyboard/releases/tag/R8.1.2-AutostartFix) dan foydalaniŋ. Repozitoriy ildizidagi eski kod papkalari va avtomatik yiğiş skripti avvalgi versiyaga tegişli. Yirik bazalar va til modeli örnatgiçga kiritilgan.

- **Python va Tkinter** — interfeys, sozlamalar va matnni tahlil qiliş.
- **SQLite va KenLM 3** — luğat, indekslar va kontekst bahosi.
- **Windows API, UI Automation, Office COM** — faol maydonni tekşiriş va tahrirlaş.
- **C/C++** — mahalliy komponentlar; R8.1.2 x64 örnatgiçi va launcher C tilida yiğilgan.

Sinovlarda beshta ilova taqlidida 20 xil söz 100 000 marta qayta işlandi. Bu natija haqiqiy Windows aniqligi yoki 99% kafolatini bermaydi.

[Özgarişlar](CHANGELOG.md) · [Maxfiylik](PRIVACY.md) · [SHA-256](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/SHA256SUMS.txt) · [GPL-3.0](LICENSE)

© Komilov Ravshan


</details>

© Komilov Ravshan · [Litsenziya](LICENSE)

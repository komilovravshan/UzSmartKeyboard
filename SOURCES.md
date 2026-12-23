# Luğat manbalari va litsenziyalar

- [uz-hunspell](https://github.com/u2b3k/uz-hunspell) luğati va qöşimça qoidalari, [GPL-3.0](data/uz.txt).
- [dwyl/english-words](https://github.com/dwyl/english-words) inglizça sözlari, [Unlicense](data/license.txt).
- [MeSH 2026](https://www.nlm.nih.gov/databases/download/mesh.html), U.S. National Library of Medicine (NLM). Data derived from 2026 Medical Subject Headings descriptors, qualifiers and supplementary records. 996,205 normalized term and synonym spellings. No definitions. This software is independent of NLM and has not been endorsed by NLM. [MeSH terms and conditions](https://www.nlm.nih.gov/databases/download/terms_and_conditions_mesh.html).
- [OpenAlex Topics v2](https://github.com/ourresearch/openalex-topic-classification/tree/main/v2/data/topics), 31 865 ta ilmiy kalit ibora va soha yorliqlari. Qöşimça 160 ta mahalliy atama va ibora data/atamalar.txt da. Xalqaro atamalarniŋ katta qismi inglizça. Röyxat barça fan sohalarini töliq qamramaydi.
- [Manrope](https://github.com/sharanda/manrope), [SIL Open Font License 1.1](Manrope-OFL.txt). [Python](https://www.python.org/), Tcl/Tk va [NSIS](https://nsis.sourceforge.io/) öz litsenziyalari asosida tarqatiladi. Dastur va örnatiş skriptlari [GPL-3.0-only](LICENSE).
- [pywin32 308](https://pypi.org/project/pywin32/308/) Office COM bilan işlaş uçun. Tarqatilgan qismlarniŋ litsenziyalari runtime içidagi win32-license.txt va win32com-License.txt fayllarida.

## Hisoblaş

1 459 742 ta noyob asos, inglizça luğat yozuvi va termin. Bu son asl manbalardagi yozuvlar birlaşmasidan takrorlar çiqarib taşlanganda hosil böladi. Luğatdagi barça yozuvlar qölda tekşirilmagan. 7–8 million sifatli yozuv uçun litsenziyasi va sifati tekşirilgan qöşimça korpus talab etiladi.

| Guruh | Soni |
|---|---:|
| Özbekça asoslar | 86 953 |
| Asoslar bilan birga Hunspell şakllari | 972 255 |
| Asoslarga qöşilgan şakllar | 885 302 |
| Inglizça manbadagi takrorsiz yozuvlar | 370 105 |
| Inglizça va tibbiy sözlar indeksi | 610 589 |
| Takrorsiz terminlar | 1 022 541 |
| Şulardan boş joy qatnaşgan iboralar | 766 254 |
| MeSH nomlari va sinonimlari birga | 996 205 |
| OpenAlex kalit iboralari va yönalişlar | 31 865 |
| Apostrofsiz şakllar xaritasi | 113 774 |

Guruhlar kesişadi. Sonlarni qöşmaŋ. MeSH faylida sinonimlar va asosiy nomlar birga saqlangan. Alohida sinonimlar soni aniqlanmagan. SQLite notices jadvalida manbalar yozilgan. data/ fayllari va dictionary.py yiğiş skripti manba arxivida mavjud.

## 7.0.0 · Lokal statistik model

Leipzig Corpora Collection, Universität Leipzig, Uzbek Wikipedia 2021, uzb_wikipedia_2021_100K. Wikipedia contributors. https://downloads.wortschatz-leipzig.de/corpora/uzb_wikipedia_2021_100K.tar.gz
Model uchun 76 315 ta normallashtirilgan gapdan foydalanildi. data/weights7.gz faylida tanlovlar va qisqa kontekst qoidalari saqlanadi. Öqitiş kodi tests/train7.py faylida. KenLM alohida tajribada soliştirildi. Ushbu paketga KenLM dasturi kiritilmagan. Model ma’lumotlari uchun manba shartlarini tekshiring. https://wortschatz.uni-leipzig.de/en/download

## 8.0.0 · KenLM 3-gram

KenLM 0.3.0, https://github.com/kpu/kenlm. The training partition was the same 76,315 normalized Uzbek Wikipedia sentences used in version 7. Build an ARPA model with lmplz -o 3 -S 300M --discount_fallback <fit >3.arpa. Compile tests/scores.cc against KenLM and run python tests/compile8.py /path/to/scores 3.arpa. The derived data/ken3.gz stores high-confidence decisions, backoff exceptions, spellings and the ARPA checksum. No full ARPA, KenLM binary or online service is required at runtime.
UzSmartKeyboard · KenLM · tajriba modellari

Manbalar va minnatdorçilik

1. MLDataScientist, Uzbek News Dataset (2023), CC BY 4.0
https://huggingface.co/datasets/MLDataScientist/Uzbek_news_dataset
cf0008591608b3ff8cd2df7eb6e1ae70d4e932c4, train fayllari 0–2.
https://creativecommons.org/licenses/by/4.0/

2. Özbekiston Respublikasi Raqamli texnologiyalar vazirligi, Uzbek Language Corpus, ODC-By
https://huggingface.co/datasets/Digitaluz/uzbek-language-corpus
69767c13e8b22eba7ac23ce1e99bb72a6e048cf0, train-00000-of-00136.parquet, Web / Latin.
Contains information from the Uzbek Language Corpus, which is made available under the Open Data Commons Attribution License (ODC-By).
https://opendatacommons.org/licenses/by/1-0/

3. Leipzig Corpora Collection, Universität Leipzig, Uzbek News 2020 30K, Uzbek Wikipedia 2021 100K (Wikipedia hissadorlari). Faqat öqitiş qismi. https://wortschatz.uni-leipzig.de/en/download
https://downloads.wortschatz-leipzig.de/corpora/uzb_news_2020_30K.tar.gz
https://downloads.wortschatz-leipzig.de/corpora/uzb_wikipedia_2021_100K.tar.gz

4. UzSmartKeyboard V8 luğati, uz-hunspell https://github.com/u2b3k/uz-hunspell GPL-3.0. Luğatniŋ hosil qilingan şakllari uz.marisa faylida. Manba va qoidalar dictionary/ papkasida.

5. Kenneth Heafield, Ivan Pouzyrevsky, Jonathan H. Clark, Philipp Koehn. Scalable Modified Kneser-Ney Language Model Estimation. ACL 2013. https://github.com/kpu/kenlm commit 4cb443e60b7bf2c0ddf3c745378f76cb59e254e5. Öqitiş uçun foydalanuvçi yuborgan kod işlatildi.

Matnlar kiçik harfga ötkazildi, apostroflar birxillaştirildi, qisqa, uzun, luğatga kam mos keladigan va takror gaplar filtrlandi. Xom matnlar arxivga kiritilmadi. Qayta tarqatişda asl manbalar şartlarini tekşiriŋ.

R7.4 · restore99.db va roots.gz

MLDataScientist, Uzbek News Dataset, https://huggingface.co/datasets/MLDataScientist/Uzbek_news_dataset (CC BY 4.0), va Wikimedia Wikipedia https://huggingface.co/datasets/wikimedia/wikipedia 20231101.uz ma’lumotlaridan lotin yozuvidagi sözlar ajratildi. Apostroflar birxillaştirildi va takroriy gaplar çiqarildi. Matnlar örniga hosil qilingan chastota va kontekst jadvallari saqlanadi. Yaŋi qoidalar offline işlaydi. 2 852 250 ta yozuvga kontekst va muqobil yozilişlar ham kiradi.

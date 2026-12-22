<p align="center"><b>English</b>　·　<a href="README.md">Özbekça</a></p>

<img src="uzsmart-r8.svg" width="100%" alt="UzSmartKeyboard Professional — Ş Ç Ö Ğ Ŋ">

<p align="center"><strong>Type “Shoshilinch xabar” and press Space to get “Şoşilinç xabar”.</strong></p>
<p align="center"><a href="https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/UzSmartKeyboard-Setup-R8.1.2-AutostartFix-x64.exe"><strong>Download for Windows · 177.9 MB</strong></a>　|　<a href="https://github.com/komilovravshan/UzSmartKeyboard/releases/tag/R8.1.2-AutostartFix">Release notes</a>　|　<a href="https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/UzSmartKeyboard-Source-R8.1.2-AutostartFix.zip">R8.1.2 source code</a></p>

## R8.1.2 · AutostartFix

UzSmartKeyboard converts Uzbek letter combinations to **ş, ç, ö, ğ, ŋ** in supported Windows text fields. Conversion runs locally. The installer includes Python, the dictionaries and the language model. No API key or internet connection is required.

> [!IMPORTANT]
> **R8.1.2 AutostartFix is an unsigned release.** Keep Windows protections enabled. The maintainer has tested this release on Windows; compatibility across Windows and Office versions should be checked separately. Try document conversion on a copy first.

## First run

1. If an earlier version is running, right-click **Ö** in the system tray and choose **Dasturdan çiqiş** to exit.
2. Run the installer. You can choose whether the app starts when you sign in. This build includes revised automatic startup and activation recovery; verify these on your actual Windows installation.
3. With the switch **ON**, type `shoshilinch` in Notepad and press Space. Expect **şoşilinç**.

| Input | Expected output | What it tests |
|---|---|---|
| `O'qituvchilarning yangi g'oyasi` | **Öqituvçilarniŋ yaŋi ğoyasi** | Several conversions per word |
| `qogoz` | **qoğoz** | Missing apostrophe |
| `ordaklarimizga` | **ördaklarimizga** | Roots and suffixes |
| `eshikni ochdi` | **eşikni oçdi** | Opened the door |
| `chiroqlar ochdi` | **çiroqlar öçdi** | The lights went out |
| `bilaan` | **bilan** | Typo correction |

When context is ambiguous, type the apostrophe explicitly. For example, `o'chdi` indicates **öçdi**.

## Controls

| Shortcut | Action |
|---|---|
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>K</kbd> | Toggle automatic conversion |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>S</kbd> | Open settings |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd> | Convert a selection in a supported editor |
| <kbd>Ctrl</kbd> + <kbd>Z</kbd> | Undo where supported by the editor |
| <kbd>X</kbd> | Hide the window. Conversion continues if ON. |

### Customize typing

- **Harflar** lets you toggle `sh`, `ch`, `ng`, `o'` and `g'` individually.
- **English words** are converted by default. To preserve words like `chat` and `shop`, turn off **Inglizça sözlarni ham ögiriş**.
- **Typing aids** include KenLM 3, apostrophe recovery, typo correction, sentence capitalization and double-space punctuation. Each has its own switch.
- **Şaxsiy luğat** stores personal replacements. Enter the same spelling twice to protect a name. Import or export your dictionary as JSON.
- **Dasturlar** lets you select application groups and exclude programs or sites by window title.
- **Input methods** include automatic routing, Unicode input and clipboard paste. Windows Text Services Framework (TSF) integration is optional.

## Documents and apps

| Environment | How to use it |
|---|---|
| Word | Select text or press Ctrl + A on a copy, then Ctrl + Alt + R. Keep Word active. R8 checks progress every 500 tokens and keeps the selection in memory. |
| PowerPoint | In editing view, click inside the text. For batch conversion select text or a single text box. Slide show mode is unsupported. |
| Excel and classic Outlook | Select text cells in Excel. Formulas are skipped. Classic Outlook integration is experimental. |
| Chrome, Edge, Firefox, YouTube, HEMIS | Support depends on how the browser exposes the field to Windows. Address bars have additional safeguards. |
| Telegram, AyuGram, WhatsApp | Press Space before sending to check the last word. Some Send buttons may go undetected. |

Use **Ö → Faylni ögiriş…** in the system tray to convert a file into a separate copy. Check fonts, tables and complex layouts afterwards.

<details>
<summary><strong>File formats and limits</strong></summary>

| Type | Extensions |
|---|---|
| Word | DOCX, DOCM, DOTX, DOTM |
| Excel | XLSX, XLSM, XLTX, XLTM |
| PowerPoint | PPTX, PPTM, POTX, POTM |
| Text | TXT, MD, CSV |

Legacy DOC, XLS, PPT and PDF files are unsupported. Protection and tracked changes can prevent Word edits. R8 accepts selections longer than 500 words.

</details>

## Dictionary and language model

The database reports **7,197,271 expanded word forms**. One root can produce several forms, such as **ördak**, **ördaklar** and **ördaklarimizga**.

| R8 database metric | Count |
|---|---:|
| Uzbek base words | 86,953 |
| Uzbek word-form table | 972,255 |
| Apostrophe recovery entries | 113,774 |
| English and medical tokens | 610,589 |
| Terminology entries | 1,022,541 |
| Unique vocabulary entries | 1,459,742 |

These sets overlap. Scientific and medical entries draw on [MeSH 2026](https://www.nlm.nih.gov/databases/download/mesh.html) and [OpenAlex](https://github.com/ourresearch/openalex-topic-classification). The terminology list contains spellings and synonyms without medical definitions.

**KenLM 3** scores some alternatives using up to two preceding words. The engine also applies root, suffix and exception rules. KenLM 5 is not included.

## Privacy and troubleshooting

The app processes the current word and brief context in memory without saving a typing history. Clipboard mode can leave fragments in Windows clipboard history. Sensitive-field detection depends on the host. **Switch OFF before entering passwords, card details or confidential text.**

If conversion stops after locking or sleep while the switch still shows ON, open **Sozlamalar → Yöriqnoma → Diagnostikani saqlaş (JSON)** before toggling the switch. [Report a problem](https://github.com/komilovravshan/UzSmartKeyboard/issues/new) with the Windows and application versions, reproduction steps and expected result. Leave out confidential text.

## For developers

Use the [R8.1.2 source ZIP](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/UzSmartKeyboard-Source-R8.1.2-AutostartFix.zip) and [test guide in Uzbek](R8-START.txt). The root source directories and build workflow belong to an earlier version. The installer contains the large databases and language model.

- **Python and Tkinter** handle the interface, preferences and text processing.
- **SQLite and KenLM 3** provide dictionary lookups and context scoring.
- **Windows API, UI Automation and Office COM** handle field detection and editing.
- **C/C++** provide native components; the R8.1.2 x64 installer and launcher are built in C.

The stress test replayed 20 distinct words 100,000 times across five simulated applications. It does not measure accuracy in live Windows applications.

[Changes](CHANGELOG.md) · [Privacy](PRIVACY.md) · [SHA-256](https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R8.1.2-AutostartFix/SHA256SUMS.txt) · [GPL-3.0](LICENSE)

© Komilov Ravshan

# UzSmartKeyboard

**Windows 10/11 x64 · 2.1.3 beta · GPL-3.0-only · Unsigned**

UzSmartKeyboard converts Uzbek letter pairs at word boundaries in supported Windows text fields. The conversion runs locally. English dictionary matches stay unchanged, with one deliberate exception for the Uzbek word “tog”.

| Input | Output |
| --- | --- |
| shahar, Shahar, SHAHAR | şahar, Şahar, ŞAHAR |
| O'zbekiston, g'alaba | Özbekiston, ğalaba |
| ordaklarimizga, qogoz, tog | ördaklarimizga, qoğoz, toğ |
| chat, shop, shell | chat, shop, shell |

## Foydalaniş

1. Windows x64 da sinov versiyasini faqat manbasiga işonsaŋiz örnatiŋ. Windows bloklasa, himoyani yoqilgan holda qoldiriŋ.
2. Örnatgiç joriy foydalanuvçi profiliga dastur va yorliqlarni qöşadi. Birinçi örnatişda avtomatik işga tuşiş va ögiriş ixtiyoriy.
3. UzSmartKeyboard oynasida **ON** ni tanlaŋ. Word dagi böş hujjatda EN klaviatura bilan «shahar» yozib, probel bosiŋ. Natija «şahar» bölişi kerak.
4. Sozlamalarda Telegram, Microsoft Office va brauzerlarni alohida tanlaŋ. Şaxsiy luğatga har qatorga bittadan juftlik, masalan, bosh=boş kiritiŋ.
5. **OFF** ögirişni töxtatadi. **F8** oxirgi ögirişni keyingi tugmagacha 4 soniya içida qaytaradi. Enter bilan yuborilgan xabarni qaytarmaydi. **Çiqiş** dasturni yopadi. X oynani trayga yiğadi.
6. Öçiriş uçun dasturdan çiqiŋ va Windows Settings → Apps → Installed apps → UzSmartKeyboard → Uninstall ni tanlaŋ. Şaxsiy luğat va sozlamalar ham öçadi.

## Scope and limitations

The foreground application allowlist covers Telegram Desktop, selected Office applications and mainstream browsers. YouTube runs in the browser group. Python, IDEs and terminal processes are excluded. Known web IDEs are filtered using window titles and UI Automation metadata. Detection is incomplete. Switch OFF before entering sensitive text, formulas or code.

The app uses a low-level Windows keyboard hook, a mouse hook for focus changes, Windows UI Automation and SendInput. Auto mode prefers clipboard paste for selected Office and Telegram windows. Pasting may affect clipboard history. Some editors ignore simulated input, autoformat punctuation or send on Enter. Rapid typing and focus changes can cause missed or incorrect replacements, including text loss. Test on disposable text first. Read [Privacy](PRIVACY.md).

## Build and test

Use a clean checkout, standard CPython 3.12.10 x64 with Tcl/Tk and NSIS 3.11 on Windows. Run these commands from the repository root. No pip packages are needed.

    python -B -X utf8 build.py --test-only
    python -B -X utf8 build.py

The build recreates the disposable build directory. It checks the dictionary hashes, builds SQLite, runs tests, verifies the official Python embeddable archive against its SHA-256, copies Tcl/Tk from the build interpreter, tests the GUI dependencies on Windows and compiles the launcher and installer. Set MAKENSIS to the compiler path if needed. UZ_CPYTHON_ZIP can point to an offline copy of python-3.12.10-embed-amd64.zip from python.org.

GitHub Actions → Windows build → Artifacts provides the unsigned installer and SHA256SUMS.txt after a successful run. A workflow build does not publish a GitHub Release. See [Signing and release checks](SIGNING.md). Windows end-to-end compatibility has not been confirmed.

## Sources and licensing

Application source and installer scripts are distributed under [GPL-3.0-only](LICENSE). Bundled inputs retain their own terms.

- [uz-hunspell](https://github.com/u2b3k/uz-hunspell) — uz_UZ.dic, [GPL-3.0](data/uz.txt).
- [english-words](https://github.com/dwyl/english-words) — words_alpha.txt, [Unlicense](data/license.txt).
- [CPython 3.12.10](https://www.python.org/downloads/release/python-31210/) and Tcl/Tk are included at build time. The Python distribution includes LICENSE.txt.
- [NSIS](https://nsis.sourceforge.io/) builds the installer and launcher.

The dictionary builder normalizes case and apostrophes, removes affix flags, filters unsupported entries and builds an unambiguous restoration map. The installer includes the application source archive.

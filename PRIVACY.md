# UzSmartKeyboard privacy policy

UzSmartKeyboard runs locally. It has no telemetry, account, remote commands or network upload feature. The developer build retrieves dependencies separately.

## While running

Windows delivers keyboard and mouse events to the app. OFF pauses conversion. Exit fully closes the app and removes its hooks. While enabled, the app checks foreground process names, window titles, control types, class names, automation identifiers and password flags to limit where conversion occurs. It does not request the text of the focused control.

Current word fragments, pending replacements and the most recent undo operation are processed in memory. The optional last-word display can show converted text. The app does not write a typing history to disk. Password detection depends on what each application reports. Use OFF before entering passwords, payment information or confidential text.

## Clipboard and preferences

For clipboard paste the app temporarily reads existing plain text, places a replacement on the clipboard and attempts to restore the previous text unless another app changed it. Windows clipboard history, cloud sync and third-party clipboard utilities may retain content. Restoration may fail if the clipboard is busy. Choose Unicode mode to avoid clipboard paste.

User preferences and explicitly added custom dictionary entries are stored under HKCU\Software\UzSmartKeyboard. Optional automatic launch uses the UzSmartKeyboard value under HKCU\Software\Microsoft\Windows\CurrentVersion\Run. Installation creates Desktop and Start Menu shortcuts. Uninstall removes these preferences, shortcuts and installed program files. External clipboard histories remain outside the app's control.

Report issues without private text or account credentials. Use synthetic examples.

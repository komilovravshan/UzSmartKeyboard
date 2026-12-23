Unicode true
RequestExecutionLevel user
ManifestSupportedOS all
VIProductVersion "7.7.0.0"
VIAddVersionKey "ProductName" "UzSmartKeyboard"
VIAddVersionKey "ProductVersion" "R7.7"
VIAddVersionKey "FileVersion" "R7.7"
VIAddVersionKey "FileDescription" "UzSmartKeyboard R7.7 Professional"
VIAddVersionKey "License" "GPL-3.0"
VIAddVersionKey "LegalCopyright" "© Komilov Ravshan"
SilentInstall silent
Icon "../Uz.ico"
Name "UzSmartKeyboard"
OutFile "UzSmartKeyboard.exe"
!include "FileFunc.nsh"
Section
  IfFileExists "$EXEDIR\runtime\launch.pyw" 0 missing
  IfFileExists "$EXEDIR\runtime\pythonw.exe" 0 missing
  SetOutPath "$EXEDIR\runtime"
  ${GetParameters} $0
  ClearErrors
  StrCmp $0 "--startup" auto
  Exec '"$EXEDIR\runtime\pythonw.exe" -B "$EXEDIR\runtime\launch.pyw" --show'
  Goto done
  auto:
  Exec '"$EXEDIR\runtime\pythonw.exe" -B "$EXEDIR\runtime\launch.pyw" --startup'
  done:
  IfErrors failed success
  missing:
  StrCpy $1 "Runtime files missing"
  Goto logerror
  failed:
  StrCpy $1 "Windows could not launch pythonw.exe"
  logerror:
  CreateDirectory "$LOCALAPPDATA\UzSmartKeyboard"
  ClearErrors
  FileOpen $2 "$LOCALAPPDATA\UzSmartKeyboard\launcher-error.txt" w
  IfErrors showerror
  FileWrite $2 "$1$\r$\n"
  FileClose $2
  showerror:
  MessageBox MB_ICONSTOP "UzSmartKeyboard işga tuşmadi. Runtime fayllarini tekşiriŋ yoki dasturni qayta örnatiŋ."
  SetErrorLevel 1
  Quit
  success:
  Delete "$LOCALAPPDATA\UzSmartKeyboard\launcher-error.txt"
SectionEnd

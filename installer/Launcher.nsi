Unicode true
RequestExecutionLevel user
SilentInstall silent
Icon "../Uz.ico"
Name "UzSmartKeyboard"
OutFile "UzSmartKeyboard.exe"
!include "FileFunc.nsh"
Section
  SetOutPath "$EXEDIR\runtime"
  IfFileExists "$EXEDIR\runtime\launch.pyw" +3
  MessageBox MB_ICONSTOP "launch.pyw topilmadi. Dastur qayta örnatilişi kerak."
  Quit
  ${GetParameters} $0
  ClearErrors
  StrCmp $0 "--startup" auto
  Exec '"$EXEDIR\runtime\pythonw.exe" "$EXEDIR\runtime\launch.pyw" --show'
  Goto done
  auto:
  Exec '"$EXEDIR\runtime\pythonw.exe" "$EXEDIR\runtime\launch.pyw" --startup'
  done:
  IfErrors 0 +2
  MessageBox MB_ICONSTOP "Dastur işga tuşmadi. Windows xatosini tekşiriŋ."
SectionEnd

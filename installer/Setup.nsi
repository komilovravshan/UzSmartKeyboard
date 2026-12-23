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
Name "UzSmartKeyboard R7.7"
Caption "UzSmartKeyboard  •  Örnatiş"
OutFile "UzSmartKeyboard-Setup-R7.7.exe"
InstallDir "$LOCALAPPDATA\Programs\UzSmartKeyboard"
SetCompressor zlib
Icon "Uz.ico"
UninstallIcon "Uz.ico"
BrandingText "UzSmartKeyboard   /   R7.7   /   32 + 64 bit"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
Var Auto
Var Enabled
Var A
Var E
Var F
Page custom Options SaveOptions
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
LoadLanguageFile "${NSISDIR}\Contrib\Language files\Uzbek.nlf"
MiscButtonText "Ortga" "Davom etiş" "Bekor qiliş" "Yopiş"
InstallButtonText "Örnatiş"
UninstallButtonText "Olib taşlaş"
UninstallText "UzSmartKeyboard, yorliqlar va dastur sozlamalari olib taşlanadi."
AutoCloseWindow true
Function .onInit
    ${IfNot} ${AtLeastWin7}
        MessageBox MB_ICONSTOP "Windows 7 SP1 yoki yaŋiroq Windows kerak."
        Abort
    ${EndIf}
    ${If} ${RunningX64}
        SetRegView 64
    ${EndIf}
    StrCpy $Auto 1
    StrCpy $Enabled 1
    ClearErrors
    ReadRegDWORD $0 HKCU "Software\UzSmartKeyboard" "Enabled"
    ${IfNot} ${Errors}
        StrCpy $Enabled $0
        ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
        ${If} $0 == ""
            StrCpy $Auto 0
        ${Else}
            StrCpy $Auto 1
        ${EndIf}
    ${EndIf}
FunctionEnd
!macro CheckClosed
    System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\UzSmartKeyboard") p.r0'
    ${If} $0 != 0
        System::Call 'kernel32::CloseHandle(p r0)'
        MessageBox MB_ICONEXCLAMATION "UzSmartKeyboard işlayapti. Soat yonidagi belgini öŋ tugma bilan bosib, dasturdan çiqiŋ. Söŋ qayta urinib köriŋ."
        Abort
    ${EndIf}
!macroend
Function Options
    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
        Abort
    ${EndIf}
    ${NSD_CreateLabel} 4u 2u 96% 24u "UzSmartKeyboard"
    Pop $0
    CreateFont $F "Segoe UI" 16 700
    SendMessage $0 ${WM_SETFONT} $F 1
    SetCtlColors $0 0x075AE3 transparent
    ${NSD_CreateLabel} 4u 30u 96% 24u "Iş stoliga yorliq qöyiladi. Klaviaturani siçqonça bilan ON/OFF tugmasi orqali boşqariŋ."
    Pop $0
    ${NSD_CreateCheckBox} 4u 59u 95% 17u "Windows ga kirganda avtomatik işga tuşsin"
    Pop $A
    ${NSD_SetState} $A $Auto
    ${NSD_CreateCheckBox} 4u 80u 95% 17u "Örnatilgandan söŋ söz ögiriş yoqilsin (ON)"
    Pop $E
    ${NSD_SetState} $E $Enabled
    ${NSD_CreateLabel} 4u 106u 96% 32u "Faol rejimda dastur klaviaturada yozilgan joriy sözni qurilmada qayta işlaydi. Parol yozişdan oldin OFF ni tanlaŋ."
    Pop $0
    nsDialogs::Show
FunctionEnd
Function SaveOptions
    !insertmacro CheckClosed
    ${NSD_GetState} $A $Auto
    ${NSD_GetState} $E $Enabled
FunctionEnd
Section "UzSmartKeyboard"
    ${If} ${RunningX64}
        SetRegView 64
    ${EndIf}
    SetShellVarContext current
    SetOutPath "$INSTDIR"
    ClearErrors
    File /oname=UzSmartKeyboard.exe "app\UzSmartKeyboard.exe"
    File "Uz.ico"
    IfErrors 0 +3
    MessageBox MB_ICONSTOP "Asosiy fayllar örnatilmadi."
    Abort
    SetOutPath "$INSTDIR\runtime"
    Delete "$INSTDIR\runtime\Inter-Regular.ttf"
    Delete "$INSTDIR\runtime\Inter-Bold.ttf"
    Delete "$INSTDIR\runtime\Inter-Medium.ttf"
    Delete "$INSTDIR\runtime\Inter-SemiBold.ttf"
    Delete "$INSTDIR\runtime\Inter-OFL.txt"
    ClearErrors
    SetOverwrite on
    File /r "app\runtime\*"
    ${If} ${RunningX64}
        ${If} ${AtLeastWin10}
            File /r "modern\*"
        ${Else}
            File /r "legacy64\*"
        ${EndIf}
    ${Else}
        File /r "legacy32\*"
    ${EndIf}
    SetOutPath "$INSTDIR"
    File "UzSmartKeyboard-Source.zip"
    IfErrors 0 +3
    MessageBox MB_ICONSTOP "Yaŋilaniş tugamadi. Dasturdan çiqib, örnatgiçni qayta oçiŋ."
    Abort
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    ClearErrors
    CreateShortCut "$DESKTOP\UzSmartKeyboard.lnk" "$INSTDIR\UzSmartKeyboard.exe" "" "$INSTDIR\Uz.ico" 0
    IfErrors 0 +2
    MessageBox MB_ICONEXCLAMATION "Iş stolida yorliq yaratilmadi. Start menyusini tekşiriŋ."
    CreateShortCut "$SMPROGRAMS\UzSmartKeyboard.lnk" "$INSTDIR\UzSmartKeyboard.exe" "" "$INSTDIR\Uz.ico" 0
    ClearErrors
    WriteRegDWORD HKCU "Software\UzSmartKeyboard" "Enabled" $Enabled
    ${If} ${Errors}
        MessageBox MB_ICONEXCLAMATION "ON/OFF holatini saqlab bo‘lmadi. Sozlamalarni tekşiriŋ."
    ${EndIf}
    ${If} $Auto == 1
        ClearErrors
        WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard" '"$INSTDIR\UzSmartKeyboard.exe" --startup'
        ${If} ${Errors}
            MessageBox MB_ICONEXCLAMATION "Windows bilan avtomatik işga tuşiriş yozuvi saqlanmadi. Sozlamalarni tekşiriŋ."
        ${Else}
            ClearErrors
            ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
            StrCmp $0 '"$INSTDIR\UzSmartKeyboard.exe" --startup' autostart_verified
            MessageBox MB_ICONEXCLAMATION "Avtomatik işga tuşiriş manzili tasdiqlanmadi."
            autostart_verified:
        ${EndIf}
    ${Else}
        DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
        ClearErrors
        ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
        ${If} $0 != ""
            MessageBox MB_ICONEXCLAMATION "Windows bilan işga tuşiriş yozuvini o‘çirib bo‘lmadi."
        ${EndIf}
    ${EndIf}
    !define UN "Software\Microsoft\Windows\CurrentVersion\Uninstall\UzSmartKeyboard"
    WriteRegStr HKCU "${UN}" "DisplayName" "UzSmartKeyboard"
    WriteRegStr HKCU "${UN}" "DisplayVersion" "R7.7"
    WriteRegStr HKCU "${UN}" "DisplayIcon" "$INSTDIR\Uz.ico"
    WriteRegStr HKCU "${UN}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegDWORD HKCU "${UN}" "NoModify" 1
    WriteRegDWORD HKCU "${UN}" "NoRepair" 1
    ClearErrors
    Exec '"$INSTDIR\UzSmartKeyboard.exe"'
    IfErrors 0 +2
    MessageBox MB_ICONSTOP "UzSmartKeyboard.exe oçilmadi."
SectionEnd
Section "Uninstall"
    !insertmacro CheckClosed
    ${If} ${RunningX64}
        SetRegView 64
    ${EndIf}
    SetShellVarContext current
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
    ReadRegDWORD $0 HKCU "Software\UzSmartKeyboard" "TSF9"
    ${If} $0 == 1
        SetOutPath "$INSTDIR\runtime"
        ExecWait '"$INSTDIR\runtime\pythonw.exe" -B "$INSTDIR\runtime\tsf9.py" --remove'
        SetOutPath "$INSTDIR"
    ${EndIf}
    DeleteRegKey HKCU "${UN}"
    DeleteRegKey HKCU "Software\UzSmartKeyboard"
    Delete "$LOCALAPPDATA\UzSmartKeyboard\startup-status.json"
    Delete "$LOCALAPPDATA\UzSmartKeyboard\launcher-error.txt"
    RMDir "$LOCALAPPDATA\UzSmartKeyboard"
    Delete "$DESKTOP\UzSmartKeyboard.lnk"
    Delete "$SMPROGRAMS\UzSmartKeyboard.lnk"
    Delete "$INSTDIR\UzSmartKeyboard.exe"
    Delete "$INSTDIR\Uz.ico"
    Delete "$INSTDIR\UzSmartKeyboard-Source.zip"
    !include "remove-runtime.nsh"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
SectionEnd

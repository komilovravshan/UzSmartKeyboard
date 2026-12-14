Unicode true
RequestExecutionLevel user
Name "UzSmartKeyboard 2.1.3 Beta"
Caption "UzSmartKeyboard  •  Örnatiş"
OutFile "UzSmartKeyboard-Setup-2.1.3-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\UzSmartKeyboard"
SetCompressor zlib
Icon "Uz.ico"
UninstallIcon "Uz.ico"
BrandingText "UzSmartKeyboard   /   2.1.3 Beta"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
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
    ${IfNot} ${RunningX64}
        MessageBox MB_ICONSTOP "64 bitli Windows kerak."
        Abort
    ${EndIf}
    SetRegView 64
    StrCpy $Auto 0
    StrCpy $Enabled 0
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
        MessageBox MB_ICONEXCLAMATION "UzSmartKeyboard hali işlayapti. Eski nusxani traydan yopiŋ. Oyna oçilmasa, Task Manager da UzSmartKeyboard.exe jarayonini tugatiŋ."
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
    SetCtlColors $0 0x0D776B transparent
    ${NSD_CreateLabel} 4u 30u 96% 24u "Iş stoliga yorliq qöyiladi. Klaviaturani siçqonça bilan ON va OFF tugmalari orqali boşqariŋ."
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
    SetRegView 64
    SetShellVarContext current
    SetOutPath "$INSTDIR"
    File /oname=UzSmartKeyboard.exe "app\UzSmartKeyboard.exe"
    File "Uz.ico"
    SetOutPath "$INSTDIR\runtime"
    File /r "app\runtime\*"
    SetOutPath "$INSTDIR"
    File "UzSmartKeyboard-Source.zip"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    ClearErrors
    CreateShortCut "$DESKTOP\UzSmartKeyboard.lnk" "$INSTDIR\UzSmartKeyboard.exe" "" "$INSTDIR\Uz.ico" 0
    IfErrors 0 +2
    MessageBox MB_ICONEXCLAMATION "Iş stolida yorliq yaratilmadi. Start menyusini tekşiriŋ."
    CreateShortCut "$SMPROGRAMS\UzSmartKeyboard.lnk" "$INSTDIR\UzSmartKeyboard.exe" "" "$INSTDIR\Uz.ico" 0
    WriteRegDWORD HKCU "Software\UzSmartKeyboard" "Enabled" $Enabled
    ${If} $Auto == 1
        WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard" '"$INSTDIR\UzSmartKeyboard.exe" --startup'
    ${Else}
        DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
    ${EndIf}
    !define UN "Software\Microsoft\Windows\CurrentVersion\Uninstall\UzSmartKeyboard"
    WriteRegStr HKCU "${UN}" "DisplayName" "UzSmartKeyboard"
    WriteRegStr HKCU "${UN}" "DisplayVersion" "2.1.3 Beta"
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
    SetRegView 64
    SetShellVarContext current
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "UzSmartKeyboard"
    DeleteRegKey HKCU "${UN}"
    DeleteRegKey HKCU "Software\UzSmartKeyboard"
    Delete "$DESKTOP\UzSmartKeyboard.lnk"
    Delete "$SMPROGRAMS\UzSmartKeyboard.lnk"
    Delete "$INSTDIR\UzSmartKeyboard.exe"
    Delete "$INSTDIR\Uz.ico"
    Delete "$INSTDIR\UzSmartKeyboard-Source.zip"
    !include "remove-runtime.nsh"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
SectionEnd

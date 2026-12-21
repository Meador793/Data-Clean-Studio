; Windows installer (NSIS). Built by installers/build.py:
;   makensis -DVERSION=0.1.5 -DSTAGE=<abs path to dist/stage/windows> -DOUTFILE=<abs path .exe> DataCleanStudio.nsi
; Per-user install (no admin): the app creates its Python environment inside its own folder on first start.

Unicode true
!ifndef VERSION
  !define VERSION "0.0.0"
!endif
!define APP "DataClean Studio"
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\DataCleanStudio"

Name "${APP}"
OutFile "${OUTFILE}"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\DataClean Studio"
InstallDirRegKey HKCU "Software\DataCleanStudio" "InstallDir"
SetCompressor /SOLID lzma
VIProductVersion "0.0.0.0"
VIAddVersionKey "ProductName" "${APP}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "${APP} installer"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Meador793"

!include "MUI2.nsh"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Start DataClean Studio now (the first start downloads Python, a few minutes)"
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchApp
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "Install"
  SetOutPath "$INSTDIR"
  File /r "${STAGE}/*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  CreateDirectory "$SMPROGRAMS\${APP}"
  CreateShortCut "$SMPROGRAMS\${APP}\${APP}.lnk" "$INSTDIR\Start DataClean Studio.bat" "" "$INSTDIR\assets\app.ico"
  CreateShortCut "$SMPROGRAMS\${APP}\Install AI support.lnk" "$INSTDIR\Install AI support.bat"
  CreateShortCut "$SMPROGRAMS\${APP}\Install database drivers.lnk" "$INSTDIR\Install database drivers.bat"
  CreateShortCut "$SMPROGRAMS\${APP}\Uninstall ${APP}.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\${APP}.lnk" "$INSTDIR\Start DataClean Studio.bat" "" "$INSTDIR\assets\app.ico"

  WriteRegStr HKCU "Software\DataCleanStudio" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${REGKEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${REGKEY}" "Publisher" "Meador793"
  WriteRegStr HKCU "${REGKEY}" "URLInfoAbout" "https://github.com/Meador793/Data-Clean-Studio"
  WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${REGKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
SectionEnd

Function LaunchApp
  SetOutPath "$INSTDIR"
  ExecShell "" "$INSTDIR\Start DataClean Studio.bat"
FunctionEnd

Section "Uninstall"
  ; Keeps models\ (your GGUF files) and workspace\ (uploaded database files); removes everything else.
  RMDir /r "$INSTDIR\.venv"
  RMDir /r "$INSTDIR\.python"
  RMDir /r "$INSTDIR\.uv-cache"
  RMDir /r "$INSTDIR\.streamlit"
  RMDir /r "$INSTDIR\bin"
  RMDir /r "$INSTDIR\core"
  RMDir /r "$INSTDIR\guides"
  RMDir /r "$INSTDIR\samples"
  RMDir /r "$INSTDIR\assets"
  Delete "$INSTDIR\*.*"
  Delete "$INSTDIR\models\README.txt"
  RMDir "$INSTDIR\models"
  RMDir "$INSTDIR"

  Delete "$DESKTOP\${APP}.lnk"
  RMDir /r "$SMPROGRAMS\${APP}"
  DeleteRegKey HKCU "${REGKEY}"
  DeleteRegKey HKCU "Software\DataCleanStudio"
SectionEnd

!define APP_NAME "MARK XXXIX"
!define APP_EXECUTABLE "MARK_XXXIX.exe"
!define APP_ICON "app_icon.ico"
!define OUTPUT_EXE "dist\\MARK_XXXIX_Installer.exe"
!define SOURCE_DIR "dist\\MARK_XXXIX"

Name "${APP_NAME}"
OutFile "${OUTPUT_EXE}"
InstallDir "$PROGRAMFILES64\\${APP_NAME}"
RequestExecutionLevel admin
Icon "${APP_ICON}"

Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "Install"
    SetOutPath "$INSTDIR"
    File /r "${SOURCE_DIR}\\*.*"
    File "${APP_ICON}"
    CreateShortCut "$SMPROGRAMS\\${APP_NAME}.lnk" "$INSTDIR\\${APP_EXECUTABLE}" "" "$INSTDIR\\${APP_ICON}"
    CreateShortCut "$DESKTOP\\${APP_NAME}.lnk" "$INSTDIR\\${APP_EXECUTABLE}" "" "$INSTDIR\\${APP_ICON}"
SectionEnd

Section "Uninstall"
    Delete "$INSTDIR\\${APP_EXECUTABLE}"
    Delete "$INSTDIR\\${APP_ICON}"
    Delete "$SMPROGRAMS\\${APP_NAME}.lnk"
    Delete "$DESKTOP\\${APP_NAME}.lnk"
    RMDir /r "$INSTDIR"
SectionEnd

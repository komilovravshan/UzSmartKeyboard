# Release and signing checklist

This project has no approved signing provider yet. No automatic signing or publishing occurs. An unsigned binary can be blocked by Smart App Control. Leave security protections enabled.

1. Review the code, dictionary licenses and Actions workflow. Protect the main branch and require review of future workflow changes.
2. Confirm the Windows build succeeds and download its artifact. Compare the installer with the included SHA-256 using Get-FileHash. A checksum checks integrity only.
3. Test the beta in a dedicated Windows test environment. Check ON and OFF, word replacement, paste, focus changes, password exclusion, coding exclusions, tray, restart and uninstallation. Record OS, application versions and failures. Never test with real secrets.
4. If suitable, create a prerelease from the tested commit, label the installer unsigned and attach the matching checksum. Document known limitations. Do not claim Windows compatibility beyond test results.
5. Read https://signpath.org/terms and apply at https://signpath.org/apply.html using the public repository, release and privacy policy. Disclose AI-assisted development, the keyboard and mouse hooks, clipboard and per-user startup option. Approval is discretionary.
6. After approval, configure the provider's official GitHub integration with the assigned project and signing policy. Restrict signing to reviewed releases and trusted maintainers. Never store private keys or tokens in source control. Verify signatures for the launcher and installer before publishing any signed release. Update attribution only once signing has actually occurred.

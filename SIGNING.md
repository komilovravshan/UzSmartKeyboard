# Release checks for R8.0-dev

The distributed installer and launcher are unsigned. Their version fields identify the application. They do not establish a verified Windows publisher. Smart App Control may block the release. Keep Windows protections enabled.

Before sharing a signed production build, test clean install, upgrade, uninstallation, the desktop shortcut and restarting Windows on each advertised platform. Check both layout choices, fast typing, clipboard restoration, focused-field changes and the excluded fields with synthetic content. Test the Windows versions, browsers and Office versions independently.

Any public release using a signing provider needs a legitimate publisher approval and signing workflow. Review the build and its dependencies before signing any output. Sign the launcher and uninstaller before assembling the final installer, sign the installer, verify all signatures on Windows, then regenerate the checksums. Do not publish a signing-provider attribution before approval.

Unofficial dark mode for **StarDesk 2.0.1** (build 2.0.1.283) on Windows.

This is a fan-made mod. It is not made, endorsed or supported by StarDesk or NetEase. This however is being forwarded to them for hopeful consideration or inspiration.

Each build only works with the StarDesk version it was made for. Still on an older StarDesk? Use [the release for StarDesk 2.0.0.268](https://github.com/omegamalkior/StarDesk-Dark/releases/tag/stardesk-2.0.0.268) or [the release for StarDesk 1.6.0](https://github.com/omegamalkior/StarDesk-Dark/releases/tag/v1.0).

Two downloads:

### StarDesk-Dark-Easy-Patch.zip - for everyone (one-click)
1. Download it below and unzip it.
2. Double-click **Install StarDesk Dark** and choose **Yes**.
3. Pick Dark or AMOLED from **Start > StarDesk Dark Settings**.

To remove it, run **Uninstall StarDesk Dark**. Nothing inside StarDesk is changed on disk. Windows SmartScreen may warn because it is not code-signed.

### StarDesk-Dark-Developer-Patch.zip - for StarDesk's developers
The same Light / Dark / AMOLED theme as C++/Qt source, laid out as a pull request: 15 git patches (`git am patches/*.patch`), `PULL_REQUEST.md`, `integration-points.diff` and `Pull request.html`. Unchanged since the 2.0.0.268 release.

### What changed since the first StarDesk 2.0.1.283 release
- No more white flash when you open StarDesk: the first time its window appeared (for example from the tray after a sign-in start), Windows showed it white for a moment before StarDesk drew it. It now starts dark.
- Nothing else changed. If you already use the 2.0.1.283 release, run the installer from this one to get the fix.

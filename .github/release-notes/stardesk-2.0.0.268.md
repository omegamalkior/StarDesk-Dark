Unofficial dark mode for **StarDesk 2.0.0** (build 2.0.0.268) on Windows.

This is a fan-made mod. It is not made, endorsed or supported by StarDesk or NetEase. This however is being forwarded to them for hopeful consideration or inspiration.

Still on StarDesk 1.6.0? Use [the release for StarDesk 1.6.0](https://github.com/omegamalkior/StarDesk-Dark/releases/tag/v1.0) instead. Each build only works with the StarDesk version it was made for.

Two downloads:

### StarDesk-Dark-Easy-Patch.zip - for everyone (one-click)
1. Download it below and unzip it.
2. Double-click **Install StarDesk Dark** and choose **Yes**.
3. Pick Dark or AMOLED from **Start > StarDesk Dark Settings**.

To remove it, run **Uninstall StarDesk Dark**. Nothing inside StarDesk is changed on disk. Windows SmartScreen may warn because it is not code-signed.

### StarDesk-Dark-Developer-Patch.zip - for StarDesk's developers
The same Light / Dark / AMOLED theme as C++/Qt source, laid out as a pull request: 15 git patches (`git am patches/*.patch`), `PULL_REQUEST.md`, `integration-points.diff` and `Pull request.html`. Commit 15 updates the branch for the 2.0.0.268 client.

### What changed since the StarDesk 1.6.0 release
- Works with StarDesk 2.0.0.268, including its new colour token and icon greys.
- The screens that are new in 2.0 are dark: My Account (plan and membership cards), the Add devices panel, the remote terminal and its dialogs, and port forwarding.
- The window now dims behind terminal and port-forwarding dialogs instead of brightening.
- Toasts, the File Transfer path dropdown and the secondary-screen message box no longer show a lighter block inside their frame.
- The "Introducing StarDesk PRO" banner on the home page is dimmed in the dark themes.
- Starting dark at sign-in works again. Windows 11 was skipping the mod's startup entry, so the installer now adds a Task Scheduler logon task instead. The mod waits for StarDesk's own start and opens StarDesk in the tray like StarDesk does. Run the installer again to switch an existing install over.

### Source code
**Source code (zip)** below is the whole repository: the launcher source, the installer scripts and the developer source.

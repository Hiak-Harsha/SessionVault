# SessionVault

> Full-laptop workspace & application preservation system for Windows with emergency crash protection, battery monitoring, and zero-click startup recovery.

SessionVault solves the problem of lost terminals, folders, desktop applications, and AI conversations across shutdowns—without the burden of restoring unwanted clutter.

---

## Highlights

- **Entire Laptop Scope**: Detects and revives active File Explorer folders, running desktop apps (VS Code, Notion, Chrome, Spotify, etc.), command terminals, and Antigravity CLI conversations.
- **Selective Preservation**: Interactive checklist lets you pick only the sessions you care about. Temporary windows and scratchpads are discarded.
- **Battery & Crash Guard**: A lightweight background monitor detects unexpected power losses or low battery levels (<= 15%) and takes emergency safety snapshots.
- **Zero-Click Login Prompter**: Seamlessly prompts you upon Windows login if a checkpoint or crash was detected, allowing 1-click restoration.
- **Native Antigravity Integration**: Direct `agyr` shortcut resumes Antigravity AI conversations in under a second without re-reading transcripts.

---

## Quick Start & Installation

Run the PowerShell installer:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

This sets up:
1. Engine scripts in `~/.session_vault`
2. Command-line utilities in user `PATH` (`ssave`, `srestore`, `spin`, `agyr`, `svault`)
3. Desktop shortcuts (`Checkpoint Before Shutdown`, `Restore Saved Work`)
4. Windows Startup hook for automatic login recovery

---

## Daily Usage

### 1. Before Shutting Down / Restarting
Double-click **Checkpoint Before Shutdown** on your Desktop or run:
```powershell
ssave
```
Check only what you want to keep. You can also click **Save & Restart Laptop** or **Save & Shut Down** directly inside the dialog.

### 2. After Booting Back Up
The zero-click prompt will automatically welcome you upon login. Alternatively, double-click **Restore Saved Work** or run:
```powershell
srestore
```

### 3. Pinning Current Project While Working
```powershell
spin "Lenovo Touchpad Troubleshooting"
```

---

## Command Reference

| Command | Shortcut | Function |
| :--- | :--- | :--- |
| `save-session` | `ssave` | Checkpoint selected laptop work before shutdown |
| `restore-session` | `srestore` | Restore preserved applications, folders, and terminals |
| `pin-session [name]` | `spin` | Pin current folder and conversation into vault |
| `agy-resume` | `agyr` | Resume latest or selected Antigravity CLI session |
| `session-vault list` | `svault list` | View current sessions safeguarded in vault |
| `session-vault clear` | `svault clear` | Clear all stored sessions |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

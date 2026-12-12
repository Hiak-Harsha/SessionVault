#!/usr/bin/env python3
"""
SessionVault: Full-Laptop Workspace & Application Preservation System
Detects, filters, and restores across the entire laptop:
- Open File Explorer folders
- Active Desktop Applications (VS Code, Notion, Chrome, Spotify, ChatGPT, etc.)
- Working Terminals & Directories
- Antigravity AI Conversations
"""

import os
import sys
import glob
import json
import datetime
import subprocess

VAULT_DIR = os.path.expanduser('~/.session_vault')
VAULT_FILE = os.path.join(VAULT_DIR, 'vault.json')
AGY_BIN_DIR = os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'agy', 'bin')
AGY_EXE = os.path.join(AGY_BIN_DIR, 'agy.exe')
if not os.path.exists(AGY_EXE):
    AGY_EXE = 'agy'

def load_vault():
    if os.path.exists(VAULT_FILE):
        try:
            with open(VAULT_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {"folders": [], "apps": [], "terminals": [], "last_updated": ""}

def save_vault(data):
    os.makedirs(VAULT_DIR, exist_ok=True)
    data["last_updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tmp_path = VAULT_FILE + ".tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, VAULT_FILE)

def scan_explorer_folders():
    ps_script = """
    $explorer = New-Object -ComObject Shell.Application
    $windows = $explorer.Windows()
    $paths = @()
    foreach ($w in $windows) {
        if ($w.LocationURL) {
            $p = [System.Uri]::UnescapeDataString($w.LocationURL).Replace('file:///', '')
            $paths += $p.Replace('/', '\\')
        }
    }
    $paths | ConvertTo-Json
    """
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, errors='ignore')
    folders = []
    try:
        data = json.loads(res.stdout)
        if isinstance(data, str):
            folders = [data]
        elif isinstance(data, list):
            folders = data
    except Exception:
        pass
    # Clean paths
    valid_folders = []
    for f in set(folders):
        if os.path.isdir(f):
            valid_folders.append(f)
    return valid_folders

def is_real_user_app(name, path):
    name_l = name.lower()
    path_l = path.lower()
    
    if name_l in ('notepad.exe', 'mspaint.exe', 'calc.exe', 'snippingtool.exe'):
        return True
        
    if any(p in path_l for p in ['\\windows\\system32', '\\windows\\systemapps', 'driverstore', '\\udc\\', 'programdata', 'systemsettings', '\\packages\\microsoft.windows.client']):
        return False
        
    if any(k in name_l for k in ['updater', 'crashpad', 'sync.service', 'telemetry', 'helper', 'feedprovider', 'host', 'broker', 'cmd.exe', 'powershell.exe', 'openconsole.exe', 'python.exe', 'pythonw.exe']):
        return False
        
    if 'program files' in path_l or 'appdata' in path_l:
        return True
        
    return False

def get_friendly_app_name(name, path):
    nl = name.lower()
    if 'spotify' in nl: return 'Spotify'
    if 'whatsapp' in nl: return 'WhatsApp'
    if 'notion' in nl: return 'Notion'
    if 'chatgpt' in nl or 'codex' in nl: return 'ChatGPT'
    if 'chrome' in nl: return 'Google Chrome'
    if 'brave' in nl: return 'Brave Browser'
    if 'msedge' in nl: return 'Microsoft Edge'
    if 'code' in nl: return 'Visual Studio Code'
    if 'discord' in nl: return 'Discord'
    if 'slack' in nl: return 'Slack'
    if 'steam' in nl: return 'Steam'
    if 'vlc' in nl: return 'VLC Media Player'
    if 'notepad' in nl: return 'Notepad'
    return name.replace('.exe', '').capitalize()

def scan_user_apps():
    ignore_pattern = (
        r'^(svchost|csrss|lsass|conhost|dwm|taskhostw|RuntimeBroker|SearchHost|sihost|fontdrvhost|'
        r'services|smss|wininit|winlogon|spoolsv|audiodg|smartscreen|wlanext|ctfmon|SearchIndexer|'
        r'SecurityHealthService|SecurityHealthSystray|MoUsoCoreWorker|TiWorker|TrustedInstaller|'
        r'SystemSettings|WidgetBoard|WidgetService|StartMenuExperienceHost|ShellHost|CrossDevice.*|'
        r'msedgewebview2|lnv.*|ipf.*|Lenovo.*|UIHost|McAfee.*|TextInputHost|backgroundTaskHost|'
        r'PhoneExperienceHost|BatteryWidgetHost|OneDrive|ProtonDrive|unsecapp|crashpad_handler|'
        r'dllhost|FileCoAuth|ApplicationFrameHost|UserOOBEBroker|AppActions|MessagingPlugin|'
        r'CoreTelemetryPlugin|LSB|helper)\.exe$'
    )
    
    ps_script = f"""
    Get-CimInstance Win32_Process | Where-Object {{
        $_.ExecutablePath -and
        $_.SessionId -ne 0 -and
        $_.Name -notmatch '{ignore_pattern}'
    }} | Select-Object ProcessId, Name, ExecutablePath, CommandLine | ConvertTo-Json -Depth 2
    """
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, errors='ignore')
    apps = []
    try:
        data = json.loads(res.stdout)
        if isinstance(data, dict):
            data = [data]
        seen_names = set()
        for p in data:
            name = p.get('Name', '')
            path = p.get('ExecutablePath', '')
            cmd = p.get('CommandLine') or ''
            
            if is_real_user_app(name, path):
                fname = get_friendly_app_name(name, path)
                if fname not in seen_names:
                    seen_names.add(fname)
                    apps.append({
                        "name": fname,
                        "exe_name": name,
                        "exe_path": path,
                        "command_line": cmd
                    })
    except Exception:
        pass
    return apps

def scan_agy_and_terminals():
    brain_dir = os.path.expanduser('~/.gemini/antigravity-cli/brain')
    conv_files = glob.glob(os.path.expanduser('~/.gemini/antigravity-cli/conversations/*.db'))
    conv_files.sort(key=os.path.getmtime, reverse=True)
    
    items = []
    for f in conv_files[:5]:
        conv_id = os.path.basename(f).replace('.db', '')
        mtime = os.path.getmtime(f)
        dt = datetime.datetime.fromtimestamp(mtime)
        transcript_file = os.path.join(brain_dir, conv_id, '.system_generated', 'logs', 'transcript.jsonl')
        prompt_snippet = ""
        user_turns = 0
        
        if os.path.exists(transcript_file):
            try:
                with open(transcript_file, 'r', encoding='utf-8', errors='ignore') as tf:
                    for line in tf:
                        if not line.strip(): continue
                        try:
                            item = json.loads(line)
                            if item.get('type') == 'USER_INPUT':
                                user_turns += 1
                                if not prompt_snippet:
                                    c = item.get('content', '')
                                    if '<USER_REQUEST>' in c:
                                        c = c.split('<USER_REQUEST>')[1].split('</USER_REQUEST>')[0]
                                    prompt_snippet = ' '.join(c.strip().split())[:70]
                        except Exception: pass
            except Exception: pass
            
        if not prompt_snippet:
            prompt_snippet = "(Recent session)"
            
        items.append({
            "title": f"Antigravity: {prompt_snippet}",
            "directory": os.path.expanduser('~'),
            "type": "agy",
            "conversation_id": conv_id,
            "time": dt.strftime("%b %d %H:%M")
        })
    return items

def run_laptop_gui_checkpoint(folders, apps, terminals):
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox
    except ImportError:
        return None

    result = {"folders": [], "apps": [], "terminals": [], "action": "save"}
    root = tk.Tk()
    root.title("SessionVault - System Checkpoint Before Shutdown")
    root.geometry("720x620")
    root.configure(bg="#181825")
    
    style = ttk.Style()
    style.theme_use('clam')
    style.configure("TLabel", background="#181825", foreground="#cdd6f4", font=("Segoe UI", 10))
    style.configure("TCheckbutton", background="#181825", foreground="#cdd6f4", font=("Segoe UI", 10))

    header = tk.Label(
        root, 
        text="Laptop Session Checkpoint (Select Important Work)", 
        font=("Segoe UI", 14, "bold"), 
        bg="#181825", 
        fg="#89b4fa",
        pady=8
    )
    header.pack(fill="x")
    
    subtext = tk.Label(
        root,
        text="Check ONLY the items you want to restore upon restart. Unchecked items will be safely discarded.",
        font=("Segoe UI", 9),
        bg="#181825", 
        fg="#a6adc8"
    )
    subtext.pack(fill="x", padx=15, pady=(0, 10))

    # Canvas for scrollable list
    canvas = tk.Canvas(root, bg="#1e1e2e", highlightthickness=0)
    scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg="#1e1e2e", padx=15, pady=10)
    
    scroll_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=680)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="top", fill="both", expand=True, padx=15, pady=5)
    scrollbar.pack(side="right", fill="y")

    # 1. Folders Section
    f_vars = []
    if folders:
        lbl = tk.Label(scroll_frame, text="📁 OPEN FILE EXPLORER FOLDERS", font=("Segoe UI", 10, "bold"), bg="#1e1e2e", fg="#fab387", anchor="w")
        lbl.pack(fill="x", pady=(10, 4))
        for f in folders:
            v = tk.BooleanVar(value=True)
            f_vars.append((v, f))
            chk = ttk.Checkbutton(scroll_frame, text=f, variable=v)
            chk.pack(fill="x", padx=10, pady=2)

    # 2. Terminals & Antigravity
    t_vars = []
    if terminals:
        lbl = tk.Label(scroll_frame, text="💻 TERMINALS & ANTIGRAVITY SESSIONS", font=("Segoe UI", 10, "bold"), bg="#1e1e2e", fg="#a6e3a1", anchor="w")
        lbl.pack(fill="x", pady=(15, 4))
        for idx, t in enumerate(terminals):
            v = tk.BooleanVar(value=(idx == 0)) # Default check latest
            t_vars.append((v, t))
            chk = ttk.Checkbutton(scroll_frame, text=f"{t['title']} ({t['directory']})", variable=v)
            chk.pack(fill="x", padx=10, pady=2)

    # 3. Applications
    a_vars = []
    if apps:
        lbl = tk.Label(scroll_frame, text="🚀 ACTIVE DESKTOP APPLICATIONS", font=("Segoe UI", 10, "bold"), bg="#1e1e2e", fg="#89dceb", anchor="w")
        lbl.pack(fill="x", pady=(15, 4))
        for a in apps:
            # Default check work apps
            is_work = any(k in a['name'].lower() for k in ['code', 'notion', 'chatgpt', 'chrome', 'brave', 'notepad'])
            v = tk.BooleanVar(value=is_work)
            a_vars.append((v, a))
            chk = ttk.Checkbutton(scroll_frame, text=f"{a['name']}", variable=v)
            chk.pack(fill="x", padx=10, pady=2)

    def do_save(action_type):
        result["folders"] = [f for v, f in f_vars if v.get()]
        result["terminals"] = [t for v, t in t_vars if v.get()]
        result["apps"] = [a for v, a in a_vars if v.get()]
        result["action"] = action_type
        root.destroy()

    btn_frame = tk.Frame(root, bg="#181825", pady=12)
    btn_frame.pack(fill="x", padx=15)

    btn_save = tk.Button(btn_frame, text="Save Selected Work", bg="#a6e3a1", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=12, pady=5, relief="flat", command=lambda: do_save("save"))
    btn_save.pack(side="left", padx=4)

    btn_restart = tk.Button(btn_frame, text="Save & Restart Laptop", bg="#f9e2af", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=12, pady=5, relief="flat", command=lambda: do_save("restart"))
    btn_restart.pack(side="left", padx=4)

    btn_shutdown = tk.Button(btn_frame, text="Save & Shut Down", bg="#f38ba8", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=12, pady=5, relief="flat", command=lambda: do_save("shutdown"))
    btn_shutdown.pack(side="left", padx=4)

    btn_cancel = tk.Button(btn_frame, text="Cancel", bg="#45475a", fg="#cdd6f4", font=("Segoe UI", 9), padx=10, pady=5, relief="flat", command=root.destroy)
    btn_cancel.pack(side="right", padx=4)

    root.mainloop()
    return result

def run_laptop_gui_restore(vault_data):
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        return None

    selected = {"folders": [], "apps": [], "terminals": []}
    root = tk.Tk()
    root.title("SessionVault - Restore Saved Work")
    root.geometry("680x520")
    root.configure(bg="#181825")

    header = tk.Label(root, text="Restore Saved Laptop Workspaces", font=("Segoe UI", 14, "bold"), bg="#181825", fg="#a6e3a1", pady=8)
    header.pack(fill="x")

    canvas = tk.Canvas(root, bg="#1e1e2e", highlightthickness=0)
    scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg="#1e1e2e", padx=15, pady=10)
    scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=640)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="top", fill="both", expand=True, padx=15, pady=5)
    scrollbar.pack(side="right", fill="y")

    f_vars = []
    for f in vault_data.get("folders", []):
        v = tk.BooleanVar(value=True)
        f_vars.append((v, f))
        ttk.Checkbutton(scroll_frame, text=f"📁 {f}", variable=v).pack(fill="x", pady=2)

    t_vars = []
    for t in vault_data.get("terminals", []):
        v = tk.BooleanVar(value=True)
        t_vars.append((v, t))
        ttk.Checkbutton(scroll_frame, text=f"💻 {t['title']} ({t['directory']})", variable=v).pack(fill="x", pady=2)

    a_vars = []
    for a in vault_data.get("apps", []):
        v = tk.BooleanVar(value=True)
        a_vars.append((v, a))
        ttk.Checkbutton(scroll_frame, text=f"🚀 {a['name']}", variable=v).pack(fill="x", pady=2)

    def do_restore():
        selected["folders"] = [f for v, f in f_vars if v.get()]
        selected["terminals"] = [t for v, t in t_vars if v.get()]
        selected["apps"] = [a for v, a in a_vars if v.get()]
        root.destroy()

    btn_frame = tk.Frame(root, bg="#181825", pady=12)
    btn_frame.pack(fill="x", padx=15)
    tk.Button(btn_frame, text="Restore Selected Work", bg="#a6e3a1", fg="#11111b", font=("Segoe UI", 10, "bold"), padx=15, pady=5, relief="flat", command=do_restore).pack(side="left")
    tk.Button(btn_frame, text="Cancel", bg="#45475a", fg="#cdd6f4", font=("Segoe UI", 10), padx=12, pady=5, relief="flat", command=root.destroy).pack(side="right")

    root.mainloop()
    return selected

def save_system_checkpoint(use_gui=True):
    folders = scan_explorer_folders()
    apps = scan_user_apps()
    terminals = scan_agy_and_terminals()

    print(f"\n[SessionVault] Scanning system-wide active work...")
    print(f"  • {len(folders)} File Explorer folder(s)")
    print(f"  • {len(apps)} Desktop application(s)")
    print(f"  • {len(terminals)} Terminal / AI session(s)\n")

    res = None
    if use_gui:
        res = run_laptop_gui_checkpoint(folders, apps, terminals)

    if not res:
        # CLI Fallback
        print("="*65)
        print("   SYSTEM CHECKPOINT: SELECT SESSIONS TO PRESERVE")
        print("="*65)
        
        all_items = []
        for f in folders: all_items.append(("folder", f"Folder: {f}", f))
        for t in terminals: all_items.append(("terminal", t['title'], t))
        for a in apps: all_items.append(("app", f"App: {a['name']}", a))
        
        for idx, (itype, title, item) in enumerate(all_items, 1):
            print(f" [{idx}] {title}")
            
        print("\n" + "-"*65)
        choice = input("Enter numbers to keep (e.g. 1,2,5 or Enter=All, q=Quit): ").strip()
        if choice.lower() in ('q', 'quit'): return
        
        if choice == '' or choice.lower() == 'all':
            sel_indices = list(range(len(all_items)))
        else:
            try:
                sel_indices = [int(x.strip()) - 1 for x in choice.split(',') if x.strip().isdigit()]
            except: sel_indices = []
            
        res = {"folders": [], "apps": [], "terminals": [], "action": "save"}
        for i in sel_indices:
            if 0 <= i < len(all_items):
                itype, _, obj = all_items[i]
                if itype == "folder": res["folders"].append(obj)
                elif itype == "terminal": res["terminals"].append(obj)
                elif itype == "app": res["apps"].append(obj)

    vault_data = {
        "folders": res.get("folders", []),
        "apps": res.get("apps", []),
        "terminals": res.get("terminals", []),
        "sessions": res.get("terminals", []) # backwards compat
    }
    save_vault(vault_data)

    try:
        from session_guard import mark_clean_exit
        mark_clean_exit()
    except Exception:
        pass

    print(f"\n[SessionVault] Checkpoint saved successfully!")
    print(f"  • Preserved Folders: {len(vault_data['folders'])}")
    print(f"  • Preserved Apps:    {len(vault_data['apps'])}")
    print(f"  • Preserved Terminals/AI: {len(vault_data['terminals'])}")
    print("All unselected temporary items safely discarded.")

    action = res.get("action", "save")
    if action == "restart":
        print("\n[SessionVault] Initiating Windows Restart in 5 seconds...")
        subprocess.run(["shutdown", "/r", "/t", "5"])
    elif action == "shutdown":
        print("\n[SessionVault] Initiating Windows Shutdown in 5 seconds...")
        subprocess.run(["shutdown", "/s", "/t", "5"])

def restore_system_checkpoint(use_gui=True):
    vault = load_vault()
    folders = vault.get("folders", [])
    apps = vault.get("apps", [])
    terminals = vault.get("terminals", vault.get("sessions", []))

    total = len(folders) + len(apps) + len(terminals)
    if total == 0:
        print("[SessionVault] No saved sessions in vault.")
        return

    res = None
    if use_gui:
        res = run_laptop_gui_restore(vault)

    if not res:
        # CLI fallback
        res = {"folders": folders, "apps": apps, "terminals": terminals}

    # 1. Restore Folders
    for f in res.get("folders", []):
        if os.path.exists(f):
            print(f" -> Opening Folder: {f}")
            try:
                os.startfile(f)
            except Exception as e:
                print(f"    Error opening {f}: {e}")

    # 2. Restore Apps
    for a in res.get("apps", []):
        path = a.get("exe_path", "")
        name = a.get("name", "App")
        if path and os.path.exists(path):
            print(f" -> Launching App: {name}")
            try:
                subprocess.Popen([path])
            except Exception as e:
                try:
                    os.startfile(path)
                except Exception:
                    print(f"    Error launching {name}: {e}")

    # 3. Restore Terminals in Windows Terminal
    terms = res.get("terminals", [])
    if terms:
        print(f" -> Restoring {len(terms)} Terminal / AI tab(s)...")
        tab_cmds = []
        for s in terms:
            directory = s.get("directory", os.path.expanduser('~'))
            convo_id = s.get("conversation_id", "")
            if convo_id:
                inner_cmd = f"agy --conversation {convo_id}"
            else:
                inner_cmd = "Write-Host 'Restored Session' -ForegroundColor Cyan"
            tab_spec = f'-d "{directory}" powershell -NoExit -Command "{inner_cmd}"'
            tab_cmds.append(tab_spec)
            
        full_cmd = f'wt.exe {tab_cmds[0]}'
        for tc in tab_cmds[1:]:
            full_cmd += f' ; new-tab {tc}'
            
        try:
            subprocess.Popen(full_cmd, shell=True)
        except Exception:
            for s in terms:
                subprocess.run([AGY_EXE, "--conversation", s.get("conversation_id", "")])

    print("\n[SessionVault] Laptop restore complete!")

def main():
    args = sys.argv[1:]
    use_gui = '--cli' not in args

    if not args or args[0] in ('restore', 'r'):
        restore_system_checkpoint(use_gui=use_gui)
    elif args[0] in ('save', 'checkpoint', 's'):
        save_system_checkpoint(use_gui=use_gui)
    elif args[0] in ('list', 'ls'):
        vault = load_vault()
        print("\n=== CURRENT VAULT INVENTORY ===")
        print(f"Folders:   {len(vault.get('folders', []))}")
        for f in vault.get('folders', []): print(f"  📁 {f}")
        print(f"Apps:      {len(vault.get('apps', []))}")
        for a in vault.get('apps', []): print(f"  🚀 {a['name']}")
        print(f"Terminals: {len(vault.get('terminals', []))}")
        for t in vault.get('terminals', []): print(f"  💻 {t['title']}")
        print("===============================\n")
    elif args[0] in ('clear', 'clean'):
        save_vault({"folders": [], "apps": [], "terminals": [], "sessions": []})
        print("[SessionVault] Vault cleared.")
    else:
        print("Usage:")
        print("  save-session [--cli]    : Scan and save laptop state before shutdown")
        print("  restore-session [--cli] : Restore saved folders, apps, and terminals")
        print("  svault list             : View current vault inventory")
        print("  svault clear            : Clear vault")

if __name__ == '__main__':
    main()

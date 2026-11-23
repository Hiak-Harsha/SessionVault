#!/usr/bin/env python3
"""
SessionVault Startup: Zero-Click Login Prompter
Automatically welcomes you upon Windows login if saved or crashed sessions exist.
"""

import os
import sys
import json
import datetime
import subprocess

VAULT_DIR = os.path.expanduser('~/.session_vault')
VAULT_FILE = os.path.join(VAULT_DIR, 'vault.json')
GUARD_FILE = os.path.join(VAULT_DIR, 'guard_state.json')

def load_json(filepath):
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def show_login_prompt(is_crash, timestamp, details_str, on_restore_all, on_review, on_dismiss):
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        return

    root = tk.Tk()
    root.title("SessionVault - Session Recovery")
    root.geometry("520x280")
    root.configure(bg="#181825")
    root.attributes('-topmost', True) # Bring to front on login

    title_text = "⚠️ Unexpected Shutdown Detected" if is_crash else "✨ Restore Previous Work Session?"
    title_color = "#f38ba8" if is_crash else "#a6e3a1"

    tk.Label(
        root, 
        text=title_text, 
        font=("Segoe UI", 13, "bold"), 
        bg="#181825", 
        fg=title_color, 
        pady=10
    ).pack(fill="x")

    if is_crash:
        body = f"Your laptop shut down while you had active work open.\nLast safety snapshot: {timestamp}\n\n{details_str}\nWould you like to review and restore your work?"
    else:
        body = f"You have a saved workspace checkpoint ready to resume.\nSaved at: {timestamp}\n\n{details_str}\nWould you like to restore your work now?"

    tk.Label(
        root, 
        text=body, 
        font=("Segoe UI", 10), 
        bg="#181825", 
        fg="#cdd6f4", 
        justify="center",
        wraplength=480
    ).pack(fill="x", padx=15, pady=5)

    btn_frame = tk.Frame(root, bg="#181825", pady=15)
    btn_frame.pack(fill="x", padx=20)

    def do_action(action_fn):
        root.destroy()
        if action_fn:
            action_fn()

    if not is_crash:
        btn_all = tk.Button(
            btn_frame, 
            text="Restore All (1-Click)", 
            bg="#a6e3a1", 
            fg="#11111b", 
            font=("Segoe UI", 10, "bold"), 
            padx=12, pady=6, relief="flat",
            command=lambda: do_action(on_restore_all)
        )
        btn_all.pack(side="left", padx=5)

    btn_review = tk.Button(
        btn_frame, 
        text="Review & Select Items" if is_crash else "Select Specific Items", 
        bg="#89b4fa", 
        fg="#11111b", 
        font=("Segoe UI", 10, "bold"), 
        padx=12, pady=6, relief="flat",
        command=lambda: do_action(on_review)
    )
    btn_review.pack(side="left", padx=5)

    btn_dismiss = tk.Button(
        btn_frame, 
        text="Dismiss / Not Now", 
        bg="#45475a", 
        fg="#cdd6f4", 
        font=("Segoe UI", 10), 
        padx=12, pady=6, relief="flat",
        command=lambda: do_action(on_dismiss)
    )
    btn_dismiss.pack(side="right", padx=5)

    root.mainloop()

def main():
    vault = load_json(VAULT_FILE)
    guard = load_json(GUARD_FILE)

    v_folders = vault.get("folders", [])
    v_apps = vault.get("apps", [])
    v_terms = vault.get("terminals", vault.get("sessions", []))
    total_vault = len(v_folders) + len(v_apps) + len(v_terms)

    clean_exit = guard.get("clean_exit", True)
    snap = guard.get("active_snapshot", {})
    snap_folders = snap.get("folders", [])
    snap_apps = snap.get("apps", [])
    snap_terms = snap.get("terminals", [])
    total_snap = len(snap_folders) + len(snap_apps) + len(snap_terms)

    # Launch background guard daemon for the current session if not already running
    pythonw_exe = sys.executable.replace("python.exe", "pythonw.exe")
    guard_script = os.path.join(VAULT_DIR, "session_guard.py")
    subprocess.Popen([pythonw_exe, guard_script, "--daemon"], creationflags=0x08000000) # CREATE_NO_WINDOW

    # Scenario 1: Manual Checkpoint Waiting in Vault
    if total_vault > 0:
        ts = vault.get("last_updated", "Recent")
        details = f"Includes: {len(v_folders)} Folder(s), {len(v_apps)} Application(s), {len(v_terms)} Terminal / AI Tab(s)"
        
        def restore_all():
            subprocess.run([sys.executable, os.path.join(VAULT_DIR, "session_vault.py"), "restore", "--cli"])
            
        def review_select():
            subprocess.run([sys.executable, os.path.join(VAULT_DIR, "session_vault.py"), "restore"])

        def dismiss():
            pass

        show_login_prompt(False, ts, details, restore_all, review_select, dismiss)
        return

    # Scenario 2: Unexpected Shutdown Detected
    if not clean_exit and total_snap > 0:
        ts = snap.get("captured_at", guard.get("last_heartbeat", "Recent"))
        bat = guard.get("battery_info", {})
        bat_str = f" (Battery was at {bat.get('percent')}%)" if bat.get('percent') else ""
        details = f"Active Work: {len(snap_folders)} Folder(s), {len(snap_apps)} Application(s), {len(snap_terms)} Terminal / AI Tab(s){bat_str}"

        def review_crash_restore():
            # Populate vault temporarily with crash snapshot so user can use the checklist selector
            temp_vault = {
                "folders": snap_folders,
                "apps": snap_apps,
                "terminals": snap_terms,
                "sessions": snap_terms,
                "last_updated": ts
            }
            with open(VAULT_FILE, 'w', encoding='utf-8') as f:
                json.dump(temp_vault, f, indent=2)
            # Mark clean so we don't prompt again
            guard["clean_exit"] = True
            with open(GUARD_FILE, 'w', encoding='utf-8') as f:
                json.dump(guard, f, indent=2)
            # Open interactive selector
            subprocess.run([sys.executable, os.path.join(VAULT_DIR, "session_vault.py"), "restore"])

        def dismiss_crash():
            guard["clean_exit"] = True
            with open(GUARD_FILE, 'w', encoding='utf-8') as f:
                json.dump(guard, f, indent=2)

        show_login_prompt(True, ts, details, None, review_crash_restore, dismiss_crash)
        return

    # Scenario 3: Clean exit and empty vault -> exit silently
    print("[SessionVault Startup] System state clean. No saved sessions pending.")

if __name__ == '__main__':
    main()

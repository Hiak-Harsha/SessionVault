#!/usr/bin/env python3
"""
SessionVault Guard: Crash Protection & Battery Failure Watcher
Monitors active laptop state, battery levels, and unexpected shutdowns.
"""

import os
import sys
import json
import time
import ctypes
import datetime
import subprocess

VAULT_DIR = os.path.expanduser('~/.session_vault')
GUARD_FILE = os.path.join(VAULT_DIR, 'guard_state.json')

# Import scanner functions from session_vault.py
sys.path.insert(0, VAULT_DIR)
try:
    from session_vault import scan_explorer_folders, scan_user_apps, scan_agy_and_terminals
except ImportError:
    # Fallbacks if imported directly
    def scan_explorer_folders(): return []
    def scan_user_apps(): return []
    def scan_agy_and_terminals(): return []

class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ('ACLineStatus', ctypes.c_byte),
        ('BatteryFlag', ctypes.c_byte),
        ('BatteryLifePercent', ctypes.c_byte),
        ('Reserved1', ctypes.c_byte),
        ('BatteryLifeTime', ctypes.c_ulong),
        ('BatteryFullLifeTime', ctypes.c_ulong),
    ]

def get_battery_status():
    status = SYSTEM_POWER_STATUS()
    try:
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status))
        return {
            "percent": status.BatteryLifePercent,
            "plugged_in": (status.ACLineStatus == 1),
            "flag": status.BatteryFlag
        }
    except Exception:
        return {"percent": 100, "plugged_in": True, "flag": 0}

def load_guard_state():
    if os.path.exists(GUARD_FILE):
        try:
            with open(GUARD_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "last_heartbeat": "",
        "clean_exit": True,
        "battery_info": {},
        "active_snapshot": {"folders": [], "apps": [], "terminals": []}
    }

def save_guard_state(state):
    os.makedirs(VAULT_DIR, exist_ok=True)
    tmp_path = GUARD_FILE + ".tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2)
    os.replace(tmp_path, GUARD_FILE)

def take_snapshot(is_emergency=False):
    battery = get_battery_status()
    folders = scan_explorer_folders()
    apps = scan_user_apps()
    terminals = scan_agy_and_terminals()
    
    # Only record if there's actual activity
    total_active = len(folders) + len(apps) + len(terminals)
    
    state = load_guard_state()
    state["last_heartbeat"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    state["clean_exit"] = False # Running state is uncheckpointed until clean shutdown
    state["battery_info"] = battery
    state["is_emergency"] = is_emergency
    
    if total_active > 0:
        state["active_snapshot"] = {
            "folders": folders,
            "apps": apps,
            "terminals": terminals,
            "captured_at": state["last_heartbeat"]
        }
        
    save_guard_state(state)
    return state

def mark_clean_exit():
    state = load_guard_state()
    state["clean_exit"] = True
    state["last_heartbeat"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_guard_state(state)

def run_guard_daemon(interval_seconds=300):
    """Runs continuous background monitor checking battery & taking rolling snapshots."""
    print(f"[SessionVault Guard] Active monitoring started (Interval: {interval_seconds}s)...")
    last_low_battery_warn = False
    
    while True:
        try:
            battery = get_battery_status()
            
            # Emergency trigger: Unplugged and battery < 15%
            is_emergency = False
            if not battery["plugged_in"] and battery["percent"] <= 15:
                if not last_low_battery_warn:
                    print(f"[SessionVault Guard] CRITICAL: Low battery ({battery['percent']}%) detected! Saving emergency snapshot...")
                    is_emergency = True
                    last_low_battery_warn = True
            else:
                last_low_battery_warn = False
                
            take_snapshot(is_emergency=is_emergency)
        except Exception as e:
            print(f"[SessionVault Guard] Snapshot error: {e}")
            
        time.sleep(interval_seconds)

if __name__ == '__main__':
    args = sys.argv[1:]
    if '--daemon' in args:
        run_guard_daemon(interval_seconds=300) # Every 5 minutes
    elif '--clean' in args:
        mark_clean_exit()
        print("[SessionVault Guard] Marked clean exit.")
    else:
        # Default: take single snapshot
        s = take_snapshot()
        print(f"[SessionVault Guard] Snapshot taken at {s['last_heartbeat']}.")
        print(f"  Battery: {s['battery_info']['percent']}% (Plugged: {s['battery_info']['plugged_in']})")
        print(f"  Folders: {len(s['active_snapshot']['folders'])} | Apps: {len(s['active_snapshot']['apps'])} | Terminals: {len(s['active_snapshot']['terminals'])}")

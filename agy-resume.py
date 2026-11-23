#!/usr/bin/env python3
"""
agy-resume: Fast Antigravity Conversation Resumer & Selector
Enables seamless continuation of previous agy conversations across reboots.
"""

import os
import sys
import glob
import json
import datetime
import subprocess

def get_conversations(limit=10):
    brain_dir = os.path.expanduser('~/.gemini/antigravity-cli/brain')
    conv_files = glob.glob(os.path.expanduser('~/.gemini/antigravity-cli/conversations/*.db'))
    conv_files.sort(key=os.path.getmtime, reverse=True)
    
    results = []
    for f in conv_files:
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
                        if not line.strip():
                            continue
                        try:
                            item = json.loads(line)
                            if item.get('type') == 'USER_INPUT':
                                user_turns += 1
                                if not prompt_snippet:
                                    c = item.get('content', '')
                                    if '<USER_REQUEST>' in c:
                                        c = c.split('<USER_REQUEST>')[1].split('</USER_REQUEST>')[0]
                                    prompt_snippet = ' '.join(c.strip().split())[:80]
                        except Exception:
                            pass
            except Exception:
                pass
        
        if not prompt_snippet:
            prompt_snippet = "(Empty or initialized session)"
            
        results.append({
            'id': conv_id,
            'time': dt,
            'snippet': prompt_snippet,
            'turns': user_turns
        })
        if len(results) >= limit:
            break
            
    return results

def launch_agy(args):
    agy_exe = os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'agy', 'bin', 'agy.exe')
    if not os.path.exists(agy_exe):
        agy_exe = 'agy'
    cmd = [agy_exe] + args
    print(f"\n[agy-resume] Launching: {' '.join(cmd)}\n")
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        pass

def main():
    args = sys.argv[1:]
    
    # Direct continue shortcut: agy-resume -c or agyr -c
    if '-c' in args or '--continue' in args:
        launch_agy(['--continue'])
        return
        
    # Keyword search: agy-resume -f <keyword>
    if len(args) >= 2 and args[0] in ('-f', '--find', '-s', '--search'):
        query = args[1].lower()
        convs = get_conversations(25)
        matched = [c for c in convs if query in c['snippet'].lower() or query in c['id'].lower()]
        if not matched:
            print(f"[agy-resume] No conversation found matching '{query}'.")
            return
        c = matched[0]
        print(f"[agy-resume] Found matching conversation: {c['id'][:8]}... | {c['snippet']}")
        launch_agy(['--conversation', c['id']])
        return

    # List / Interactive selection mode
    convs = get_conversations(7)
    if not convs:
        print("[agy-resume] No previous conversations found. Starting new session...")
        launch_agy([])
        return
        
    print("\n" + "="*65)
    print("   ANTIGRAVITY CONVERSATION RESUMER (agy-resume)")
    print("="*65)
    for idx, c in enumerate(convs, 1):
        time_str = c['time'].strftime('%b %d %H:%M')
        default_tag = " [LATEST - Press ENTER]" if idx == 1 else ""
        print(f"\n [{idx}]{default_tag} {time_str} ({c['turns']} turns) - ID: {c['id'][:8]}...")
        print(f"     \"{c['snippet']}\"")
        
    print("\n" + "-"*65)
    choice = input(" Select conversation to resume [1-7] (Enter=1, n=new, q=quit): ").strip().lower()
    
    if choice in ('q', 'quit', 'exit'):
        return
    elif choice in ('n', 'new'):
        launch_agy([])
        return
    elif choice == '' or choice == '1':
        # Default: continue latest
        launch_agy(['--continue'])
    else:
        try:
            sel_idx = int(choice)
            if 1 <= sel_idx <= len(convs):
                target_id = convs[sel_idx - 1]['id']
                launch_agy(['--conversation', target_id])
            else:
                print("Invalid number. Resuming latest...")
                launch_agy(['--continue'])
        except ValueError:
            print("Invalid input. Resuming latest...")
            launch_agy(['--continue'])

if __name__ == '__main__':
    main()

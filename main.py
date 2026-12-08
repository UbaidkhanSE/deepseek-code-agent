import os
import queue
import runpy
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, scrolledtext

# Used by the .exe to test the generated code
if "--run-tests" in sys.argv:
    import pytest
    if sys.stdout is None:
        sys.stdout = sys.stderr = open("test_report.txt", "w")
    sys.path.insert(0, os.getcwd())
    sys.exit(pytest.main(["-q", "-p", "no:cacheprovider"]))

# Used by the .exe to play the generated game
if "--play" in sys.argv:
    folder = sys.argv[-1]
    os.chdir(folder)
    sys.path.insert(0, folder)
    runpy.run_path(os.path.join(folder, "main.py"), run_name="__main__")
    sys.exit()

from agent.core import run_agent

root = tk.Tk()
root.title("DeepSeek Code Agent")
root.geometry("750x550")
root.columnconfigure(1, weight=1)
root.rowconfigure(5, weight=1)

key, doc, view, out = (tk.StringVar() for _ in range(4))
messages = queue.Queue()


def pick_file(var):
    var.set(filedialog.askopenfilename(
        filetypes=[("Markdown", "*.md")]) or var.get())


def pick_folder():
    out.set(filedialog.askdirectory() or out.get())


rows = [("DeepSeek API key", key, None),
        ("Architecture document", doc, lambda: pick_file(doc)),
        ("Architecture views", view, lambda: pick_file(view)),
        ("Output folder", out, pick_folder)]

for i, (label, var, browse) in enumerate(rows):
    tk.Label(root, text=label).grid(row=i, column=0, sticky="w",
                                    padx=8, pady=4)
    tk.Entry(root, textvariable=var, show="*" if i == 0 else "").grid(
        row=i, column=1, sticky="ew", pady=4)
    if browse:
        tk.Button(root, text="Browse", command=browse).grid(
            row=i, column=2, padx=8)


def work(args):
    try:
        run_agent(*args, log=messages.put)
    except Exception as e:
        messages.put(f"Error: {e}")
    messages.put(None)


def start():
    files = [doc.get(), view.get()]
    if not (key.get().strip() and all(files) and out.get()):
        log_box.insert("end", "Please fill in all four fields.\n")
        return
    start_button.config(state="disabled")
    args = (key.get().strip(), files, out.get())
    threading.Thread(target=work, args=(args,), daemon=True).start()


def play():
    folder = os.path.abspath(out.get())
    if not os.path.isfile(os.path.join(folder, "main.py")):
        log_box.insert("end", "No game found. Click Start first.\n")
        return
    cmd = [sys.executable]
    if not getattr(sys, "frozen", False):
        cmd.append(os.path.abspath(__file__))
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen(cmd + ["--play", folder], env=env)


buttons = tk.Frame(root)
buttons.grid(row=4, column=1, pady=8)
start_button = tk.Button(buttons, text="Start", command=start, width=16)
start_button.pack(side="left", padx=5)
tk.Button(buttons, text="Play Game", command=play, width=16).pack(
    side="left", padx=5)

log_box = scrolledtext.ScrolledText(root)
log_box.grid(row=5, column=0, columnspan=3, sticky="nsew", padx=8, pady=8)


def show_messages():
    while not messages.empty():
        text = messages.get()
        if text is None:
            start_button.config(state="normal")
        else:
            log_box.insert("end", f"{text}\n")
            log_box.see("end")
    root.after(200, show_messages)


show_messages()
root.mainloop()
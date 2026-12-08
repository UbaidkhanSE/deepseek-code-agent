import json
import os
import subprocess
import sys
from pathlib import Path
from openai import OpenAI


def to_json(files):
    """Split each document into {heading, text} sections."""
    docs = []
    for f in files:
        sections, fence = [{"heading": "", "text": ""}], False
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            if line.startswith("```"):
                fence = not fence
            if line.startswith("#") and not fence:
                sections.append({"heading": line.lstrip("# "), "text": ""})
            else:
                sections[-1]["text"] += line + "\n"
        docs.append({"file": Path(f).name, "sections": sections})
    return json.dumps(docs, ensure_ascii=False)


def tool(name, *args):
    return {"type": "function", "function": {"name": name, "parameters": {
        "type": "object", "required": list(args),
        "properties": {a: {"type": "string"} for a in args}}}}


TOOLS = [tool("write_file", "path", "content"),
         tool("read_file", "path"),
         tool("run_tests")]


def run_agent(api_key, files, out_dir, log=print):
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    def safe(name):
        path = (out / name).resolve()
        if not path.is_relative_to(out):
            raise ValueError("Path is outside the output folder")
        return path

    def write_file(path, content):
        target = safe(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"saved {path}"

    def read_file(path):
        return safe(path).read_text(encoding="utf-8")

    def run_tests():
        env = {k: v for k, v in os.environ.items() if k != "DEEPSEEK_API_KEY"}
        report = out / "test_report.txt"
        if getattr(sys, "frozen", False):   # running as .exe
            cmd = [sys.executable, "--run-tests"]
        else:
            cmd = [sys.executable, "-m", "pytest", "-q"]
        with report.open("w", encoding="utf-8") as f:
            r = subprocess.run(cmd, cwd=out, env=env, stdout=f,
                               stderr=subprocess.STDOUT, timeout=120)
        text = report.read_text(encoding="utf-8", errors="replace")
        return f"exit code {r.returncode}\n{text[-6000:]}"

    funcs = {"write_file": write_file, "read_file": read_file,
             "run_tests": run_tests}

    spec = to_json(files)
    write_file("input_spec.json", spec)
    task = f"""You are a code agent. Build a Python Tkinter DESKTOP game
from the spec, using your tools. Standard library only (pytest for tests).
Include main.py (starts the game), requirements.txt, README.md, tests,
The admin screen must add, edit and delete questions and save them.
Include at least 10 questions with plus, minus, multiply and divide.
Support mixed numbers. Answer options must have different values.
Use a clean modern design that resizes well, with no cut-off buttons.
Keep files short, run the tests and fix errors.
When tests pass, reply with a short summary.

SPEC (JSON):
{spec}"""

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    messages = [{"role": "user", "content": task}]
    total = 0.0

    for step in range(1, 31):
        log(f"Step {step}: waiting for DeepSeek...")
        r = client.chat.completions.create(
            model="deepseek-v4-pro", messages=messages, tools=TOOLS,
            max_tokens=16000,
            extra_body={"thinking": {"type": "disabled"}})
        u = r.usage
        total += (u.prompt_tokens * 1.32 + u.completion_tokens * 3.96) / 1e6
        choice = r.choices[0]
        log(f"  reply: {choice.finish_reason} | total ${total:.4f}")

        if choice.finish_reason == "length":
            log("Stopped: reply was cut off")
            break
        messages.append(choice.message.model_dump(exclude_none=True))
        if not choice.message.tool_calls:
            log(choice.message.content)
            break

        for call in choice.message.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
                result = funcs[call.function.name](**args)
            except Exception as e:
                result = f"Error: {e}"
            log(f"  {call.function.name}: {result.splitlines()[0]}")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": result})
        if total > 0.60:
            log("Stopped: cost limit")
            break

    log(f"Total estimated cost: ${total:.4f}")
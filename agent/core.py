import json
import os
import subprocess
import sys
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"],
                base_url="https://api.deepseek.com")
OUT = Path("output/game2").resolve()
OUT.mkdir(parents=True, exist_ok=True)


def safe(name):
    path = (OUT / name).resolve()
    if not path.is_relative_to(OUT):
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
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=OUT,
                       capture_output=True, text=True, timeout=120)
    return f"exit code {r.returncode}\n{r.stdout[-5000:]}{r.stderr[-2000:]}"


def tool(name, *args):
    return {"type": "function", "function": {"name": name, "parameters": {
        "type": "object", "required": list(args),
        "properties": {a: {"type": "string"} for a in args}}}}


TOOLS = [tool("write_file", "path", "content"),
         tool("read_file", "path"),
         tool("run_tests")]
FUNCS = {"write_file": write_file, "read_file": read_file,
         "run_tests": run_tests}

spec = "\n\n".join(Path(p).read_text(encoding="utf-8") for p in [
    "docs/Architecture_Documentation.md",
    "docs/Architecture_View.md"])

task = f"""You are a code agent. Build a Python Tkinter DESKTOP game from
the spec, using your tools. Standard library only (pytest for tests).
Include requirements.txt, README.md, tests, score view, help and admin.
Support mixed numbers. Answer options must have different values.
Use a clean modern design that resizes well, with scrolling where needed
and no cut-off buttons. Write one file per step, keep files short,
run the tests and fix errors. When tests pass, reply with a short summary.

SPEC:
{spec}"""

messages = [{"role": "user", "content": task}]
total = 0.0

for step in range(1, 31):
    print(f"Step {step}: waiting for DeepSeek...", flush=True)
    r = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=messages,
        tools=TOOLS,
        max_tokens=16000,
        extra_body={"thinking": {"type": "disabled"}})

    u = r.usage
    total += (u.prompt_tokens * 1.32 + u.completion_tokens * 3.96) / 1e6
    choice = r.choices[0]
    msg = choice.message
    print(f"  reply: {choice.finish_reason} | total ${total:.4f}")

    if choice.finish_reason == "length":
        print("Stopped: reply was too long and got cut off")
        break

    messages.append(msg.model_dump(exclude_none=True))
    if not msg.tool_calls:
        print(msg.content)
        break

    for call in msg.tool_calls:
        try:
            args = json.loads(call.function.arguments or "{}")
            result = FUNCS[call.function.name](**args)
        except Exception as e:
            result = f"Error: {e}"
        print(f"  {call.function.name}: {result.splitlines()[0]}")
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": result})

    if total > 0.60:
        print("Stopped: cost limit")
        break

print(f"Total estimated cost: ${total:.4f}")
import json
import os
import subprocess
import sys
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"],
                base_url="https://api.deepseek.com")
OUT = Path("output/game")
total = 0.0

for attempt in range(4):
    test = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=OUT,
                          capture_output=True, text=True, timeout=120)
    if test.returncode == 0:
        print("All tests passed")
        break
    if attempt == 3 or total > 0.40:
        print("Stopped. Tests still fail:\n" + test.stdout[-3000:])
        break

    code = {p.name: p.read_text(encoding="utf-8") for p in OUT.glob("*.py")}
    prompt = f"""Fix the root cause of this test failure.
Mixed numbers such as '3 1/4' should be supported wherever answers are read.
Do not delete or weaken tests.
Return JSON: {{"file": "name.py", "content": "full new file"}}

ERROR:
{test.stdout[-6000:]}

CODE:
{json.dumps(code)}"""

    r = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        max_tokens=16000)

    u = r.usage
    total += (u.prompt_tokens * 1.32 + u.completion_tokens * 3.96) / 1e6
    fix = json.loads(r.choices[0].message.content)
    if fix["file"] not in code:
        raise SystemExit("Unknown file: " + fix["file"])
    (OUT / fix["file"]).write_text(fix["content"], encoding="utf-8")
    print(f"Fixed {fix['file']} | fix cost ${total:.4f}")
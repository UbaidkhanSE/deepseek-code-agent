import os
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"],
                base_url="https://api.deepseek.com")

FILES = ["models.py", "question_bank.py", "views.py", "app.py",
         "main.py", "test_game.py", "requirements.txt", "README.md"]
OUT = Path("output/game")
OUT.mkdir(parents=True, exist_ok=True)

spec = "\n\n".join(Path(p).read_text(encoding="utf-8") for p in [
    "docs/Architecture_Documentation.md",
    "docs/Architecture_View.md",
    "output/plan.md"])

done, total = "", 0.0
for name in FILES:
    if total > 0.80:
        raise SystemExit("Stopped: cost limit reached")
    prompt = f"""Build a Python Tkinter desktop game from this spec.
Rules: desktop only, standard library only (pytest for tests),
flat imports, no image or sound files, check answers with fractions,
include an admin screen to add questions (saved as JSON) and a score view.
All files: {FILES}

SPEC:
{spec}

FILES ALREADY WRITTEN:
{done}

Now write only {name}. Return the raw file content, no code fences."""

    r = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=16000)

    u = r.usage
    total += (u.prompt_tokens * 1.32 + u.completion_tokens * 3.96) / 1e6
    text = (r.choices[0].message.content or "").strip()
    if r.choices[0].finish_reason != "stop" or not text:
        raise SystemExit(f"{name} incomplete. Cost so far: ${total:.4f}")
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]

    (OUT / name).write_text(text + "\n", encoding="utf-8")
    done += f"\n--- {name} ---\n{text}\n"
    print(f"Wrote {name} | total ${total:.4f}")
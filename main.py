import os
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"],
                base_url="https://api.deepseek.com")

doc = Path("docs/Architecture_Documentation.md").read_text(encoding="utf-8")
views = Path("docs/Architecture_View.md").read_text(encoding="utf-8")

prompt = f"""Plan a small Python Tkinter desktop version of the game below.
List the files needed, each with one line on its purpose.

{doc}

{views}"""

response = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=[{"role": "user", "content": prompt}],
    max_tokens=4000,
)

Path("output").mkdir(exist_ok=True)
Path("output/plan.md").write_text(
    response.choices[0].message.content or "", encoding="utf-8")

u = response.usage
cost = (u.prompt_tokens * 1.32 + u.completion_tokens * 3.96) / 1_000_000
print(f"Input: {u.prompt_tokens}, output: {u.completion_tokens}")
print(f"Estimated cost: ${cost:.4f}")
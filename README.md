# DeepSeek Code Agent

A simplified code agent that reads architecture documents and builds a
Python Tkinter desktop game (Space Fractions) using `deepseek-v4-pro`.

## How it works
1. Converts the two Markdown documents to JSON.
2. DeepSeek chooses tools: `write_file`, `read_file`, `run_tests`.
3. The results go back to the model until it finishes.
4. It stops after 30 steps or when the estimated cost passes $0.60.

## Run the app
Double-click `CodeAgent.exe`, enter your API key, choose both documents
and an empty output folder, then click Start.

## Run from source
    pip install -r requirements.txt
    python main.py

## Build the .exe
    pyinstaller CodeAgent.spec

## Design decision
The documents describe a web system with microservices, but the task
email asks for a desktop game, so the agent builds a desktop version.

## Limitations
- File tools are limited to the output folder, but generated tests run
  on the computer without a sandbox.
- Passing tests do not fully check the user interface.
- Output differs between runs.


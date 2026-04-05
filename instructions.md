PROJECT BRIEF — Engineering Analysis GUI (Python .exe)
Course: Engineering Analysis | Erbil Polytechnic University
Professor: Dr. Ismael Abdulrahman

=== YOUR TASK ===
Build a complete educational Python desktop application based on
this project idea:

[YOUR IDEA HERE — e.g., "Fourier Series Visualizer that shows
how adding harmonics reconstructs a square wave"]

=== MANDATORY TECHNICAL REQUIREMENTS ===
1. Language: Python 3.x only
2. GUI framework: PyQt5 or Tkinter (must look clean and professional)
   - Prefer PyQt5 + matplotlib embedded for animated plots
3. Plots/Animations: Use matplotlib (embedded inside the GUI window,
   NOT as separate popup windows)
4. Standalone .exe: Use PyInstaller to package.
   Command: pyinstaller --onefile --windowed main.py
   The .exe must run on a Windows machine with NO Python installed.
5. All dependencies must be bundled — no internet required at runtime.

=== GUI REQUIREMENTS (from professor) ===
The GUI must:
- Visually explain the chosen concept step by step
- Have sliders, input fields, or buttons that let the user change
  parameters in real time
- Update plots or animations dynamically as parameters change
- Show intermediate steps or iterations (not just the final answer)
- Be educational — a student must understand the concept by using it

=== STRUCTURE TO BUILD ===
Deliver these files:
1. main.py              — entry point, launches the GUI window
2. [topic]_engine.py    — pure math/algorithm logic (no GUI code here)
3. [topic]_gui.py       — GUI layout and event handlers
4. requirements.txt     — all pip dependencies
5. build.bat            — one-click build script:
     pip install pyinstaller
     pyinstaller --onefile --windowed --name="[AppName]" main.py
6. README.md            — brief dev notes

=== QUALITY STANDARDS ===
- Window size: minimum 1000x700px
- Dark or clean light theme (not default gray Tkinter)
- Matplotlib figure background must match the window theme
- All plots must have axis labels, titles, and legends
- Sliders must show their current value next to them
- Input validation: show a friendly error message for bad inputs,
  never crash
- The app must work correctly after double-clicking the .exe

=== DO NOT ===
- Do not use Jupyter notebooks
- Do not use web frameworks (Flask, Django, Streamlit)
- Do not open matplotlib in a separate popup window
- Do not use any library that requires a separate install at runtime
- Do not leave placeholder comments — write complete, working code

After writing all files, provide the exact PyInstaller command
to produce the .exe, and list any known hidden imports that
PyInstaller needs for the chosen libraries.
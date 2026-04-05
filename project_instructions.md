PROJECT BRIEF — Engineering Analysis GUI (Python .exe)
Course: Engineering Analysis | Erbil Polytechnic University
Professor: Dr. Ismael Abdulrahman

=== TOPIC ===
Laplace Transform Circuit Analyzer
An interactive educational GUI that visualizes how the Laplace
Transform is applied to solve RC, RL, and RLC electrical circuits.
The user controls circuit parameters with sliders and sees the
mathematical steps, signal plots, and pole-zero diagram update
in real time.

=== MANDATORY TECHNICAL REQUIREMENTS ===
1. Language: Python 3.x only
2. GUI framework: PyQt5 with matplotlib embedded (FigureCanvasQTAgg)
   - DO NOT use Tkinter
   - DO NOT open matplotlib in separate popup windows
3. Plots: All figures embedded inside the main window
4. Standalone .exe: Package with PyInstaller
   Command: pyinstaller --onefile --windowed --name="LaplaceCircuit" main.py
5. Must run on Windows with NO Python installed
6. All assets and dependencies fully bundled

=== APPLICATION FEATURES (build all of these) ===

Feature 1 — Circuit Selector
  Dropdown to choose: RC Circuit, RL Circuit, RLC Circuit
  When selection changes, the circuit diagram updates and the
  math panel updates to show the correct transfer function H(s).

Feature 2 — Parameter Sliders
  RC:  R (1Ω – 1000Ω), C (0.1µF – 1000µF)
  RL:  R (1Ω – 1000Ω), L (1mH – 1H)
  RLC: R (1Ω – 1000Ω), L (1mH – 1H), C (0.1µF – 1000µF)
  Each slider shows its current value next to it with proper units.
  All plots update instantly as sliders move (no submit button needed).

Feature 3 — Input Signal Selector
  Radio buttons: Step Input, Impulse Input, Sine Input (with
  frequency slider 1Hz – 1000Hz for sine).

Feature 4 — Math Steps Panel (left or bottom panel)
  Displays the following equations as formatted text, updating
  with current parameter values:
  - The input signal X(s) in Laplace domain
  - The transfer function H(s) with actual R, L, C values substituted
  - The output Y(s) = H(s) · X(s)
  - The time-domain output y(t) after inverse Laplace
  Use LaTeX-rendered text via matplotlib for the equations.

Feature 5 — Signal Plots (main panel, 2 subplots side by side)
  Left plot:  Input signal x(t) in time domain (0 to 0.1s)
  Right plot: Output signal y(t) in time domain (animated —
              draw the curve progressively over 1.5 seconds
              when parameters change, then hold)
  Both plots: axis labels, grid, legend, title.

Feature 6 — Pole-Zero Plot (third subplot or separate tab)
  Shows poles (×) and zeros (○) of H(s) on the complex plane.
  Colors poles red, zeros blue.
  Draws the imaginary axis as a stability boundary.
  Updates live with parameter changes.
  Label each pole and zero with its value.

Feature 7 — Stability Indicator
  A colored badge (green = stable, red = unstable, orange = marginal)
  determined by whether all poles have negative real parts.
  Updates live.

=== GUI LAYOUT ===
Window size: 1200 × 800 px minimum, resizable.
Theme: Dark — background #1a1a2e, panels #16213e, accent #e94560.
Top bar: App title + circuit selector dropdown + input signal radio buttons.
Left panel (300px): Parameter sliders + math steps panel.
Right panel: matplotlib canvas with the three plots arranged as:
  [Input Signal] [Output Signal]
  [    Pole-Zero Plot (full width)    ]
Bottom bar: Stability indicator badge + brief status text.

=== FILE STRUCTURE TO DELIVER ===
laplace_circuit/
├── main.py                  — launches the PyQt5 window
├── circuit_engine.py        — all math: transfer functions,
│                              Laplace/inverse, pole-zero computation
│                              Uses scipy.signal for system analysis
├── gui_window.py            — MainWindow class, layout, event handlers
├── plot_manager.py          — all matplotlib figure/axes management
├── requirements.txt         — scipy, numpy, matplotlib, PyQt5
├── build.bat                — PyInstaller build script
└── README.md                — developer notes

=== MATH IMPLEMENTATION DETAILS ===
Use scipy.signal.TransferFunction to define H(s).
Use scipy.signal.step, scipy.signal.impulse, scipy.signal.lsim
for time-domain responses.
Use numpy.roots or scipy.signal.tf2zpk for pole-zero computation.
For inverse Laplace visualization, compute the time-domain response
numerically (do not attempt symbolic inversion).
Show the analytical formula for H(s) in the math panel as a
formatted string with actual values substituted.

=== QUALITY STANDARDS ===
- Input validation: clamp slider values, never crash on edge cases
- Matplotlib figure facecolor must match dark theme (#1a1a2e)
- Axes facecolor: #0f3460, tick/label color: white
- Animation of output plot: use matplotlib FuncAnimation or a
  timer that draws points progressively
- All text readable at 1080p
- .exe must launch in under 5 seconds on a mid-range laptop

=== DO NOT ===
- Do not use Tkinter or any other GUI framework
- Do not use sympy for runtime computation (too slow, hard to bundle)
- Do not open any popup windows
- Do not use web frameworks
- Do not leave placeholder functions — all features must be working
- Do not hardcode a single circuit type — all three must work

After writing all files, provide:
1. The exact PyInstaller command with all --hidden-import flags needed
2. A list of any known bundling issues with scipy/PyQt5 and how to fix them
3. Confirm the .exe will run without Python installed
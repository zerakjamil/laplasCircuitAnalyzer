from __future__ import annotations

from typing import Optional

import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtCore import QTimer

from circuit_engine import format_label_value


FIGURE_BG = "#1a1a2e"
AX_BG = "#0f3460"
GRID_COLOR = "#6e7ca7"
TEXT_COLOR = "white"
INPUT_COLOR = "#00d4ff"
OUTPUT_COLOR = "#ffb703"
POLE_COLOR = "#ff4d6d"
ZERO_COLOR = "#4ea8de"
BOUNDARY_COLOR = "#e94560"


class PlotManager:
    def __init__(self) -> None:
        self.figure = Figure(facecolor=FIGURE_BG, tight_layout=False)
        self.canvas = FigureCanvas(self.figure)

        grid = self.figure.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.35, wspace=0.28)
        self.ax_input = self.figure.add_subplot(grid[0, 0])
        self.ax_output = self.figure.add_subplot(grid[0, 1])
        self.ax_pz = self.figure.add_subplot(grid[1, :])

        self._animation_timer = QTimer()
        self._animation_timer.timeout.connect(self._animate_output_step)
        self._animation_t: Optional[np.ndarray] = None
        self._animation_y: Optional[np.ndarray] = None
        self._output_line = None
        self._frame_index = 0
        self._frame_count = 45
        self._interval_ms = 33

        self._style_all_axes()

    def _style_axis(self, axis, title: str, x_label: str, y_label: str) -> None:
        axis.set_facecolor(AX_BG)
        axis.set_title(title, color=TEXT_COLOR, fontsize=11)
        axis.set_xlabel(x_label, color=TEXT_COLOR)
        axis.set_ylabel(y_label, color=TEXT_COLOR)
        axis.tick_params(colors=TEXT_COLOR)
        for spine in axis.spines.values():
            spine.set_color(TEXT_COLOR)
        axis.grid(True, color=GRID_COLOR, alpha=0.35)

    def _style_all_axes(self) -> None:
        self._style_axis(self.ax_input, "Input Signal x(t)", "Time (s)", "Amplitude")
        self._style_axis(self.ax_output, "Output Signal y(t)", "Time (s)", "Amplitude")
        self._style_axis(self.ax_pz, "Pole-Zero Map", "Real Axis (σ)", "Imaginary Axis (jω)")

    def _configure_input_axis_range(self) -> None:
        self.ax_input.set_xlim(0.0, 0.1)

    def _configure_output_axis_range(self, t: np.ndarray, y: np.ndarray) -> None:
        self.ax_output.set_xlim(float(t[0]), float(t[-1]))
        y_min = float(np.min(y))
        y_max = float(np.max(y))
        if abs(y_max - y_min) < 1e-8:
            pad = 0.5
        else:
            pad = 0.1 * (y_max - y_min)
        self.ax_output.set_ylim(y_min - pad, y_max + pad)

    def stop_animation(self) -> None:
        if self._animation_timer.isActive():
            self._animation_timer.stop()

    def update_input_plot(self, t: np.ndarray, x_t: np.ndarray, input_signal: str) -> None:
        self.ax_input.clear()
        self._style_axis(self.ax_input, "Input Signal x(t)", "Time (s)", "Amplitude")

        if input_signal == "Impulse Input":
            markerline, stemlines, baseline = self.ax_input.stem(t, x_t, linefmt=INPUT_COLOR, markerfmt=" ", basefmt=" ")
            stemlines.set_alpha(0.75)
            markerline.set_alpha(0.0)
            self.ax_input.plot(t, x_t, color=INPUT_COLOR, linewidth=1.0, alpha=0.4, label="x(t) impulse")
        else:
            self.ax_input.plot(t, x_t, color=INPUT_COLOR, linewidth=2.0, label="x(t)")

        self._configure_input_axis_range()
        self.ax_input.legend(facecolor=AX_BG, edgecolor=TEXT_COLOR, labelcolor=TEXT_COLOR)

    def update_pole_zero_plot(self, poles: np.ndarray, zeros: np.ndarray) -> None:
        self.ax_pz.clear()
        self._style_axis(self.ax_pz, "Pole-Zero Map", "Real Axis (σ)", "Imaginary Axis (jω)")

        self.ax_pz.axvline(0.0, color=BOUNDARY_COLOR, linestyle="--", linewidth=1.5, label="Imaginary Axis")
        self.ax_pz.axhline(0.0, color=TEXT_COLOR, alpha=0.5, linewidth=1.0)

        plotted_values = [0.0]
        if zeros.size > 0:
            self.ax_pz.scatter(np.real(zeros), np.imag(zeros), marker="o", s=85, facecolors="none", edgecolors=ZERO_COLOR, linewidths=2.2, label="Zeros")
            for zero in zeros:
                self.ax_pz.annotate(
                    f"z={format_label_value(zero)}",
                    (np.real(zero), np.imag(zero)),
                    xytext=(8, 8),
                    textcoords="offset points",
                    color=ZERO_COLOR,
                    fontsize=9,
                )
            plotted_values.extend(np.real(zeros).tolist())
            plotted_values.extend(np.imag(zeros).tolist())

        if poles.size > 0:
            self.ax_pz.scatter(np.real(poles), np.imag(poles), marker="x", s=95, color=POLE_COLOR, linewidths=2.2, label="Poles")
            for pole in poles:
                self.ax_pz.annotate(
                    f"p={format_label_value(pole)}",
                    (np.real(pole), np.imag(pole)),
                    xytext=(8, -14),
                    textcoords="offset points",
                    color=POLE_COLOR,
                    fontsize=9,
                )
            plotted_values.extend(np.real(poles).tolist())
            plotted_values.extend(np.imag(poles).tolist())

        max_span = max(10.0, max(abs(v) for v in plotted_values) * 1.35)
        self.ax_pz.set_xlim(-max_span, max_span)
        self.ax_pz.set_ylim(-max_span, max_span)
        self.ax_pz.set_aspect("equal", adjustable="box")
        self.ax_pz.legend(facecolor=AX_BG, edgecolor=TEXT_COLOR, labelcolor=TEXT_COLOR, loc="upper right")

    def start_output_animation(self, t: np.ndarray, y_t: np.ndarray) -> None:
        self.stop_animation()
        self._animation_t = np.asarray(t)
        self._animation_y = np.asarray(y_t)
        self._frame_index = 0

        self.ax_output.clear()
        self._style_axis(self.ax_output, "Output Signal y(t)", "Time (s)", "Amplitude")
        self._configure_output_axis_range(self._animation_t, self._animation_y)
        (self._output_line,) = self.ax_output.plot([], [], color=OUTPUT_COLOR, linewidth=2.2, label="y(t)")
        self.ax_output.legend(facecolor=AX_BG, edgecolor=TEXT_COLOR, labelcolor=TEXT_COLOR)

        self.canvas.draw_idle()
        self._animation_timer.start(self._interval_ms)

    def _animate_output_step(self) -> None:
        if self._animation_t is None or self._animation_y is None or self._output_line is None:
            self.stop_animation()
            return

        self._frame_index += 1
        progress = min(1.0, self._frame_index / self._frame_count)
        max_index = max(1, int(progress * self._animation_t.size))

        self._output_line.set_data(self._animation_t[:max_index], self._animation_y[:max_index])
        self.canvas.draw_idle()

        if progress >= 1.0:
            self.stop_animation()

    def redraw(self) -> None:
        self.canvas.draw_idle()

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtCore import QPoint, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QPixmap, QPolygon
from PyQt5.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QRadioButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from circuit_engine import (
    CIRCUIT_OPTIONS,
    IMPULSE_INPUT,
    INPUT_OPTIONS,
    MARGINAL,
    RC_CIRCUIT,
    RLC_CIRCUIT,
    RL_CIRCUIT,
    SINE_INPUT,
    STABLE,
    STEP_INPUT,
    UNSTABLE,
    analyze_circuit,
    format_label_value,
)
from plot_manager import PlotManager


BG_COLOR = "#1a1a2e"
PANEL_COLOR = "#16213e"
ACCENT_COLOR = "#e94560"
TEXT_COLOR = "#f1f1f1"


@dataclass
class SliderBinding:
    container: QWidget
    slider: QSlider
    value_label: QLabel
    scale: float
    unit: str


class EquationCanvas(FigureCanvas):
    def __init__(self, parent: QWidget | None = None) -> None:
        self.figure = Figure(facecolor=PANEL_COLOR)
        self.ax = self.figure.add_subplot(111)
        super().__init__(self.figure)
        if parent is not None:
            self.setParent(parent)
        self.ax.set_facecolor(PANEL_COLOR)
        self.ax.axis("off")

    def update_equations(self, equations: Dict[str, str]) -> None:
        self.ax.clear()
        self.ax.set_facecolor(PANEL_COLOR)
        self.ax.axis("off")

        lines = [
            ("Input X(s)", equations.get("x_s", "$X(s)$")),
            ("Transfer Function H(s)", equations.get("h_s", "$H(s)$")),
            ("Output in Laplace Y(s)", equations.get("y_s", "$Y(s)$")),
            ("Inverse Laplace y(t)", equations.get("y_t", "$y(t)$")),
        ]

        y_pos = 0.97
        for heading, equation in lines:
            self.ax.text(
                0.02,
                y_pos,
                heading,
                transform=self.ax.transAxes,
                color=ACCENT_COLOR,
                fontsize=10,
                fontweight="bold",
                va="top",
            )
            y_pos -= 0.08
            self.ax.text(
                0.03,
                y_pos,
                equation,
                transform=self.ax.transAxes,
                color=TEXT_COLOR,
                fontsize=11,
                va="top",
            )
            y_pos -= 0.18

        self.draw_idle()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Laplace Transform Circuit Analyzer")
        self.setMinimumSize(1200, 800)

        self.plot_manager = PlotManager()
        self.equation_canvas = EquationCanvas(self)
        self.slider_bindings: Dict[str, SliderBinding] = {}

        self._recompute_timer = QTimer(self)
        self._recompute_timer.setSingleShot(True)
        self._recompute_timer.setInterval(40)
        self._recompute_timer.timeout.connect(self._refresh_simulation)

        self._build_ui()
        self._apply_theme()
        self._apply_circuit_visibility()
        self._update_slider_labels()
        self._update_frequency_visibility()
        self._update_circuit_diagram()
        self._schedule_refresh()

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        top_bar = self._build_top_bar()
        main_layout.addWidget(top_bar)

        body_row = QHBoxLayout()
        body_row.setSpacing(10)
        left_panel = self._build_left_panel()
        right_panel = self._build_right_panel()
        body_row.addWidget(left_panel)
        body_row.addWidget(right_panel, stretch=1)
        main_layout.addLayout(body_row, stretch=1)

        bottom_bar = self._build_bottom_bar()
        main_layout.addWidget(bottom_bar)

    def _build_top_bar(self) -> QWidget:
        top = QFrame(self)
        top.setObjectName("topBar")
        layout = QHBoxLayout(top)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        title = QLabel("Laplace Transform Circuit Analyzer")
        title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        title.setStyleSheet(f"color: {TEXT_COLOR};")
        layout.addWidget(title)

        layout.addSpacing(8)
        layout.addWidget(QLabel("Circuit:"))

        self.circuit_combo = QComboBox(self)
        self.circuit_combo.addItems(CIRCUIT_OPTIONS)
        self.circuit_combo.currentTextChanged.connect(self._on_circuit_changed)
        layout.addWidget(self.circuit_combo)

        layout.addSpacing(10)
        layout.addWidget(QLabel("Input:"))

        self.input_group = QButtonGroup(self)
        self.input_radios: Dict[str, QRadioButton] = {}
        for input_name in INPUT_OPTIONS:
            radio = QRadioButton(input_name)
            self.input_group.addButton(radio)
            self.input_radios[input_name] = radio
            radio.toggled.connect(self._on_input_changed)
            layout.addWidget(radio)

        self.frequency_container = QWidget(self)
        freq_layout = QHBoxLayout(self.frequency_container)
        freq_layout.setContentsMargins(0, 0, 0, 0)
        freq_layout.setSpacing(6)
        freq_layout.addWidget(QLabel("Frequency:"))
        self.frequency_slider = QSlider(Qt.Horizontal, self)
        self.frequency_slider.setRange(1, 1000)
        self.frequency_slider.setValue(50)
        self.frequency_slider.valueChanged.connect(self._on_slider_changed)
        self.frequency_slider.setFixedWidth(150)
        self.frequency_value_label = QLabel("50 Hz")
        freq_layout.addWidget(self.frequency_slider)
        freq_layout.addWidget(self.frequency_value_label)
        layout.addWidget(self.frequency_container)

        self.input_radios[STEP_INPUT].setChecked(True)

        layout.addStretch(1)
        return top

    def _build_left_panel(self) -> QWidget:
        panel = QFrame(self)
        panel.setObjectName("leftPanel")
        panel.setFixedWidth(300)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        diagram_title = QLabel("Circuit Diagram")
        diagram_title.setStyleSheet(f"color: {ACCENT_COLOR}; font-weight: bold;")
        layout.addWidget(diagram_title)

        self.diagram_label = QLabel(self)
        self.diagram_label.setFixedHeight(130)
        self.diagram_label.setAlignment(Qt.AlignCenter)
        self.diagram_label.setStyleSheet("border: 1px solid #2a3f64; border-radius: 6px;")
        layout.addWidget(self.diagram_label)

        params_title = QLabel("Parameters")
        params_title.setStyleSheet(f"color: {ACCENT_COLOR}; font-weight: bold;")
        layout.addWidget(params_title)

        self.slider_bindings["R"] = self._create_slider(panel, layout, "R", 1, 1000, 220, 1.0, "Ohm")
        self.slider_bindings["L"] = self._create_slider(panel, layout, "L", 1, 1000, 120, 1.0, "mH")
        self.slider_bindings["C"] = self._create_slider(panel, layout, "C", 1, 10000, 220, 10.0, "uF")

        eq_title = QLabel("Math Steps")
        eq_title.setStyleSheet(f"color: {ACCENT_COLOR}; font-weight: bold;")
        layout.addWidget(eq_title)

        self.equation_canvas.setMinimumHeight(260)
        layout.addWidget(self.equation_canvas, stretch=1)
        return panel

    def _build_right_panel(self) -> QWidget:
        panel = QFrame(self)
        panel.setObjectName("rightPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot_manager.canvas)
        return panel

    def _build_bottom_bar(self) -> QWidget:
        bottom = QFrame(self)
        bottom.setObjectName("bottomBar")
        layout = QHBoxLayout(bottom)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        self.stability_badge = QLabel("STABLE")
        self.stability_badge.setAlignment(Qt.AlignCenter)
        self.stability_badge.setFixedWidth(140)
        self.stability_badge.setStyleSheet("border-radius: 10px; padding: 5px; font-weight: bold;")
        layout.addWidget(self.stability_badge)

        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet(f"color: {TEXT_COLOR};")
        layout.addWidget(self.status_label, stretch=1)
        return bottom

    def _create_slider(
        self,
        parent: QWidget,
        panel_layout: QVBoxLayout,
        name: str,
        minimum: int,
        maximum: int,
        default: int,
        scale: float,
        unit: str,
    ) -> SliderBinding:
        container = QWidget(parent)
        row_layout = QVBoxLayout(container)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        name_label = QLabel(name)
        name_label.setStyleSheet(f"color: {TEXT_COLOR}; font-weight: bold;")
        value_label = QLabel("")
        value_label.setStyleSheet(f"color: {TEXT_COLOR};")
        top_row.addWidget(name_label)
        top_row.addStretch(1)
        top_row.addWidget(value_label)

        slider = QSlider(Qt.Horizontal, container)
        slider.setRange(minimum, maximum)
        slider.setValue(default)
        slider.valueChanged.connect(self._on_slider_changed)

        row_layout.addLayout(top_row)
        row_layout.addWidget(slider)
        panel_layout.addWidget(container)

        return SliderBinding(container=container, slider=slider, value_label=value_label, scale=scale, unit=unit)

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            f"""
            QMainWindow {{
                background-color: {BG_COLOR};
            }}
            QLabel {{
                color: {TEXT_COLOR};
            }}
            QFrame#topBar, QFrame#leftPanel, QFrame#rightPanel, QFrame#bottomBar {{
                background-color: {PANEL_COLOR};
                border: 1px solid #2a3f64;
                border-radius: 8px;
            }}
            QComboBox, QRadioButton {{
                color: {TEXT_COLOR};
                background-color: #0f3460;
            }}
            QComboBox {{
                border: 1px solid #355070;
                border-radius: 5px;
                padding: 4px 8px;
                min-width: 130px;
            }}
            QSlider::groove:horizontal {{
                height: 6px;
                border-radius: 3px;
                background: #24426b;
            }}
            QSlider::handle:horizontal {{
                background: {ACCENT_COLOR};
                width: 16px;
                margin: -5px 0;
                border-radius: 8px;
            }}
            """
        )

    def _on_circuit_changed(self, *_args) -> None:
        self._apply_circuit_visibility()
        self._update_circuit_diagram()
        self._schedule_refresh()

    def _on_input_changed(self, *_args) -> None:
        if not hasattr(self, "frequency_container"):
            return
        self._update_frequency_visibility()
        self._schedule_refresh()

    def _on_slider_changed(self, *_args) -> None:
        self._update_slider_labels()
        self._schedule_refresh()

    def _schedule_refresh(self) -> None:
        self._recompute_timer.start()

    def _update_slider_labels(self) -> None:
        r_val = self._slider_value("R")
        l_val = self._slider_value("L")
        c_val = self._slider_value("C")
        self.slider_bindings["R"].value_label.setText(f"{r_val:.0f} Ω")
        self.slider_bindings["L"].value_label.setText(f"{l_val:.0f} mH")
        self.slider_bindings["C"].value_label.setText(f"{c_val:.1f} µF")
        self.frequency_value_label.setText(f"{self.frequency_slider.value()} Hz")

    def _selected_input_signal(self) -> str:
        for input_name, radio in self.input_radios.items():
            if radio.isChecked():
                return input_name
        return STEP_INPUT

    def _slider_value(self, name: str) -> float:
        binding = self.slider_bindings[name]
        return binding.slider.value() / binding.scale

    def _apply_circuit_visibility(self) -> None:
        circuit_type = self.circuit_combo.currentText()
        self.slider_bindings["R"].container.setVisible(True)
        self.slider_bindings["L"].container.setVisible(circuit_type in (RL_CIRCUIT, RLC_CIRCUIT))
        self.slider_bindings["C"].container.setVisible(circuit_type in (RC_CIRCUIT, RLC_CIRCUIT))

    def _update_frequency_visibility(self) -> None:
        input_signal = self._selected_input_signal()
        self.frequency_container.setVisible(input_signal == SINE_INPUT)

    def _refresh_simulation(self) -> None:
        circuit_type = self.circuit_combo.currentText()
        input_signal = self._selected_input_signal()

        result = analyze_circuit(
            circuit_type=circuit_type,
            input_signal=input_signal,
            r_ohm=self._slider_value("R"),
            l_mh=self._slider_value("L"),
            c_uf=self._slider_value("C"),
            freq_hz=float(self.frequency_slider.value()),
        )

        self.plot_manager.update_input_plot(result.t, result.x_t, input_signal)
        self.plot_manager.update_pole_zero_plot(result.poles, result.zeros)
        self.plot_manager.start_output_animation(result.t, result.y_t)
        self.equation_canvas.update_equations(result.equations)
        stability_detail = self._set_stability_ui(result.stability)

        poles_text = ", ".join(format_label_value(p) for p in result.poles) if result.poles.size else "None"
        self.status_label.setText(
            f"{stability_detail} | Circuit: {circuit_type} | Input: {input_signal} | Poles: {poles_text}"
        )

    def _set_stability_ui(self, stability_state: str) -> str:
        if stability_state == STABLE:
            color = "#2ecc71"
            text = "STABLE"
            detail = "All poles have negative real parts"
        elif stability_state == UNSTABLE:
            color = "#e74c3c"
            text = "UNSTABLE"
            detail = "One or more poles are in the right-half plane"
        else:
            color = "#f39c12"
            text = "MARGINAL"
            detail = "One or more poles lie on the imaginary axis"

        self.stability_badge.setText(text)
        self.stability_badge.setStyleSheet(
            f"border-radius: 10px; padding: 5px; font-weight: bold; color: #111; background-color: {color};"
        )
        return detail

    def _update_circuit_diagram(self) -> None:
        circuit_type = self.circuit_combo.currentText()
        pixmap = QPixmap(270, 120)
        pixmap.fill(QColor(PANEL_COLOR))

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor("#f1f1f1"), 2)
        painter.setPen(pen)

        painter.drawText(8, 18, "Vin")
        painter.drawText(230, 18, "Vout")
        painter.drawLine(28, 60, 58, 60)

        if circuit_type == RC_CIRCUIT:
            self._draw_resistor(painter, 58, 60, 70)
            painter.drawLine(128, 60, 170, 60)
            self._draw_capacitor_to_ground(painter, 170, 60)
            painter.drawLine(170, 60, 235, 60)
            painter.drawText(78, 45, "R")
            painter.drawText(176, 45, "C")
        elif circuit_type == RL_CIRCUIT:
            self._draw_inductor(painter, 58, 60, 70)
            painter.drawLine(128, 60, 170, 60)
            self._draw_resistor_to_ground(painter, 170, 60)
            painter.drawLine(170, 60, 235, 60)
            painter.drawText(82, 45, "L")
            painter.drawText(176, 45, "R")
        else:
            self._draw_resistor(painter, 58, 60, 55)
            painter.drawLine(113, 60, 125, 60)
            self._draw_inductor(painter, 125, 60, 50)
            painter.drawLine(175, 60, 205, 60)
            self._draw_capacitor_to_ground(painter, 205, 60)
            painter.drawLine(205, 60, 235, 60)
            painter.drawText(72, 45, "R")
            painter.drawText(140, 45, "L")
            painter.drawText(210, 45, "C")

        painter.end()
        self.diagram_label.setPixmap(pixmap)

    def _draw_resistor(self, painter: QPainter, start_x: int, y: int, width: int) -> None:
        step = width // 8
        points = [
            QPoint(start_x, y),
            QPoint(start_x + step, y - 10),
            QPoint(start_x + 2 * step, y + 10),
            QPoint(start_x + 3 * step, y - 10),
            QPoint(start_x + 4 * step, y + 10),
            QPoint(start_x + 5 * step, y - 10),
            QPoint(start_x + 6 * step, y + 10),
            QPoint(start_x + 7 * step, y),
            QPoint(start_x + width, y),
        ]
        painter.drawPolyline(QPolygon(points))

    def _draw_inductor(self, painter: QPainter, start_x: int, y: int, width: int) -> None:
        segment = max(8, width // 5)
        painter.drawLine(start_x, y, start_x + 8, y)
        cursor = start_x + 8
        for _ in range(4):
            painter.drawArc(cursor, y - 10, segment, 20, 0, 180 * 16)
            cursor += segment
        painter.drawLine(cursor, y, start_x + width, y)

    def _draw_capacitor_to_ground(self, painter: QPainter, x: int, y: int) -> None:
        painter.drawLine(x, y, x, y + 18)
        painter.drawLine(x - 10, y + 18, x + 10, y + 18)
        painter.drawLine(x - 10, y + 24, x + 10, y + 24)
        painter.drawLine(x, y + 24, x, y + 42)
        painter.drawLine(x - 14, y + 42, x + 14, y + 42)

    def _draw_resistor_to_ground(self, painter: QPainter, x: int, y: int) -> None:
        painter.drawLine(x, y, x, y + 10)
        self._draw_resistor(painter, x - 8, y + 10, 16)
        painter.drawLine(x, y + 26, x, y + 42)
        painter.drawLine(x - 14, y + 42, x + 14, y + 42)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.plot_manager.stop_animation()
        super().closeEvent(event)

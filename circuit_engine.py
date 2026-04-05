from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np
from scipy import signal


RC_CIRCUIT = "RC Circuit"
RL_CIRCUIT = "RL Circuit"
RLC_CIRCUIT = "RLC Circuit"

CIRCUIT_OPTIONS = [RC_CIRCUIT, RL_CIRCUIT, RLC_CIRCUIT]

STEP_INPUT = "Step Input"
IMPULSE_INPUT = "Impulse Input"
SINE_INPUT = "Sine Input"

INPUT_OPTIONS = [STEP_INPUT, IMPULSE_INPUT, SINE_INPUT]

STABLE = "stable"
MARGINAL = "marginal"
UNSTABLE = "unstable"

_EPSILON = 1e-10


@dataclass
class CircuitResult:
    t: np.ndarray
    x_t: np.ndarray
    y_t: np.ndarray
    num: np.ndarray
    den: np.ndarray
    poles: np.ndarray
    zeros: np.ndarray
    stability: str
    equations: Dict[str, str]
    r_ohm: float
    l_mh: float
    c_uf: float
    freq_hz: float


def clamp(value: float, minimum: float, maximum: float) -> float:
    return float(max(minimum, min(maximum, value)))


def clamp_parameters(r_ohm: float, l_mh: float, c_uf: float, freq_hz: float) -> Tuple[float, float, float, float]:
    r_ohm = clamp(r_ohm, 1.0, 1000.0)
    l_mh = clamp(l_mh, 1.0, 1000.0)
    c_uf = clamp(c_uf, 0.1, 1000.0)
    freq_hz = clamp(freq_hz, 1.0, 1000.0)
    return r_ohm, l_mh, c_uf, freq_hz


def _transfer_function_coeffs(circuit_type: str, r_ohm: float, l_h: float, c_f: float) -> Tuple[np.ndarray, np.ndarray]:
    if circuit_type == RC_CIRCUIT:
        # Low-pass RC with output across capacitor: H(s) = 1 / (R C s + 1)
        num = np.array([1.0], dtype=float)
        den = np.array([r_ohm * c_f, 1.0], dtype=float)
    elif circuit_type == RL_CIRCUIT:
        # Low-pass RL with output across resistor: H(s) = R / (L s + R)
        num = np.array([r_ohm], dtype=float)
        den = np.array([l_h, r_ohm], dtype=float)
    elif circuit_type == RLC_CIRCUIT:
        # Series RLC low-pass with output across capacitor.
        num = np.array([1.0], dtype=float)
        den = np.array([l_h * c_f, r_ohm * c_f, 1.0], dtype=float)
    else:
        raise ValueError(f"Unsupported circuit type: {circuit_type}")

    return num, den


def _input_time_signal(input_signal: str, t: np.ndarray, freq_hz: float) -> np.ndarray:
    if input_signal == STEP_INPUT:
        return np.ones_like(t)

    if input_signal == IMPULSE_INPUT:
        x_t = np.zeros_like(t)
        if x_t.size > 1:
            dt = t[1] - t[0]
            x_t[0] = 1.0 / dt
        return x_t

    omega = 2.0 * np.pi * freq_hz
    return np.sin(omega * t)


def _output_time_signal(system: signal.TransferFunction, input_signal: str, t: np.ndarray, x_t: np.ndarray) -> np.ndarray:
    if input_signal == STEP_INPUT:
        _, y_t = signal.step(system, T=t)
        return y_t

    if input_signal == IMPULSE_INPUT:
        _, y_t = signal.impulse(system, T=t)
        return y_t

    _, y_t, _ = signal.lsim(system, U=x_t, T=t)
    return y_t


def classify_stability(poles: np.ndarray, epsilon: float = _EPSILON) -> str:
    real_parts = np.real(poles)
    if np.any(real_parts > epsilon):
        return UNSTABLE
    if np.any(np.abs(real_parts) <= epsilon):
        return MARGINAL
    return STABLE


def _format_complex_for_math(value: complex, precision: int = 3) -> str:
    real_part = float(np.real(value))
    imag_part = float(np.imag(value))
    if abs(imag_part) < 10 ** (-precision):
        return f"{real_part:.{precision}g}"

    sign = "+" if imag_part >= 0.0 else "-"
    return f"{real_part:.{precision}g} {sign} j{abs(imag_part):.{precision}g}"


def format_label_value(value: complex, precision: int = 3) -> str:
    real_part = float(np.real(value))
    imag_part = float(np.imag(value))
    if abs(imag_part) < 10 ** (-precision):
        return f"{real_part:.{precision}f}"

    sign = "+" if imag_part >= 0.0 else "-"
    return f"{real_part:.{precision}f} {sign} j{abs(imag_part):.{precision}f}"


def _transfer_function_equation(circuit_type: str, r_ohm: float, l_h: float, c_f: float) -> str:
    if circuit_type == RC_CIRCUIT:
        tau = r_ohm * c_f
        return rf"$H(s)=\frac{{1}}{{RCs+1}}=\frac{{1}}{{({tau:.4e})s+1}}$"

    if circuit_type == RL_CIRCUIT:
        return rf"$H(s)=\frac{{R}}{{Ls+R}}=\frac{{{r_ohm:.2f}}}{{({l_h:.4e})s+{r_ohm:.2f}}}$"

    a2 = l_h * c_f
    a1 = r_ohm * c_f
    return rf"$H(s)=\frac{{1}}{{LCs^2+RCs+1}}=\frac{{1}}{{({a2:.4e})s^2+({a1:.4e})s+1}}$"


def _input_laplace_equation(input_signal: str, freq_hz: float) -> str:
    if input_signal == STEP_INPUT:
        return r"$X(s)=\frac{1}{s}$"
    if input_signal == IMPULSE_INPUT:
        return r"$X(s)=1$"

    omega = 2.0 * np.pi * freq_hz
    return rf"$X(s)=\frac{{\omega}}{{s^2+\omega^2}},\ \omega={omega:.3f}\ \mathrm{{rad/s}}$"


def _time_domain_equation(
    circuit_type: str,
    input_signal: str,
    r_ohm: float,
    l_h: float,
    c_f: float,
    freq_hz: float,
    poles: np.ndarray,
) -> str:
    if circuit_type == RC_CIRCUIT:
        tau = r_ohm * c_f
        if input_signal == STEP_INPUT:
            return rf"$y(t)=1-e^{{-t/\tau}},\ \tau={tau:.3e}\ \mathrm{{s}}$"
        if input_signal == IMPULSE_INPUT:
            return rf"$y(t)=\frac{{1}}{{\tau}}e^{{-t/\tau}},\ \tau={tau:.3e}\ \mathrm{{s}}$"

        omega = 2.0 * np.pi * freq_hz
        amp = 1.0 / np.sqrt(1.0 + (omega * tau) ** 2)
        phase = -np.arctan(omega * tau)
        return rf"$y(t)\approx {amp:.3f}\sin({omega:.2f}t{phase:+.2f})+Ce^{{-t/\tau}}$"

    if circuit_type == RL_CIRCUIT:
        tau = l_h / r_ohm
        if input_signal == STEP_INPUT:
            return rf"$y(t)=1-e^{{-t/\tau}},\ \tau={tau:.3e}\ \mathrm{{s}}$"
        if input_signal == IMPULSE_INPUT:
            return rf"$y(t)=\frac{{1}}{{\tau}}e^{{-t/\tau}},\ \tau={tau:.3e}\ \mathrm{{s}}$"

        omega = 2.0 * np.pi * freq_hz
        amp = 1.0 / np.sqrt(1.0 + (omega * tau) ** 2)
        phase = -np.arctan(omega * tau)
        return rf"$y(t)\approx {amp:.3f}\sin({omega:.2f}t{phase:+.2f})+Ce^{{-t/\tau}}$"

    omega_n = 1.0 / np.sqrt(l_h * c_f)
    zeta = 0.5 * r_ohm * np.sqrt(c_f / l_h)
    if input_signal == STEP_INPUT:
        if zeta < 1.0 - 1e-3:
            omega_d = omega_n * np.sqrt(1.0 - zeta**2)
            return (
                rf"$y(t)=1-e^{{-\zeta\omega_nt}}\left[\cos(\omega_dt)+"
                rf"\frac{{\zeta}}{{\sqrt{{1-\zeta^2}}}}\sin(\omega_dt)\right],"
                rf"\ \zeta={zeta:.3f},\ \omega_n={omega_n:.2f},\ \omega_d={omega_d:.2f}$"
            )
        if abs(zeta - 1.0) <= 1e-3:
            return rf"$y(t)=1-e^{{-\omega_nt}}(1+\omega_nt),\ \omega_n={omega_n:.2f}$"

        return rf"$y(t)=1-Ae^{{s_1t}}-Be^{{s_2t}},\ \zeta={zeta:.3f}>1$"

    if input_signal == IMPULSE_INPUT:
        return rf"$y(t)=\mathcal{{L}}^{{-1}}\{{Y(s)\}}\ \mathrm{{numerical}},\ \zeta={zeta:.3f}$"

    pole_text = ", ".join(_format_complex_for_math(pole) for pole in poles)
    return rf"$y(t)=\sum k_ie^{{p_it}}\ \mathrm{{numerical}},\ p_i=[{pole_text}]$"


def build_equations(
    circuit_type: str,
    input_signal: str,
    r_ohm: float,
    l_h: float,
    c_f: float,
    freq_hz: float,
    poles: np.ndarray,
) -> Dict[str, str]:
    x_s = _input_laplace_equation(input_signal, freq_hz)
    h_s = _transfer_function_equation(circuit_type, r_ohm, l_h, c_f)
    y_s = r"$Y(s)=H(s)\cdot X(s)$"
    y_t = _time_domain_equation(circuit_type, input_signal, r_ohm, l_h, c_f, freq_hz, poles)
    return {
        "x_s": x_s,
        "h_s": h_s,
        "y_s": y_s,
        "y_t": y_t,
    }


def analyze_circuit(
    circuit_type: str,
    input_signal: str,
    r_ohm: float,
    l_mh: float,
    c_uf: float,
    freq_hz: float,
    t_end: float = 0.1,
    sample_count: int = 1000,
) -> CircuitResult:
    r_ohm, l_mh, c_uf, freq_hz = clamp_parameters(r_ohm, l_mh, c_uf, freq_hz)
    l_h = l_mh * 1e-3
    c_f = c_uf * 1e-6

    num, den = _transfer_function_coeffs(circuit_type, r_ohm, l_h, c_f)
    system = signal.TransferFunction(num, den)
    zeros, poles, _ = signal.tf2zpk(num, den)

    t = np.linspace(0.0, t_end, sample_count)
    x_t = _input_time_signal(input_signal, t, freq_hz)

    try:
        y_t = _output_time_signal(system, input_signal, t, x_t)
    except Exception:
        # Keep the UI responsive even if a numerical edge case occurs.
        y_t = np.zeros_like(t)

    stability = classify_stability(poles)
    equations = build_equations(circuit_type, input_signal, r_ohm, l_h, c_f, freq_hz, poles)

    return CircuitResult(
        t=t,
        x_t=x_t,
        y_t=y_t,
        num=num,
        den=den,
        poles=poles,
        zeros=zeros,
        stability=stability,
        equations=equations,
        r_ohm=r_ohm,
        l_mh=l_mh,
        c_uf=c_uf,
        freq_hz=freq_hz,
    )

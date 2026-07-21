# 🧮 Enterprise Calculator v2.1

**Professional engineering calculation environment with CAS (Computer Algebra System) capabilities.**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://python.org) [![wxPython](https://img.shields.io/badge/wxPython-4.2%2B-4B8BBE)](https://wxpython.org) [![SymPy](https://img.shields.io/badge/SymPy-CAS%20Engine-3B5526)](https://sympy.org) [![License](https://img.shields.io/badge/License-Proprietary-red)]() [![Version](https://img.shields.io/badge/Version-2.1-blue)]()

### 🖥️ Supported Platforms

[![Windows](https://img.shields.io/badge/Windows-✓-0078D6?logo=windows&logoColor=white)]() [![Linux](https://img.shields.io/badge/Linux-✓-FCC624?logo=linux&logoColor=black)]() [![macOS](https://img.shields.io/badge/macOS-✓-000000?logo=apple&logoColor=white)]() [![Ubuntu](https://img.shields.io/badge/Ubuntu-✓-E95420?logo=ubuntu&logoColor=white)]() [![Debian](https://img.shields.io/badge/Debian-✓-A81D33?logo=debian&logoColor=white)]() [![Fedora](https://img.shields.io/badge/Fedora-✓-294172?logo=fedora&logoColor=white)]()

---

### 📸 Screenshots

<table>
  <tr>
    <td align="center"><img src="pic.png" alt="Calculator Screenshot 1" width="400"/></td>
    <td align="center"><img src="pic1.png" alt="Calculator Screenshot 2" width="400"/></td>
  </tr>
</table>

---

## 📋 Overview

Enterprise Calculator is a feature-rich desktop calculator built with **wxPython** and powered by **SymPy's** symbolic algebra engine. It goes far beyond basic arithmetic — offering scientific functions, symbolic calculus (CAS), 2D graphing, programmer mode, statistics, complex number support, unit conversion, and more — all within a polished, themeable GUI.

---

## 🚀 Getting Started

### Prerequisites

- **Python** 3.8 or higher
- **pip** package manager

### Installation

1. **Clone the repository**

```bash
git clone https://github.com/polsoft-IT/enterprise-calculator.git
cd enterprise-calculator
```

2. **Install dependencies**

```bash
pip install wxPython sympy matplotlib
```

3. **Run the application**

```bash
python calculator.py
```

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| wxPython | ≥ 4.2 | GUI framework |
| SymPy | ≥ 1.12 | Symbolic mathematics / CAS engine |
| Matplotlib | ≥ 3.7 | 2D graph plotting |

> All other imports are part of the Python standard library.

---

## 📖 Usage Guide

### Basic Arithmetic

Type expressions directly or use the on-screen buttons. Press **Enter** or click **=** to evaluate.

```
2 + 3 × 5        → 17
(10 + 5) ÷ 3     → 5
```

### Scientific Functions

Switch to **Scientific Mode** via the **View** menu.

```
sin(π/2)          → 1
sqrt(144)         → 12
ln(e)             → 1
```

### CAS (Symbolic Algebra)

Switch to **CAS Mode** for symbolic operations using variable `x`.

```
diff(x^2)         → 2*x
integrate(x^2)    → x**3/3
simplify(x^2 + 2x + 1)  → (x + 1)**2
```

### Variable Assignment

Store values in named variables for reuse:

```
a = 42
b = a × 2        → 84
```

### Complex Numbers

Switch to **Complex Numbers Mode** and use `i` for the imaginary unit.

```
(2 + 3i) × (1 - i)   → 5 + i
```

### Programmer Mode

Bitwise operations in HEX, DEC, OCT, or BIN bases.

```
FF AND 0F         → 0F    (HEX)
1010 XOR 1100     → 0110  (BIN)
NOT 255           → -256  (DEC)
```

### Statistics

Enter values separated by semicolons:

```
Input: 10;20;30;40;50
Mean     → 30
Median   → 30
Std Dev  → 15.811388
```

### Graphing

Type a function of `x` and click **Plot Graph**:

```
sin(x)
x^2 - 4
sqrt(x)
```

---

## 🧩 Plugin System

Place Python files in a `plugins/` directory at the project root. Each plugin must expose a `register_plugin(calculator)` function:

```python
# plugins/my_plugin.py

def register_plugin(calculator):
    """Called on startup. Receives the Calculator instance."""
    calculator.constants["My Constant"] = "1.23456"
```

---

## 💾 Session Management

### Save / Load

**File → Save Session (JSON)** and **File → Load Session (JSON)** persist calculation history and workspace variables.

### Session File Format

```json
{
    "history": ["2 + 3 = 5", "sin(π/2) = 1"],
    "workspace": { "a": "42", "b": "84" }
}
```

---

## 📄 HTML Export

**Tools → Export History to HTML (LaTeX)** — Generates a styled HTML report with MathJax-rendered formulas.

---

## 🎨 Theming

Toggle between **Light** and **Dark** mode via **View → Dark Mode**.

---

## 📁 Project Structure

```
enterprise-calculator/
├── calculator.py          # Main application source
├── plugins/               # Plugin directory (auto-loaded)
├── sessions/              # Saved session files
└── README.md
```

---

## 🗺️ Roadmap

- 3D graphing support
- Matrix operations UI
- Equation solver mode
- Export to PDF
- Multi-language interface

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Open a Pull Request

---

## 📬 Contact

- **Developer:** Sebastian Januchowski
- **Organization:** polsoft.ITS™ Group
- **GitHub:** [github.com/polsoft-IT](https://github.com/polsoft-IT)
- **Email:** polsoft.its@mail.com

---

## 📝 License

© Sebastian Januchowski / polsoft.ITS™ Group. All rights reserved.

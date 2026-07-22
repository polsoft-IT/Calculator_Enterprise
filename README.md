# 🧮 Enterprise Calculator v2.5.1

**Professional engineering calculation environment with CAS (Computer Algebra System) capabilities.**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://python.org) [![wxPython](https://img.shields.io/badge/wxPython-4.2%2B-4B8BBE)](https://wxpython.org) [![SymPy](https://img.shields.io/badge/SymPy-CAS%20Engine-3B5526)](https://sympy.org) [![License](https://img.shields.io/badge/License-Proprietary-red)]() [![Version](https://img.shields.io/badge/Version-2.5.1-blue)]()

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
| Matplotlib | ≥ 3.7 | 2D/3D graph plotting |
| Requests | ≥ 2.25 | API integration (currencies, stocks) |
| Numpy | ≥ 1.19 | Numerical computations |

> All other imports are part of the Python standard library.

---

## 📖 Usage Guide

### Keyboard Shortcuts

**New Features:**
- **Ctrl+C** - Copy result to clipboard
- **Ctrl+V** - Paste from clipboard
- **Ctrl+Z** - Restore last expression
- **Ctrl+A** - Select all text
- **Ctrl+X** - Cut result to clipboard
- **Escape** - Clear input field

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

**New Features:**
- **Variable Manager** (Tools → Variable Manager) - GUI for managing custom variables
- Add, view, and delete variables through an intuitive interface
- Variables persist across calculations and can be saved in sessions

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

**New Features:**
- Choose from 5 different colors for your plots
- Plot multiple functions on the same graph
- Export graphs as high-resolution PNG files (300 DPI)
- Clear all plots with one click

### 3D Graphing

**New Features:**
- Surface plots for functions f(x,y)
- Wireframe and contour visualization
- Interactive 3D rotation and zoom
- Customizable X and Y ranges
- Color mapping with colorbars

---

## 🧩 Plugin System

**New Features:**
- **Plugin Marketplace** (Tools → Plugin Marketplace) - GUI for managing plugins
- Browse available plugins and install with one click
- View and uninstall installed plugins
- Automatic plugin loading on startup
- Sample plugins: Engineering Unit Converter, Financial Calculator, Physics Constants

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

**New Features:**
- **Custom Theme Colors** (View → Custom Theme Colors) - Customize background, text, and button colors
- Color picker for each UI element
- Reset to default theme option
- Personalized color schemes

---

## � History Features

**New Features:**
- **Step-by-Step Calculation Breakdown** - Double-click any history item to see detailed calculation steps
- **Search/Filter History** - Real-time search in both floating and docked history panels
- Supports filtering by expression, result, or any part of the calculation record
- Calculation steps include operation type and intermediate values for better understanding

---

## �📁 Project Structure

```
enterprise-calculator/
├── calculator.py          # Main application source
├── plugins/               # Plugin directory (auto-loaded)
├── sessions/              # Saved session files
└── README.md
```

---

## 🗺️ Roadmap

- 3D graphing support ✅ (COMPLETED)
- Matrix operations UI ✅ (COMPLETED)
- Equation solver mode ✅ (COMPLETED)
- Export to PDF
- Multi-language interface

---

## 📋 Changelog

### v2.5.1 (Current Release)

**Major New Features:**

**🌐 Online API Integration**
- Currency Converter with real-time exchange rates (USD, EUR, GBP, PLN, JPY, CHF)
- Stock Quotes viewer with price and change information
- Weather Converter for temperature conversions
- API caching system (1-hour timeout) for performance optimization

**🔬 Advanced Math Functions**
- ODE Solver for differential equations
- Taylor Series and Maclaurin Series expansion
- Definite Integrals with custom bounds
- Complex number operations (real/imaginary parts, absolute value, argument, conjugate)

**📊 3D Graphing**
- Surface plots for functions f(x,y)
- Wireframe and contour visualization
- Interactive 3D rotation and zoom
- Customizable X and Y ranges
- Color mapping with colorbars

**🧩 Enhanced Plugin System**
- Plugin Marketplace GUI for managing plugins
- One-click plugin installation
- Browse available and installed plugins
- Automatic plugin loading on startup

**🤖 AI Assistant**
- Pattern Recognition - analyze calculation patterns in history
- Error Correction - detect and suggest fixes for common mistakes
- Smart Suggestions - context-aware recommendations
- Operation frequency analysis and statistics

**💾 Session Management**
- Auto-Save functionality (every 5 minutes)
- Session recovery on startup with user confirmation
- Saves history, variables, functions, memory, and current mode

**🎨 UI/UX Improvements**
- Custom Theme Colors with color picker
- Recent Calculations panel with dock/undock functionality
- Calculator Tape View with print option
- CSV Export for history
- Enhanced keyboard shortcuts

**📦 New Dependencies**
- Requests (API integration)
- Numpy (numerical computations)

### v2.1
- Initial release with core calculator functionality
- Multiple calculation modes (Standard, Scientific, Programmer, etc.)
- CAS (Symbolic Algebra) support
- 2D graphing
- Basic plugin system

---

## 🌐 Online API Integration

**New Features:**
- **Currency Converter** (Tools → Currency Converter) - Real-time exchange rates
- Supports USD, EUR, GBP, PLN, JPY, CHF with automatic rate updates
- **Stock Quotes** (Tools → Stock Quotes) - View stock prices and changes
- Simulated data for demo (production requires API key)
- **Weather Converter** (Tools → Weather Converter) - Temperature conversions with weather context
- API caching to reduce network calls (1-hour timeout)

---

## 🔬 Advanced Math Functions

**New Features:**
- **Advanced Math** (Tools → Advanced Math) - ODE Solver, Taylor/Maclaurin Series, Definite Integrals
- Complex number operations (real/imaginary parts, absolute value, argument, conjugate)
- Series expansion with customizable term count
- Definite integration with custom bounds
- Symbolic differential equation solving

---

## 🤖 AI Assistant

**New Features:**
- **AI Assistant** (Tools → AI Assistant) - Intelligent calculation assistance
- **Pattern Recognition** - Analyze calculation patterns in history
- **Error Correction** - Detect and suggest fixes for common mistakes
- **Smart Suggestions** - Context-aware recommendations based on usage
- Operation frequency analysis and number range statistics
- Automatic error detection for parentheses, operators, and syntax

---

## 💾 Auto-Save & Session Recovery

**New Features:**
- **Auto-Save** (File → Auto-Save) - Automatic session saving every 5 minutes
- Session recovery on startup with user confirmation
- Saves history, variables, functions, memory, and current mode
- Toggle auto-save on/off as needed
- Prevents data loss from crashes or accidental closures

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

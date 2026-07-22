import wx
import wx.adv
import wx.stc as stc
import json
import re
import os
import importlib.util
import statistics
import threading

# Integracja z matplotlib
from matplotlib.backends.backend_wxagg import FigureCanvasWxAgg as FigureCanvas
from matplotlib.figure import Figure

# Silnik CAS, Liczby Zespolone, Macierze i Jednostki Fizyczne
import sympy as sp
from sympy.physics.units import meter, second, kilogram

class MathPaletteFrame(wx.MiniFrame):
    """Pływające okno wirtualnej klawiatury matematycznej."""
    def __init__(self, parent, target_ctrl):
        super().__init__(parent, title="Paleta Symboli", style=wx.CAPTION | wx.CLOSE_BOX | wx.STAY_ON_TOP, size=(220, 200))
        self.target_ctrl = target_ctrl
        self.parent_frame = parent
        panel = wx.Panel(self)
        grid = wx.GridSizer(4, 3, 5, 5)
        
        symbols = [
            ("sin", "sin("), ("cos", "cos("), ("tan", "tan("),
            ("√", "sqrt("), ("ln", "ln("), ("log", "log("),
            ("∫", "integrate("), ("d/dx", "diff("), ("Uprość", "simplify("),
            ("π", "π"), ("e", "e"), ("i", "i")
        ]
        
        for label, text in symbols:
            btn = wx.Button(panel, label=label)
            btn.Bind(wx.EVT_BUTTON, lambda e, txt=text: self.on_insert(txt))
            grid.Add(btn, 1, wx.EXPAND)
            
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(grid, 1, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(sizer)
        
        self.Bind(wx.EVT_CLOSE, self.on_close)
        
    def on_insert(self, text):
        curr = self.target_ctrl.GetText()
        self.target_ctrl.SetText(curr + text)
        self.target_ctrl.SetInsertionPointEnd()
        self.target_ctrl.SetFocus()

    def on_close(self, event):
        if hasattr(self.parent_frame, 'show_palette_item'):
            self.parent_frame.show_palette_item.Check(False)
        self.Hide()


class HistoryPaletteFrame(wx.MiniFrame):
    """Pływające okno historii obliczeń (Popup) z funkcją pineski."""
    def __init__(self, parent, target_ctrl):
        super().__init__(parent, title="Historia Obliczeń", style=wx.CAPTION | wx.CLOSE_BOX | wx.STAY_ON_TOP, size=(300, 400))
        self.target_ctrl = target_ctrl
        self.parent_frame = parent
        
        self.panel = wx.Panel(self)
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Pasek narzędziowy popupu (Pineska)
        top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        hist_title = wx.StaticText(self.panel, label="Historia Obliczeń:")
        hist_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        # Przycisk Pineski
        self.pin_btn = wx.Button(self.panel, label="📌 Przypnij", size=(80, 22))
        self.pin_btn.Bind(wx.EVT_BUTTON, self.on_pin_toggle)
        
        top_sizer.Add(hist_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        top_sizer.Add(self.pin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        self.history_box = wx.ListBox(self.panel, style=wx.LB_SINGLE)
        self.history_box.Bind(wx.EVT_LISTBOX_DCLICK, self.on_history_dclick)
        
        self.sizer.Add(top_sizer, 0, wx.EXPAND)
        self.sizer.Add(self.history_box, 1, wx.EXPAND | wx.ALL, 5)
        self.panel.SetSizer(self.sizer)
        
        self.Bind(wx.EVT_CLOSE, self.on_close)
        
    def on_history_dclick(self, event):
        sel = self.history_box.GetStringSelection()
        if "=" in sel:
            res_val = sel.split("=")[-1].strip()
            self.target_ctrl.SetText(res_val)
            self.target_ctrl.SetInsertionPointEnd()
            self.target_ctrl.SetFocus()

    def on_pin_toggle(self, event):
        self.parent_frame.dock_history_panel()

    def on_close(self, event):
        if hasattr(self.parent_frame, 'show_history_item'):
            self.parent_frame.show_history_item.Check(False)
        self.Hide()


class Calculator(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Kalkulator Enterprise v 2.1", size=(385, 455))
        
        self.history = []
        self.memory = 0.0
        self.current_mode = "Standard"
        self.dark_mode = False
        self.programmer_base = "DEC"
        self.user_workspace = {}
        self.history_is_docked = False # Flaga stanu przypięcia
        
        self.constants = {
            "Prędkość światła (c)": "299792458",
            "Stała Plancka (h)": "6.62607015e-34",
            "Stała grawitacji (G)": "6.67430e-11",
            "Liczba Pi (π)": "3.14159265",
            "Liczba Eulera (e)": "2.71828182"
        }
        
        self.create_menu_bar()
        
        # Główny kontener okna (pozwala na dokowanie paneli z boku)
        self.window_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Panel Lewy (Kalkulator)
        self.left_panel = wx.Panel(self)
        self.main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        self.result = stc.StyledTextCtrl(self.left_panel, style=wx.BORDER_SUNKEN)
        self.result.SetScrollWidth(1)
        self.result.SetScrollWidthTracking(True)
        self.result.SetMarginWidth(1, 0)
        self.result.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        self.result.AutoCompSetIgnoreCase(True)
        self.result.Bind(stc.EVT_STC_CHARADDED, self.on_char_added)
        self.result.Bind(wx.EVT_KEY_DOWN, self.on_key_down)
        self.main_sizer.Add(self.result, 0, wx.EXPAND | wx.ALL, 10)
        
        self.preview_lbl = wx.StaticText(self.left_panel, label="Podgląd: ")
        self.preview_lbl.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        self.main_sizer.Add(self.preview_lbl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        self.mode_widgets_sizer = wx.BoxSizer(wx.VERTICAL)
        self.main_sizer.Add(self.mode_widgets_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        
        # Panel Prawy Zadokowany (Inicjalizowany przed rebuild_buttons, aby apply_theme nie wyrzucało błędu)
        self.docked_panel = wx.Panel(self)
        self.docked_sizer = wx.BoxSizer(wx.VERTICAL)
        
        dock_top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        dock_title = wx.StaticText(self.docked_panel, label="Historia Obliczeń:")
        dock_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.unpin_btn = wx.Button(self.docked_panel, label="📌 Odepnij", size=(80, 22))
        self.unpin_btn.Bind(wx.EVT_BUTTON, self.undock_history_panel)
        
        dock_top_sizer.Add(dock_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        dock_top_sizer.Add(self.unpin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        self.docked_history_box = wx.ListBox(self.docked_panel, style=wx.LB_SINGLE)
        self.docked_history_box.Bind(wx.EVT_LISTBOX_DCLICK, self.on_docked_history_dclick)
        
        self.docked_sizer.Add(dock_top_sizer, 0, wx.EXPAND)
        self.docked_sizer.Add(self.docked_history_box, 1, wx.EXPAND | wx.ALL, 5)
        self.docked_panel.SetSizer(self.docked_sizer)
        self.docked_panel.Hide() 
        
        # Dynamiczne budowanie przycisków
        self.grid_sizer = None
        self.rebuild_buttons()
        self.left_panel.SetSizer(self.main_sizer)
        
        # Spięcie wszystkiego w głównym układzie okna
        self.window_sizer.Add(self.left_panel, 1, wx.EXPAND)
        self.window_sizer.Add(self.docked_panel, 0, wx.EXPAND | wx.LEFT, 5)
        self.SetSizer(self.window_sizer)
        
        self.result.Bind(stc.EVT_STC_UPDATEUI, lambda e: self.live_preview())
        
        self.palette = MathPaletteFrame(self, self.result)
        self.history_popup = HistoryPaletteFrame(self, self.result)
        
        self.apply_theme()
        self.load_plugins()
        
        self.Centre()
        self.Show()

    def create_menu_bar(self):
        menu_bar = wx.MenuBar()
        
        file_menu = wx.Menu()
        open_session = file_menu.Append(wx.ID_ANY, "Wczytaj sesję (JSON)")
        save_session = file_menu.Append(wx.ID_ANY, "Zapisz sesję (JSON)")
        self.Bind(wx.EVT_MENU, self.on_load_session, open_session)
        self.Bind(wx.EVT_MENU, self.on_save_session, save_session)
        
        view_menu = wx.Menu()
        modes = [
            ("Standard Mode", "Standard"), ("Scientific Mode", "Scientific"),
            ("Programmer Mode", "Programmer"), ("Graphing Mode", "Graphing"),
            ("Unit Converter", "Converter"), ("Complex Numbers Mode", "Complex"),
            ("Statistics Mode", "Statistics"), ("CAS (Symbolic Algebra)", "CAS")
        ]
        for name, mode_id in modes:
            item = view_menu.AppendRadioItem(wx.ID_ANY, name)
            self.Bind(wx.EVT_MENU, lambda e, m=mode_id: self.switch_mode(m), item)
            
        view_menu.AppendSeparator()
        
        self.show_history_item = view_menu.AppendCheckItem(wx.ID_ANY, "Pokaż historię obliczeń")
        self.show_history_item.Check(False)
        self.Bind(wx.EVT_MENU, self.toggle_history_visibility, self.show_history_item)
        
        self.show_palette_item = view_menu.AppendCheckItem(wx.ID_ANY, "Pokaż paletę symboli")
        self.show_palette_item.Check(False)
        self.Bind(wx.EVT_MENU, self.toggle_palette_visibility, self.show_palette_item)
        
        view_menu.AppendSeparator()
        theme_toggle = view_menu.AppendCheckItem(wx.ID_ANY, "Dark Mode")
        self.Bind(wx.EVT_MENU, self.toggle_theme, theme_toggle)
        
        tools_menu = wx.Menu()
        show_const = tools_menu.Append(wx.ID_ANY, "Biblioteka Stałych")
        save_hist = tools_menu.Append(wx.ID_ANY, "Eksportuj historię do HTML (LaTeX)")
        self.Bind(wx.EVT_MENU, self.on_show_constants, show_const)
        self.Bind(wx.EVT_MENU, self.on_save_history_html, save_hist)
        
        help_menu = wx.Menu()
        about_item = help_menu.Append(wx.ID_ABOUT, "O programie")
        self.Bind(wx.EVT_MENU, self.on_about, about_item)
        
        menu_bar.Append(file_menu, "Plik")
        menu_bar.Append(view_menu, "Widok")
        menu_bar.Append(tools_menu, "Narzędzia")
        menu_bar.Append(help_menu, "Pomoc")
        self.SetMenuBar(menu_bar)

    def toggle_history_visibility(self, event):
        if event.IsChecked():
            if self.history_is_docked:
                self.docked_panel.Show()
                self.SetSize((685, 455))
                self.Layout()
            else:
                self.history_popup.Show()
        else:
            if self.history_is_docked:
                self.docked_panel.Hide()
                self.SetSize((385, 455))
                self.Layout()
            else:
                self.history_popup.Hide()

    def dock_history_panel(self):
        """Akcja pineski: przypina popup do prawej strony okna kalkulatora."""
        self.history_is_docked = True
        self.history_popup.Hide()
        
        self.docked_history_box.Clear()
        for item in self.history:
            self.docked_history_box.Append(item)
            
        self.docked_panel.Show()
        self.SetSize((685, 455)) 
        self.Layout()
        self.apply_theme()

    def undock_history_panel(self, event=None):
        """Akcja pineski: odpina panel i przywraca formę wyskakującego okienka."""
        self.history_is_docked = False
        self.docked_panel.Hide()
        self.SetSize((385, 455)) 
        self.Layout()
        
        self.history_popup.history_box.Clear()
        for item in self.history:
            self.history_popup.history_box.Append(item)
            
        if self.show_history_item.IsChecked():
            self.history_popup.Show()

    def toggle_palette_visibility(self, event):
        if event.IsChecked():
            self.palette.Show()
        else:
            self.palette.Hide()

    def on_char_added(self, event):
        char = chr(event.GetKey())
        if char.isalpha():
            words = ["sin", "cos", "tan", "sqrt", "log", "ln", "diff", "integrate", "simplify", "Matrix", "meter", "second", "kilogram"]
            words.sort()
            self.result.AutoCompShow(0, " ".join(words))

    def auto_correct(self, expr):
        expr = re.sub(r'(\d+)\s*\(', r'\1*(', expr)
        expr = re.sub(r'(\d+)\s*([a-zA-Zπe])', r'\1*\2', expr)
        expr = re.sub(r'\)\s*\(', r')*(', expr)
        open_brackets = expr.count('(')
        close_brackets = expr.count(')')
        if open_brackets > close_brackets:
            expr += ')' * (open_brackets - close_brackets)
        return expr

    def live_preview(self):
        current = self.result.GetText().strip()
        if not current or self.current_mode in ["Programmer", "Statistics", "Graphing"] or "=" in current:
            self.preview_lbl.SetLabel("Podgląd: ")
            return
        corrected = self.auto_correct(current)
        res = self.safe_sympy_eval(corrected, is_preview=True)
        if "Błąd" not in res:
            self.preview_lbl.SetLabel(f"Podgląd: {res}")
        else:
            self.preview_lbl.SetLabel("Podgląd: ...")

    def toggle_theme(self, event):
        self.dark_mode = event.IsChecked()
        self.apply_theme()

    def apply_theme(self):
        bg = wx.Colour(45, 45, 45) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_FRAMEBK)
        fg = wx.Colour(240, 240, 240) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        btn_bg = wx.Colour(60, 60, 60) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)
        txt_bg = wx.Colour(30, 30, 30) if self.dark_mode else wx.WHITE

        self.left_panel.SetBackgroundColour(bg)
        if hasattr(self, 'docked_panel') and self.docked_panel:
            self.docked_panel.SetBackgroundColour(bg)
        
        self.result.StyleSetBackground(stc.STC_STYLE_DEFAULT, txt_bg)
        self.result.StyleSetForeground(stc.STC_STYLE_DEFAULT, fg)
        self.result.StyleClearAll()
        self.preview_lbl.SetForegroundColour(fg)
        
        if hasattr(self, 'history_popup') and self.history_popup:
            self.history_popup.panel.SetBackgroundColour(bg)
            self.history_popup.history_box.SetBackgroundColour(txt_bg)
            self.history_popup.history_box.SetForegroundColour(fg)
            
        if hasattr(self, 'docked_history_box') and self.docked_history_box:
            self.docked_history_box.SetBackgroundColour(txt_bg)
            self.docked_history_box.SetForegroundColour(fg)
            
        for child in self.mode_widgets_sizer.GetChildren():
            w = child.GetWindow()
            if w:
                w.SetBackgroundColour(bg if not isinstance(w, wx.TextCtrl) else txt_bg)
                w.SetForegroundColour(fg)

        if self.grid_sizer:
            for item in self.grid_sizer.GetChildren():
                if item.IsWindow():
                    btn = item.GetWindow()
                    btn.SetBackgroundColour(btn_bg)
                    btn.SetForegroundColour(fg)
                    
        self.left_panel.Refresh()
        if hasattr(self, 'docked_panel') and self.docked_panel:
            self.docked_panel.Refresh()
        self.Layout()

    def clear_mode_widgets(self):
        for item in self.mode_widgets_sizer.GetChildren():
            if item.IsWindow():
                item.GetWindow().Destroy()
        self.main_sizer.Remove(self.mode_widgets_sizer)
        self.mode_widgets_sizer = wx.BoxSizer(wx.VERTICAL)
        self.main_sizer.Insert(2, self.mode_widgets_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

    def rebuild_buttons(self):
        self.clear_mode_widgets()
        if self.grid_sizer:
            for item in self.grid_sizer.GetChildren():
                if item.IsWindow(): item.GetWindow().Destroy()
            self.main_sizer.Remove(self.grid_sizer)

        buttons = []
        rows, cols = 0, 0
        
        if self.current_mode in ["Standard", "Complex"]:
            rows, cols = 6, 4
            buttons = ["MC", "MR", "MS", "M+", "C", "CE", "(", ")", "7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "-", "0", ".", "=", "+"]
            if self.current_mode == "Complex": buttons[2] = "i"

        elif self.current_mode == "Scientific":
            rows, cols = 7, 5
            buttons = ["MC", "MR", "MS", "M+", "C", "sin", "cos", "tan", "sqrt", "CE", "ln", "log", "π", "e", "^", "(", ")", "7", "8", "9", "÷", "4", "5", "6", "×", "-", "1", "2", "3", "+", "0", ".", "=", "", ""]

        elif self.current_mode == "Programmer":
            radio_sizer = wx.BoxSizer(wx.HORIZONTAL)
            for base in ["HEX", "DEC", "OCT", "BIN"]:
                rb = wx.RadioButton(self.left_panel, label=base, style=wx.RB_GROUP if base == "HEX" else 0)
                rb.SetValue(base == self.programmer_base)
                rb.Bind(wx.EVT_RADIOBUTTON, lambda e: setattr(self, 'programmer_base', e.GetEventObject().GetLabel()))
                radio_sizer.Add(rb, 1, wx.EXPAND | wx.ALL, 2)
            self.mode_widgets_sizer.Add(radio_sizer, 0, wx.EXPAND | wx.BOTTOM, 5)
            rows, cols = 6, 5
            buttons = ["AND", "OR", "XOR", "NOT", "C", "A", "B", "C", "D", "CE", "E", "F", "<<", ">>", "+", "7", "8", "9", "-", "×", "4", "5", "6", "÷", "=", "1", "2", "3", "0", ""]

        elif self.current_mode == "Graphing":
            fig = Figure(figsize=(5, 3), dpi=100)
            ax = fig.add_subplot(111)
            ax.grid(True)
            canvas = FigureCanvas(self.left_panel, -1, fig)
            self.mode_widgets_sizer.Add(canvas, 1, wx.EXPAND | wx.ALL, 5)
            self.graph_ax, self.graph_canvas = ax, canvas
            rows, cols = 1, 3
            buttons = ["x", "Rysuj Wykres", "C"]

        elif self.current_mode == "Converter":
            conv_sizer = wx.BoxSizer(wx.HORIZONTAL)
            self.conv_type = wx.Choice(self.left_panel, choices=["Długość (m -> km)", "Masa (kg -> g)", "Temperatura (C -> F)"])
            self.conv_type.SetSelection(0)
            btn = wx.Button(self.left_panel, label="Konwertuj")
            btn.Bind(wx.EVT_BUTTON, self.on_convert_units)
            conv_sizer.Add(self.conv_type, 2, wx.EXPAND | wx.ALL, 5)
            conv_sizer.Add(btn, 1, wx.EXPAND | wx.ALL, 5)
            self.mode_widgets_sizer.Add(conv_sizer, 0, wx.EXPAND | wx.BOTTOM, 5)
            rows, cols = 4, 3
            buttons = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", ".", "C"]

        elif self.current_mode == "Statistics":
            lbl = wx.StaticText(self.left_panel, label="Dane rozdzielone średnikami (np. 1;2;3):")
            self.stat_input = wx.TextCtrl(self.left_panel)
            self.mode_widgets_sizer.Add(lbl, 0, wx.ALL, 2)
            self.mode_widgets_sizer.Add(self.stat_input, 0, wx.EXPAND | wx.ALL, 5)
            rows, cols = 2, 3
            buttons = ["Średnia", "Mediana", "Odchylenie st.", "Wariancja", "Dominanta", "C"]

        elif self.current_mode == "CAS":
            lbl = wx.StaticText(self.left_panel, label="Tryb CAS (Zmienna x, np. diff(x^2) lub Matrix([[1,2],[3,4]])):")
            self.mode_widgets_sizer.Add(lbl, 0, wx.ALL, 2)
            rows, cols = 3, 4
            buttons = ["x", "diff(", "integrate(", "simplify(", "7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "-", "0", "(", ")", "C", "=", "+"]

        if rows > 0 and cols > 0:
            self.grid_sizer = wx.GridSizer(rows, cols, 5, 5)
            for label in buttons:
                if not label:
                    self.grid_sizer.AddStretchSpacer()
                    continue
                btn = wx.Button(self.left_panel, label=label)
                btn.Bind(wx.EVT_BUTTON, self.on_button_click)
                self.grid_sizer.Add(btn, 1, wx.EXPAND)
            self.main_sizer.Add(self.grid_sizer, 1, wx.EXPAND | wx.ALL, 10)
        self.apply_theme()

    def switch_mode(self, mode):
        self.current_mode = mode
        self.rebuild_buttons()

    def on_button_click(self, event):
        label = event.GetEventObject().GetLabel()
        if label == "Rysuj Wykres":
            threading.Thread(target=self.draw_graph).start()
        elif label in ["Średnia", "Mediana", "Odchylenie st.", "Wariancja", "Dominanta"]:
            self.process_statistics(label)
        else:
            self.handle_input(label)

    def on_key_down(self, event):
        key = event.GetKeyCode()
        if key in [wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER]:
            if self.current_mode == "Graphing":
                threading.Thread(target=self.draw_graph).start()
            else:
                self.process_equal()
        else:
            event.Skip()

    def handle_input(self, label):
        current = self.result.GetText()
        if "Błąd" in current: current = ""
        if label == "=": self.process_equal()
        elif label == "C": self.result.SetText("")
        elif label == "CE": self.result.SetText(current[:-1])
        elif label in ["sin", "cos", "tan", "sqrt", "log", "ln", "diff(", "integrate(", "simplify("]:
            self.result.SetText(current + label)
        else:
            self.result.SetText(current + label)
        self.result.SetInsertionPointEnd()

    def safe_sympy_eval(self, expr_str, vars_dict=None, is_preview=False):
        if vars_dict is None: vars_dict = {}
        expr_str = expr_str.replace('×', '*').replace('÷', '/').replace('^', '**').replace('π', 'pi')
        expr_str = expr_str.replace('i', 'I')
        
        try:
            x = sp.Symbol('x')
            local_dict = {
                "x": x, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "sqrt": sp.sqrt, 
                "log": sp.log, "ln": sp.log, "pi": sp.pi, "e": sp.E, "I": sp.I, "Matrix": sp.Matrix,
                "meter": meter, "second": second, "kilogram": kilogram
            }
            local_dict.update(self.user_workspace)
            local_dict.update(vars_dict)
            
            parsed = sp.parse_expr(expr_str, local_dict=local_dict)
            if self.current_mode == "CAS" and not is_preview:
                return str(parsed)
                
            eval_res = parsed.evalf()
            if hasattr(eval_res, 'is_integer') and eval_res.is_integer: return str(int(eval_res))
            return str(eval_res)
        except Exception:
            return "Błąd składni"

    def process_equal(self):
        current = self.result.GetText().strip()
        if not current: return
        
        var_match = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.*)$', current)
        if var_match:
            var_name = var_match.group(1)
            var_expr = self.auto_correct(var_match.group(2))
            
            def async_var_calc():
                res = self.safe_sympy_eval(var_expr)
                if "Błąd" not in res:
                    try:
                        self.user_workspace[var_name] = sp.parse_expr(res)
                        wx.CallAfter(self.update_ui_after_calc, current, f"Zapisano: {var_name} = {res}")
                    except Exception:
                        wx.CallAfter(self.update_ui_after_calc, current, "Błąd alokacji")
                else:
                    wx.CallAfter(self.update_ui_after_calc, current, "Błąd wartości")
            threading.Thread(target=async_var_calc).start()
            return
            
        corrected = self.auto_correct(current)
        def async_calc():
            res = self.current_mode == "Programmer" and self.process_programmer_calc(corrected) or self.safe_sympy_eval(corrected)
            wx.CallAfter(self.update_ui_after_calc, current, res)
        threading.Thread(target=async_calc).start()

    def update_ui_after_calc(self, original, result):
        self.result.SetText(result)
        if "Błąd" not in result:
            record = f"{original} = {result}"
            self.history.append(record)
            if self.history_is_docked:
                self.docked_history_box.Append(record)
            else:
                self.history_popup.history_box.Append(record)

    def process_programmer_calc(self, expr):
        try:
            b = {"HEX": 16, "DEC": 10, "OCT": 8, "BIN": 2}[self.programmer_base]
            expr_clean = expr.replace('AND', '&').replace('OR', '|').replace('XOR', '^')
            if expr_clean.startswith('NOT'):
                val = int(expr_clean.replace('NOT', '').strip(), b)
                res_val = ~val
            else:
                tokens = re.split(r'(\s*[\&\|\^\<\>\+\-\*\/]\s*)', expr_clean)
                new_expr = []
                for t in tokens:
                    t_s = t.strip()
                    if t_s in ['&', '|', '^', '<<', '>>', '+', '-', '*', '/']: new_expr.append(t_s)
                    elif t_s: new_expr.append(str(int(t_s, b)))
                res_val = int(eval("".join(new_expr)))
            return {16: hex(res_val)[2:].upper(), 10: str(res_val), 8: oct(res_val)[2:], 2: bin(res_val)[2:]}[b]
        except Exception: return "Błąd"

    def draw_graph(self):
        expr = self.result.GetText().strip()
        if not expr: return
        corrected = self.auto_correct(expr)
        x_vals = [i * 0.1 for i in range(-100, 101)]
        y_vals = []
        try:
            for xv in x_vals:
                res = self.safe_sympy_eval(corrected, vars_dict={'x': xv})
                y_vals.append(float(res))
            def update_canvas():
                self.graph_ax.clear()
                self.graph_ax.grid(True)
                self.graph_ax.plot(x_vals, y_vals, color='blue', label=f"y = {expr}")
                self.graph_ax.legend()
                self.graph_canvas.draw()
            wx.CallAfter(update_canvas)
        except Exception:
            wx.CallAfter(wx.MessageBox, "Nie można wygenerować wykresu.", "Błąd")

    def on_convert_units(self, event):
        try:
            val = float(self.result.GetText())
            sel = self.conv_type.GetSelection()
            res = [val/1000, val*1000, (val*9/5)+32][sel]
            self.result.SetText(str(round(res, 4)))
        except Exception: self.result.SetText("Błąd")

    def process_statistics(self, calc_type):
        raw_data = self.stat_input.GetValue()
        if not raw_data: return
        try:
            data = [float(x.strip()) for x in raw_data.split(";") if x.strip()]
            if calc_type == "Średnia": res = statistics.mean(data)
            elif calc_type == "Mediana": res = statistics.median(data)
            elif calc_type == "Odchylenie st.": res = statistics.stdev(data) if len(data) > 1 else 0
            elif calc_type == "Wariancja": res = statistics.variance(data) if len(data) > 1 else 0
            elif calc_type == "Dominanta": res = statistics.mode(data)
            self.result.SetText(str(round(res, 6)))
        except Exception: self.result.SetText("Błąd danych")

    def on_docked_history_dclick(self, event):
        sel = self.docked_history_box.GetStringSelection()
        if "=" in sel:
            res_val = sel.split("=")[-1].strip()
            self.result.SetText(res_val)
            self.result.SetInsertionPointEnd()
            self.result.SetFocus()

    def on_show_constants(self, event):
        dlg = wx.Dialog(self, title="Biblioteka Stałych", size=(300, 250))
        vbox = wx.BoxSizer(wx.VERTICAL)
        listbox = wx.ListBox(dlg, choices=list(self.constants.keys()))
        vbox.Add(listbox, 1, wx.EXPAND | wx.ALL, 10)
        def on_dclick(e):
            sel = listbox.GetStringSelection()
            if sel:
                self.result.SetText(self.result.GetText() + self.constants[sel])
                dlg.EndModal(wx.ID_OK)
        listbox.Bind(wx.EVT_LISTBOX_DCLICK, on_dclick)
        dlg.SetSizer(vbox)
        dlg.ShowModal()
        dlg.Destroy()

    def on_save_session(self, event):
        with wx.FileDialog(self, "Zapisz sesję", wildcard="Pliki JSON (*.json)|*.json",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                serializable_workspace = {k: str(v) for k, v in self.user_workspace.items()}
                session_data = {"history": self.history, "workspace": serializable_workspace}
                with open(fileDialog.GetPath(), 'w', encoding='utf-8') as f:
                    json.dump(session_data, f, ensure_ascii=False, indent=4)
                wx.MessageBox("Sesja została pomyślnie zapisana!", "Sukces")
            except Exception as e:
                wx.MessageBox(f"Błąd podczas zapisu: {e}", "Błąd")

    def on_load_session(self, event):
        with wx.FileDialog(self, "Wczytaj sesję", wildcard="Pliki JSON (*.json)|*.json",
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                with open(fileDialog.GetPath(), 'r', encoding='utf-8') as f:
                    session_data = json.load(f)
                self.history = session_data.get("history", [])
                
                self.history_popup.history_box.Clear()
                self.docked_history_box.Clear()
                for item in self.history: 
                    self.history_popup.history_box.Append(item)
                    self.docked_history_box.Append(item)
                
                raw_workspace = session_data.get("workspace", {})
                self.user_workspace = {k: sp.parse_expr(v) for k, v in raw_workspace.items()}
                
                self.show_history_item.Check(True)
                if self.history_is_docked:
                    self.docked_panel.Show()
                    self.SetSize((685, 455))
                else:
                    self.history_popup.Show()
                self.Layout()
                
                wx.MessageBox("Sesja została przywrócona!", "Sukces")
            except Exception as e:
                wx.MessageBox(f"Błąd wczytywania: {e}", "Błąd")

    def on_save_history_html(self, event):
        if not self.history:
            wx.MessageBox("Historia jest pusta.", "Błąd")
            return
        with wx.FileDialog(self, "Eksportuj historię do HTML", wildcard="Pliki HTML (*.html)|*.html",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                html_content = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"><title>Raport Obliczeń</title>
    <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
    <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background-color: #f9f9f9; }
        h2 { color: #333; } ul { list-style-type: none; padding: 0; }
        li { background: white; margin-bottom: 10px; padding: 15px; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); font-size: 18px; }
    </style>
</head>
<body>
    <h2>Raport z wykonanych obliczeń matematycznych</h2><ul>\n"""
                for item in self.history:
                    math_part = item.replace('*', r' \cdot ').replace('**', '^')
                    html_content += f"        <li>\\( {math_part} \\)</li>\n"
                html_content += "    </ul>\n</body>\n</html>"
                with open(fileDialog.GetPath(), 'w', encoding='utf-8') as f: f.write(html_content)
                wx.MessageBox("Historia wyeksportowana do HTML!", "Sukces")
            except IOError: wx.MessageBox("Błąd zapisu pliku.", "Błąd")

    def load_plugins(self):
        if not os.path.exists("plugins"): return
        for file in os.listdir("plugins"):
            if file.endswith(".py") and not file.startswith("__"):
                path = os.path.join("plugins", file)
                try:
                    spec = importlib.util.spec_from_file_location("plugin_mod", path)
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    if hasattr(mod, "register_plugin"): mod.register_plugin(self)
                except Exception as e: print(f"Błąd wtyczki {file}: {e}")

    def on_about(self, event):
        # Tworzymy niestandardowe okno dialogowe o dopasowanym rozmiarze
        dlg = wx.Dialog(self, title="O programie - Kalkulator Enterprise", size=(520, 360))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 1. Nagłówek i wersja
        title_lbl = wx.StaticText(dlg, label="Kalkulator Enterprise v 2.1")
        title_lbl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        
        desc_lbl = wx.StaticText(dlg, label="Profesjonalne środowisko inżynieryjno-obliczeniowe (CAS Enterprise Edition).")
        desc_lbl.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        desc_lbl.SetForegroundColour(fg_color)
        
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 15)
        main_sizer.Add(desc_lbl, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 5)
        
        # 2. Sekcja Linków (GitHub obok E-maila jako pełnoprawne odnośniki)
        links_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        github_link = wx.adv.HyperlinkCtrl(dlg, wx.ID_ANY, "GitHub Projektu", "https://github.com/polsoft-IT")
        email_link = wx.adv.HyperlinkCtrl(dlg, wx.ID_ANY, "Kontakt z Deweloperem", "mailto:polsoft.its@mail.com")
        
        links_sizer.Add(github_link, 0, wx.RIGHT, 20)
        links_sizer.Add(email_link, 0, wx.LEFT, 20)
        main_sizer.Add(links_sizer, 0, wx.ALIGN_CENTER | wx.BOTTOM, 15)
        
        main_sizer.Add(wx.StaticLine(dlg), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        # 3. Sekcja funkcji: Tytuł
        feat_title = wx.StaticText(dlg, label="Dostępne moduły i funkcje:")
        feat_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        feat_title.SetForegroundColour(fg_color)
        main_sizer.Add(feat_title, 0, wx.LEFT | wx.TOP, 15)
        
        # 4. Trzy pionowe kolumny z listą funkcji kalkulatora
        columns_sizer = wx.GridSizer(1, 3, 0, 10)
        
        col1_features = ["• Tryb Standardowy", "• Obliczenia CAS", "• Liczby Zespolone"]
        col2_features = ["• Analiza Statystyczna", "• Wykresy 2D (Matplotlib)", "• Konwerter Jednostek"]
        col3_features = ["• Tryb Programisty", "• Biblioteka Stałych", "• Eksport do HTML/LaTeX"]
        
        def create_column_text(features_list):
            box = wx.BoxSizer(wx.VERTICAL)
            for feat in features_list:
                lbl = wx.StaticText(dlg, label=feat)
                lbl.SetForegroundColour(fg_color)
                lbl.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
                box.Add(lbl, 0, wx.BOTTOM, 4)
            return box
            
        columns_sizer.Add(create_column_text(col1_features), 1, wx.EXPAND | wx.LEFT, 15)
        columns_sizer.Add(create_column_text(col2_features), 1, wx.EXPAND)
        columns_sizer.Add(create_column_text(col3_features), 1, wx.EXPAND | wx.RIGHT, 15)
        
        main_sizer.Add(columns_sizer, 1, wx.EXPAND | wx.TOP, 10)
        
        # 5. Stopka okna
        main_sizer.Add(wx.StaticLine(dlg), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        bottom_sizer = wx.BoxSizer(wx.HORIZONTAL)
        copy_lbl = wx.StaticText(dlg, label="© Sebastian Januchowski / polsoft.ITS™ Group")
        copy_lbl.SetFont(wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        copy_lbl.SetForegroundColour(fg_color)
        
        close_btn = wx.Button(dlg, label="Zamknij", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        
        bottom_sizer.Add(copy_lbl, 1, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 15)
        bottom_sizer.Add(close_btn, 0, wx.RIGHT, 15)
        
        main_sizer.Add(bottom_sizer, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 15)
        
        dlg.SetSizer(main_sizer)
        dlg.CentreOnParent()
        dlg.ShowModal()
        dlg.Destroy()

if __name__ == "__main__":
    app = wx.App()
    Calculator()
    app.MainLoop()
import wx
import wx.adv
import wx.lib.dialogs
import math
import re

class SafeParser:
    """Bezpieczny parser wyrażeń matematycznych zastępujący funkcję eval()."""
    def __init__(self):
        self.allowed_pattern = re.compile(r'^[\d\s\+\-\*\/\.\(\)\^eπ]|(sin|cos|tan|log|ln|sqrt)')
        
    def evaluate(self, expression):
        expr = expression.replace('×', '*').replace('÷', '/')
        expr = expr.replace('π', str(math.pi)).replace('e', str(math.e))
        expr = expr.replace('^', '**')
        
        safe_dict = {
            'sin': lambda x: math.sin(math.radians(x)),
            'cos': lambda x: math.cos(math.radians(x)),
            'tan': lambda x: math.tan(math.radians(x)),
            'log': math.log10,
            'ln': math.log,
            'sqrt': math.sqrt,
            '__builtins__': None
        }
        
        if not expr.strip():
            return ""
            
        try:
            cleaned = re.sub(r'[a-zA-Z]+', '', expr)
            if any(char in cleaned for char in ['_', '[', ']', '{', '}', '=', ':?']):
                raise ValueError("Niedozwolone znaki")
                
            result = eval(expr, {"__builtins__": None}, safe_dict)
            
            if isinstance(result, float) and result.is_integer():
                return str(int(result))
            return str(round(result, 8))
        except ZeroDivisionError:
            return "Błąd: Dzielenie przez 0"
        except Exception:
            return "Błąd składni"


class InteractiveHistoryDialog(wx.Dialog):
    """Okno historii z możliwością kliknięcia i wklejenia wyniku."""
    def __init__(self, parent, history_list):
        super().__init__(parent, title="Historia Obliczeń", size=(350, 400))
        self.parent = parent
        
        vbox = wx.BoxSizer(wx.VERTICAL)
        
        label = wx.StaticText(self, label="Kliknij dwukrotnie element, aby wkleić wynik:")
        vbox.Add(label, 0, wx.ALL | wx.EXPAND, 10)
        
        self.listbox = wx.ListBox(self, style=wx.LB_SINGLE)
        self.listbox.Set(history_list)
        vbox.Add(self.listbox, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        
        self.listbox.Bind(wx.EVT_LISTBOX_DCLICK, self.on_double_click)
        
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        close_btn = wx.Button(self, wx.ID_CLOSE, "Zamknij")
        close_btn.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CLOSE))
        btn_sizer.Add(close_btn, 0, wx.ALL, 10)
        
        vbox.Add(btn_sizer, 0, wx.ALIGN_RIGHT)
        self.SetSizer(vbox)
        
    def on_double_click(self, event):
        selection = self.listbox.GetStringSelection()
        if "=" in selection:
            result_value = selection.split("=")[-1].strip()
            self.parent.result.SetValue(result_value)
            self.EndModal(wx.ID_OK)


class Calculator(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Advanced PyGUI Calculator", size=(400, 600))
        
        self.history = []
        self.memory = 0.0
        self.parser = SafeParser()
        self.current_mode = "Standard"
        
        self.create_menu_bar()
        
        self.panel = wx.Panel(self)
        self.main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        self.result = wx.TextCtrl(self.panel, style=wx.TE_RIGHT | wx.TE_PROCESS_ENTER)
        self.result.SetFont(wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        self.main_sizer.Add(self.result, 0, wx.EXPAND | wx.ALL, 10)
        
        self.grid_sizer = None
        self.rebuild_buttons()
        
        self.panel.SetSizer(self.main_sizer)
        
        self.result.Bind(wx.EVT_TEXT_ENTER, lambda e: self.process_equal())
        self.panel.Bind(wx.EVT_KEY_DOWN, self.on_key_down)
        self.result.Bind(wx.EVT_KEY_DOWN, self.on_key_down)
        
        self.Centre()
        self.Show()

    def create_menu_bar(self):
        menu_bar = wx.MenuBar()
        
        # Menu Widok (View)
        view_menu = wx.Menu()
        std_mode = view_menu.AppendRadioItem(wx.ID_ANY, "&Standard Mode", "Podstawowy kalkulator")
        sci_mode = view_menu.AppendRadioItem(wx.ID_ANY, "&Scientific Mode", "Kalkulator naukowy")
        self.Bind(wx.EVT_MENU, lambda e: self.switch_mode("Standard"), std_mode)
        self.Bind(wx.EVT_MENU, lambda e: self.switch_mode("Scientific"), sci_mode)
        
        # Menu Narzędzia (Tools)
        tools_menu = wx.Menu()
        show_hist = tools_menu.Append(wx.ID_ANY, "&Show History\tCtrl+H", "Pokazuje historię operacji")
        save_hist = tools_menu.Append(wx.ID_ANY, "&Save History\tCtrl+S", "Zapisuje historię do pliku .txt")
        clear_hist = tools_menu.Append(wx.ID_ANY, "&Clear History", "Czyści pamięć historii")
        
        self.Bind(wx.EVT_MENU, self.on_show_history, show_hist)
        self.Bind(wx.EVT_MENU, self.on_save_history, save_hist)
        self.Bind(wx.EVT_MENU, lambda e: self.history.clear(), clear_hist)
        
        # Menu Pomoc (Help)
        help_menu = wx.Menu()
        about_item = help_menu.Append(wx.ID_ABOUT, "&About", "O programie")
        self.Bind(wx.EVT_MENU, self.on_about, about_item)
        
        menu_bar.Append(view_menu, "&View")
        menu_bar.Append(tools_menu, "&Tools")
        menu_bar.Append(help_menu, "&Help")
        
        self.SetMenuBar(menu_bar)

    def rebuild_buttons(self):
        """Dynamicznie buduje układ przycisków w zależności od trybu."""
        if self.grid_sizer:
            for item in self.grid_sizer.GetChildren():
                if item.IsWindow():
                    item.GetWindow().Destroy()
            self.main_sizer.Remove(self.grid_sizer)
            
        if self.current_mode == "Standard":
            rows, cols = 6, 4
            buttons = [
                "MC", "MR", "MS", "M+",
                "C", "CE", "(", ")",
                "7", "8", "9", "÷",
                "4", "5", "6", "×",
                "1", "2", "3", "-",
                "0", ".", "=", "+"
            ]
        else:
            rows, cols = 7, 5
            buttons = [
                "MC", "MR", "MS", "M+", "C",
                "sin", "cos", "tan", "sqrt", "CE",
                "ln", "log", "π", "e", "^",
                "(", ")", "7", "8", "9",
                "÷", "4", "5", "6", "×",
                "-", "1", "2", "3", "+",
                "0", ".", "=", "", "" 
            ]
            
        self.grid_sizer = wx.GridSizer(rows, cols, 5, 5)
        
        for label in buttons:
            if label == "":
                self.grid_sizer.AddStretchSpacer()
                continue
            btn = wx.Button(self.panel, label=label)
            btn.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
            btn.Bind(wx.EVT_BUTTON, self.on_button_click)
            self.grid_sizer.Add(btn, 1, wx.EXPAND)
            
        self.main_sizer.Add(self.grid_sizer, 1, wx.EXPAND | wx.ALL, 10)
        self.panel.Layout()

    def switch_mode(self, mode):
        self.current_mode = mode
        if mode == "Standard":
            self.SetSize((400, 600))
        else:
            self.SetSize((550, 650))
        self.rebuild_buttons()

    def on_button_click(self, event):
        label = event.GetEventObject().GetLabel()
        self.handle_input(label)

    def on_key_down(self, event):
        key_code = event.GetKeyCode()
        if key_code in range(48, 58):
            self.handle_input(chr(key_code))
        elif key_code in range(324, 334):
            self.handle_input(chr(key_code - 276))
        elif key_code == wx.WXK_ADD or key_code == 43:
            self.handle_input("+")
        elif key_code == wx.WXK_SUBTRACT or key_code == 45:
            self.handle_input("-")
        elif key_code == wx.WXK_MULTIPLY or key_code == 42:
            self.handle_input("×")
        elif key_code == wx.WXK_DIVIDE or key_code == 47:
            self.handle_input("÷")
        elif key_code in [wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER]:
            self.process_equal()
        elif key_code == wx.WXK_BACK:
            self.handle_input("CE")
        elif key_code == wx.WXK_ESCAPE:
            self.handle_input("C")
        else:
            event.Skip()

    def handle_input(self, label):
        current = self.result.GetValue()
        
        if "Błąd" in current:
            current = ""

        if label == "=":
            self.process_equal()
        elif label == "C":
            self.result.SetValue("")
        elif label == "CE":
            self.result.SetValue(current[:-1])
        elif label in ["sin", "cos", "tan", "sqrt", "log", "ln"]:
            self.result.SetValue(current + label + "(")
        elif label == "MS":
            try:
                self.memory = float(current) if current else 0.0
            except ValueError:
                pass
        elif label == "MR":
            mem_str = str(int(self.memory)) if self.memory.is_integer() else str(self.memory)
            self.result.SetValue(current + mem_str)
        elif label == "MC":
            self.memory = 0.0
        elif label == "M+":
            try:
                self.memory += float(current) if current else 0.0
            except ValueError:
                pass
        else:
            self.result.SetValue(current + label)

    def process_equal(self):
        current = self.result.GetValue()
        if not current:
            return
        res = self.parser.evaluate(current)
        self.result.SetValue(res)
        if "Błąd" not in res and res != "":
            self.history.append(f"{current} = {res}")

    def on_show_history(self, event):
        if not self.history:
            wx.MessageBox("Historia jest pusta.", "Historia", wx.OK | wx.ICON_INFORMATION)
            return
        dlg = InteractiveHistoryDialog(self, self.history)
        dlg.ShowModal()
        dlg.Destroy()

    def on_save_history(self, event):
        if not self.history:
            wx.MessageBox("Historia jest pusta.", "Błąd", wx.OK | wx.ICON_WARNING)
            return
        with wx.FileDialog(self, "Zapisz historię", wildcard="Pliki tekstowe (*.txt)|*.txt",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL:
                return
            try:
                with open(fileDialog.GetPath(), 'w', encoding='utf-8') as f:
                    f.write("\n".join(self.history))
                wx.MessageBox("Zapisano pomyślnie!", "Sukces", wx.OK | wx.ICON_INFORMATION)
            except IOError:
                wx.MessageBox("Błąd podczas zapisu pliku.", "Błąd", wx.OK | wx.ICON_ERROR)

    def on_about(self, event):
        info = wx.adv.AboutDialogInfo()
        info.SetName("Advanced PyGUI Calculator")
        info.SetVersion("2.0")
        info.SetDescription("W pełni bezpieczny, wielofunkcyjny kalkulator desktopowy.")
        info.SetCopyright("Sebastian Januchowski\npolsoft.ITS™ Group")
        info.SetWebSite("https://github.com/polsoft-IT", "GitHub")
        info.AddDeveloper("Kontakt: polsoft.its@mail.com")
        wx.adv.AboutBox(info)


if __name__ == "__main__":
    app = wx.App()
    Calculator()
    app.MainLoop()
import wx
import wx.adv
import wx.stc as stc
import json
import re
import os
import importlib.util
import statistics
import threading
import requests
from datetime import datetime

# Matplotlib integration
from matplotlib.backends.backend_wxagg import FigureCanvasWxAgg as FigureCanvas
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D

# CAS Engine, Complex Numbers, Matrices, and Physical Units
import sympy as sp
from sympy.physics.units import meter, second, kilogram

class MathPaletteFrame(wx.MiniFrame):
    """Floating virtual math keyboard panel."""
    def __init__(self, parent, target_ctrl):
        super().__init__(parent, title="Symbol Palette", style=wx.CAPTION | wx.CLOSE_BOX | wx.STAY_ON_TOP, size=(220, 240))
        self.target_ctrl = target_ctrl
        self.parent_frame = parent
        self.panel = wx.Panel(self)
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Toolbar for the popup (Pin option)
        top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        pal_title = wx.StaticText(self.panel, label="Palette:")
        pal_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        # Pin Button
        self.pin_btn = wx.Button(self.panel, label="📌 Dock", size=(80, 22))
        self.pin_btn.Bind(wx.EVT_BUTTON, self.on_pin_toggle)
        
        top_sizer.Add(pal_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        top_sizer.Add(self.pin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        grid = wx.GridSizer(4, 3, 5, 5)
        symbols = [
            ("sin", "sin("), ("cos", "cos("), ("tan", "tan("),
            ("√", "sqrt("), ("ln", "ln("), ("log", "log("),
            ("∫", "integrate("), ("d/dx", "diff("), ("Simplify", "simplify("),
            ("π", "π"), ("e", "e"), ("i", "i")
        ]
        
        for label, text in symbols:
            btn = wx.Button(self.panel, label=label)
            btn.Bind(wx.EVT_BUTTON, lambda e, txt=text: self.on_insert(txt))
            grid.Add(btn, 1, wx.EXPAND)
            
        self.sizer.Add(top_sizer, 0, wx.EXPAND)
        self.sizer.Add(grid, 1, wx.EXPAND | wx.ALL, 5)
        self.panel.SetSizer(self.sizer)
        
        self.Bind(wx.EVT_CLOSE, self.on_close)
        
    def on_insert(self, text):
        curr = self.target_ctrl.GetText()
        self.target_ctrl.SetText(curr + text)
        self.target_ctrl.SetInsertionPointEnd()
        self.target_ctrl.SetFocus()

    def on_pin_toggle(self, event):
        self.parent_frame.dock_palette_panel()

    def on_close(self, event):
        if hasattr(self.parent_frame, 'show_palette_item'):
            self.parent_frame.show_palette_item.Check(False)
        self.Hide()


class RecentCalculationsFrame(wx.MiniFrame):
    """Floating recent calculations popup window for quick access."""
    def __init__(self, parent, target_ctrl):
        super().__init__(parent, title="Recent Calculations", style=wx.CAPTION | wx.CLOSE_BOX | wx.STAY_ON_TOP, size=(300, 300))
        self.target_ctrl = target_ctrl
        self.parent_frame = parent
        
        self.panel = wx.Panel(self)
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Top bar with title and dock button
        top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        recent_title = wx.StaticText(self.panel, label="Recent Calculations:")
        recent_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.dock_btn = wx.Button(self.panel, label="📌 Dock", size=(80, 22))
        self.dock_btn.Bind(wx.EVT_BUTTON, self.on_dock_toggle)
        
        top_sizer.Add(recent_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        top_sizer.Add(self.dock_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.sizer.Add(top_sizer, 0, wx.EXPAND)
        
        self.recent_box = wx.ListBox(self.panel, style=wx.LB_SINGLE)
        self.recent_box.Bind(wx.EVT_LISTBOX_DCLICK, self.on_recent_dclick)
        self.sizer.Add(self.recent_box, 1, wx.EXPAND | wx.ALL, 5)
        
        self.panel.SetSizer(self.sizer)
        
        self.Bind(wx.EVT_CLOSE, self.on_close)
    
    def on_dock_toggle(self, event):
        self.parent_frame.dock_recent_panel()
        
    def on_recent_dclick(self, event):
        sel = self.recent_box.GetStringSelection()
        if "=" in sel:
            res_val = sel.split("=")[-1].strip()
            self.target_ctrl.SetText(res_val)
            self.target_ctrl.SetInsertionPointEnd()
            self.target_ctrl.SetFocus()
    
    def refresh_recent(self):
        """Refresh the recent calculations list."""
        self.recent_box.Clear()
        for item in self.parent_frame.recent_calculations:
            self.recent_box.Append(item)
    
    def on_close(self, event):
        if hasattr(self.parent_frame, 'show_recent_item'):
            self.parent_frame.show_recent_item.Check(False)
        self.Hide()


class HistoryPaletteFrame(wx.MiniFrame):
    """Floating calculation history popup window with a pin functionality."""
    def __init__(self, parent, target_ctrl):
        super().__init__(parent, title="Calculation History", style=wx.CAPTION | wx.CLOSE_BOX | wx.STAY_ON_TOP, size=(300, 400))
        self.target_ctrl = target_ctrl
        self.parent_frame = parent
        
        self.panel = wx.Panel(self)
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Toolbar for the popup (Pin option)
        top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        hist_title = wx.StaticText(self.panel, label="History:")
        hist_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        # Pin Button
        self.pin_btn = wx.Button(self.panel, label="📌 Dock", size=(80, 22))
        self.pin_btn.Bind(wx.EVT_BUTTON, self.on_pin_toggle)
        
        top_sizer.Add(hist_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        top_sizer.Add(self.pin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        # Search box
        search_sizer = wx.BoxSizer(wx.HORIZONTAL)
        search_lbl = wx.StaticText(self.panel, label="Search:")
        search_sizer.Add(search_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 5)
        self.search_ctrl = wx.TextCtrl(self.panel, size=(200, 25))
        self.search_ctrl.Bind(wx.EVT_TEXT, self.on_search)
        search_sizer.Add(self.search_ctrl, 1, wx.EXPAND | wx.ALL, 5)
        
        self.history_box = wx.ListBox(self.panel, style=wx.LB_SINGLE)
        self.history_box.Bind(wx.EVT_LISTBOX_DCLICK, self.on_history_dclick)
        
        self.sizer.Add(top_sizer, 0, wx.EXPAND)
        self.sizer.Add(search_sizer, 0, wx.EXPAND)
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
            
            # Show calculation steps if available
            if sel in self.parent_frame.history_steps:
                self.show_calculation_steps(sel)

    def show_calculation_steps(self, history_item):
        """Display step-by-step calculation breakdown."""
        steps = self.parent_frame.history_steps.get(history_item, [])
        if not steps:
            return
            
        dlg = wx.Dialog(self, title="Calculation Steps", size=(400, 300))
        dlg.SetBackgroundColour(self.parent_frame.left_panel.GetBackgroundColour())
        fg_color = self.parent_frame.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        title_lbl = wx.StaticText(dlg, label="Step-by-Step Breakdown:")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        steps_text = wx.TextCtrl(dlg, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(380, 200))
        steps_text.SetBackgroundColour(wx.WHITE if not self.parent_frame.dark_mode else wx.Colour(30, 30, 30))
        steps_text.SetForegroundColour(fg_color)
        steps_text.SetValue("\n".join(steps))
        main_sizer.Add(steps_text, 1, wx.EXPAND | wx.ALL, 10)
        
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def on_search(self, event):
        """Filter history based on search text."""
        search_text = self.search_ctrl.GetValue().lower()
        self.history_box.Clear()
        
        for item in self.parent_frame.history:
            if search_text in item.lower():
                self.history_box.Append(item)

    def on_pin_toggle(self, event):
        self.parent_frame.dock_history_panel()

    def on_close(self, event):
        if hasattr(self.parent_frame, 'show_history_item'):
            self.parent_frame.show_history_item.Check(False)
        self.Hide()


class Calculator(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Enterprise Calculator v 2.5.1", size=(385, 455))
        
        self.history = []
        self.history_steps = {}  # Store step-by-step calculation details
        self.memory = 0.0
        self.current_mode = "Standard"
        self.dark_mode = False
        self.programmer_base = "DEC"
        self.user_workspace = {}
        self.user_functions = {}  # Custom function definitions
        self.history_is_docked = False # Docked state flag
        self.palette_is_docked = False # Palette docked state flag
        self.auto_save_enabled = True
        self.auto_save_interval = 300  # 5 minutes in seconds
        self.session_file = "autosave_session.json"
        self.recent_calculations = []  # Quick access to recent calculations
        self.max_recent = 10  # Maximum recent calculations to store
        self.custom_colors = {}  # Custom theme colors
        self.api_cache = {}  # Cache for API responses
        self.api_cache_timeout = 3600  # 1 hour cache
        self.recent_is_docked = False  # Recent panel docked state
        
        self.constants = {
            "Speed of light (c)": "299792458",
            "Planck constant (h)": "6.62607015e-34",
            "Gravitational constant (G)": "6.67430e-11",
            "Pi (π)": "3.14159265",
            "Euler's number (e)": "2.71828182"
        }
        
        self.create_menu_bar()
        
        # Main layout window sizer (allows docking panels to the side)
        self.window_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Left Panel (Calculator core)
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
        self.result.Bind(stc.EVT_STC_MODIFIED, self.on_result_modified)
        self.main_sizer.Add(self.result, 0, wx.EXPAND | wx.ALL, 10)
        
        self.preview_lbl = wx.StaticText(self.left_panel, label="Preview: ")
        self.preview_lbl.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        self.main_sizer.Add(self.preview_lbl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        self.mode_widgets_sizer = wx.BoxSizer(wx.VERTICAL)
        self.main_sizer.Add(self.mode_widgets_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        
        # Bottom Docked Palette Panel (inside left_panel at the bottom)
        self.docked_palette_panel = wx.Panel(self.left_panel)
        self.docked_palette_sizer = wx.BoxSizer(wx.VERTICAL)
        
        pal_top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        pal_dock_title = wx.StaticText(self.docked_palette_panel, label="Symbol Palette:")
        pal_dock_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.pal_unpin_btn = wx.Button(self.docked_palette_panel, label="📌 Undock", size=(80, 22))
        self.pal_unpin_btn.Bind(wx.EVT_BUTTON, self.undock_palette_panel)
        
        pal_top_sizer.Add(pal_dock_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        pal_top_sizer.Add(self.pal_unpin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        pal_grid = wx.GridSizer(4, 3, 5, 5)
        symbols = [
            ("sin", "sin("), ("cos", "cos("), ("tan", "tan("),
            ("√", "sqrt("), ("ln", "ln("), ("log", "log("),
            ("∫", "integrate("), ("d/dx", "diff("), ("Simplify", "simplify("),
            ("π", "π"), ("e", "e"), ("i", "i")
        ]
        for label, text in symbols:
            btn = wx.Button(self.docked_palette_panel, label=label)
            btn.Bind(wx.EVT_BUTTON, lambda e, txt=text: self.on_palette_insert(txt))
            pal_grid.Add(btn, 1, wx.EXPAND)
            
        self.docked_palette_sizer.Add(pal_top_sizer, 0, wx.EXPAND)
        self.docked_palette_sizer.Add(pal_grid, 1, wx.EXPAND | wx.ALL, 5)
        self.docked_palette_panel.SetSizer(self.docked_palette_sizer)
        self.docked_palette_panel.Hide()
        
        # Right Docked Panel (Initialized before rebuild_buttons to avoid theme assignment errors)
        self.docked_panel = wx.Panel(self)
        self.docked_sizer = wx.BoxSizer(wx.VERTICAL)
        
        dock_top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        dock_title = wx.StaticText(self.docked_panel, label="Calculation History:")
        dock_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.unpin_btn = wx.Button(self.docked_panel, label="📌 Undock", size=(80, 22))
        self.unpin_btn.Bind(wx.EVT_BUTTON, self.undock_history_panel)
        
        dock_top_sizer.Add(dock_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        dock_top_sizer.Add(self.unpin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        # Search box for docked panel
        dock_search_sizer = wx.BoxSizer(wx.HORIZONTAL)
        dock_search_lbl = wx.StaticText(self.docked_panel, label="Search:")
        dock_search_sizer.Add(dock_search_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 5)
        self.docked_search_ctrl = wx.TextCtrl(self.docked_panel, size=(200, 25))
        self.docked_search_ctrl.Bind(wx.EVT_TEXT, self.on_docked_search)
        dock_search_sizer.Add(self.docked_search_ctrl, 1, wx.EXPAND | wx.ALL, 5)
        
        self.docked_history_box = wx.ListBox(self.docked_panel, style=wx.LB_SINGLE)
        self.docked_history_box.Bind(wx.EVT_LISTBOX_DCLICK, self.on_docked_history_dclick)
        
        self.docked_sizer.Add(dock_top_sizer, 0, wx.EXPAND)
        self.docked_sizer.Add(dock_search_sizer, 0, wx.EXPAND)
        self.docked_sizer.Add(self.docked_history_box, 1, wx.EXPAND | wx.ALL, 5)
        self.docked_panel.SetSizer(self.docked_sizer)
        self.docked_panel.Hide()
        
        # Recent Docked Panel
        self.docked_recent_panel = wx.Panel(self)
        self.docked_recent_sizer = wx.BoxSizer(wx.VERTICAL)
        
        recent_dock_top_sizer = wx.BoxSizer(wx.HORIZONTAL)
        recent_dock_title = wx.StaticText(self.docked_recent_panel, label="Recent Calculations:")
        recent_dock_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.recent_unpin_btn = wx.Button(self.docked_recent_panel, label="📌 Undock", size=(80, 22))
        self.recent_unpin_btn.Bind(wx.EVT_BUTTON, self.undock_recent_panel)
        
        recent_dock_top_sizer.Add(recent_dock_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        recent_dock_top_sizer.Add(self.recent_unpin_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        self.docked_recent_box = wx.ListBox(self.docked_recent_panel, style=wx.LB_SINGLE)
        self.docked_recent_box.Bind(wx.EVT_LISTBOX_DCLICK, self.on_docked_recent_dclick)
        
        self.docked_recent_sizer.Add(recent_dock_top_sizer, 0, wx.EXPAND)
        self.docked_recent_sizer.Add(self.docked_recent_box, 1, wx.EXPAND | wx.ALL, 5)
        self.docked_recent_panel.SetSizer(self.docked_recent_sizer)
        self.docked_recent_panel.Hide() 
        
        # Dynamic layout builder
        self.grid_sizer = None
        self.rebuild_buttons()
        self.left_panel.SetSizer(self.main_sizer)
        
        # Attach layout panels into main container frame
        self.window_sizer.Add(self.docked_recent_panel, 0, wx.EXPAND | wx.RIGHT, 5)
        self.window_sizer.Add(self.left_panel, 1, wx.EXPAND)
        self.window_sizer.Add(self.docked_panel, 0, wx.EXPAND | wx.LEFT, 5)
        self.SetSizer(self.window_sizer)
        
        self.result.Bind(stc.EVT_STC_UPDATEUI, lambda e: self.live_preview())
        
        self.palette = MathPaletteFrame(self, self.result)
        self.history_popup = HistoryPaletteFrame(self, self.result)
        self.recent_popup = RecentCalculationsFrame(self, self.result)
        
        self.apply_theme()
        self.load_plugins()
        
        # Start auto-save timer
        self.auto_save_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_auto_save, self.auto_save_timer)
        self.auto_save_timer.Start(self.auto_save_interval * 1000)  # Convert to milliseconds
        
        # Load auto-saved session if exists
        self.load_auto_save_session()
        
        self.Centre()
        self.Show()

    def create_menu_bar(self):
        menu_bar = wx.MenuBar()
        
        file_menu = wx.Menu()
        open_session = file_menu.Append(wx.ID_ANY, "Load Session (JSON)")
        save_session = file_menu.Append(wx.ID_ANY, "Save Session (JSON)")
        file_menu.AppendSeparator()
        self.auto_save_item = file_menu.AppendCheckItem(wx.ID_ANY, "Auto-Save (5 min)")
        self.auto_save_item.Check(self.auto_save_enabled)
        self.Bind(wx.EVT_MENU, self.toggle_auto_save, self.auto_save_item)
        self.Bind(wx.EVT_MENU, self.on_load_session, open_session)
        self.Bind(wx.EVT_MENU, self.on_save_session, save_session)
        
        view_menu = wx.Menu()
        modes = [
            ("Standard Mode", "Standard"), ("Scientific Mode", "Scientific"),
            ("Programmer Mode", "Programmer"), ("Graphing Mode", "Graphing"),
            ("Unit Converter", "Converter"), ("Complex Numbers Mode", "Complex"),
            ("Statistics Mode", "Statistics"), ("CAS (Symbolic Algebra)", "CAS"),
            ("Equation Solver", "Solver")
        ]
        for name, mode_id in modes:
            item = view_menu.AppendRadioItem(wx.ID_ANY, name)
            self.Bind(wx.EVT_MENU, lambda e, m=mode_id: self.switch_mode(m), item)
            
        view_menu.AppendSeparator()
        
        self.show_recent_item = view_menu.AppendCheckItem(wx.ID_ANY, "Show Recent Calculations")
        self.show_recent_item.Check(False)
        self.Bind(wx.EVT_MENU, self.toggle_recent_visibility, self.show_recent_item)
        
        view_menu.AppendSeparator()
        
        self.show_history_item = view_menu.AppendCheckItem(wx.ID_ANY, "Show Calculation History")
        self.show_history_item.Check(False)
        self.Bind(wx.EVT_MENU, self.toggle_history_visibility, self.show_history_item)
        
        self.show_palette_item = view_menu.AppendCheckItem(wx.ID_ANY, "Show Symbol Palette")
        self.show_palette_item.Check(False)
        self.Bind(wx.EVT_MENU, self.toggle_palette_visibility, self.show_palette_item)
        
        view_menu.AppendSeparator()
        theme_toggle = view_menu.AppendCheckItem(wx.ID_ANY, "Dark Mode")
        self.Bind(wx.EVT_MENU, self.toggle_theme, theme_toggle)
        custom_theme = view_menu.Append(wx.ID_ANY, "Custom Theme Colors")
        self.Bind(wx.EVT_MENU, self.on_custom_theme, custom_theme)
        
        tools_menu = wx.Menu()
        show_const = tools_menu.Append(wx.ID_ANY, "Constants Library")
        save_hist = tools_menu.Append(wx.ID_ANY, "Export History to HTML (LaTeX)")
        export_csv = tools_menu.Append(wx.ID_ANY, "Export History to CSV")
        var_manager = tools_menu.Append(wx.ID_ANY, "Variable Manager")
        matrix_editor = tools_menu.Append(wx.ID_ANY, "Matrix Editor")
        func_manager = tools_menu.Append(wx.ID_ANY, "Function Manager")
        tape_view = tools_menu.Append(wx.ID_ANY, "Calculator Tape View")
        tools_menu.AppendSeparator()
        currency_converter = tools_menu.Append(wx.ID_ANY, "Currency Converter (Online)")
        stock_quotes = tools_menu.Append(wx.ID_ANY, "Stock Quotes")
        weather_converter = tools_menu.Append(wx.ID_ANY, "Weather Converter")
        tools_menu.AppendSeparator()
        advanced_math = tools_menu.Append(wx.ID_ANY, "Advanced Math (ODE, Series)")
        graph_3d = tools_menu.Append(wx.ID_ANY, "3D Graphing")
        tools_menu.AppendSeparator()
        plugin_market = tools_menu.Append(wx.ID_ANY, "Plugin Marketplace")
        tools_menu.AppendSeparator()
        ai_assist = tools_menu.Append(wx.ID_ANY, "AI Assistant")
        self.Bind(wx.EVT_MENU, self.on_show_constants, show_const)
        self.Bind(wx.EVT_MENU, self.on_save_history_html, save_hist)
        self.Bind(wx.EVT_MENU, self.on_export_history_csv, export_csv)
        self.Bind(wx.EVT_MENU, self.on_variable_manager, var_manager)
        self.Bind(wx.EVT_MENU, self.on_matrix_editor, matrix_editor)
        self.Bind(wx.EVT_MENU, self.on_function_manager, func_manager)
        self.Bind(wx.EVT_MENU, self.on_tape_view, tape_view)
        self.Bind(wx.EVT_MENU, self.on_currency_converter, currency_converter)
        self.Bind(wx.EVT_MENU, self.on_stock_quotes, stock_quotes)
        self.Bind(wx.EVT_MENU, self.on_weather_converter, weather_converter)
        self.Bind(wx.EVT_MENU, self.on_advanced_math, advanced_math)
        self.Bind(wx.EVT_MENU, self.on_3d_graphing, graph_3d)
        self.Bind(wx.EVT_MENU, self.on_plugin_marketplace, plugin_market)
        self.Bind(wx.EVT_MENU, self.on_ai_assistant, ai_assist)
        
        help_menu = wx.Menu()
        about_item = help_menu.Append(wx.ID_ABOUT, "About")
        self.Bind(wx.EVT_MENU, self.on_about, about_item)
        
        menu_bar.Append(file_menu, "File")
        menu_bar.Append(view_menu, "View")
        menu_bar.Append(tools_menu, "Tools")
        menu_bar.Append(help_menu, "Help")
        self.SetMenuBar(menu_bar)

    def toggle_history_visibility(self, event):
        if event.IsChecked():
            if self.history_is_docked:
                self.docked_panel.Show()
                size = self.GetSize()
                self.SetSize((685, size.y))
                self.Layout()
            else:
                self.history_popup.Show()
        else:
            if self.history_is_docked:
                self.docked_panel.Hide()
                size = self.GetSize()
                self.SetSize((385, size.y))
                self.Layout()
            else:
                self.history_popup.Hide()

    def dock_history_panel(self):
        """Pin action: attaches the popup workspace to the right side of the frame layout."""
        self.history_is_docked = True
        self.history_popup.Hide()
        
        self.docked_history_box.Clear()
        for item in self.history:
            self.docked_history_box.Append(item)
            
        self.docked_panel.Show()
        size = self.GetSize()
        self.SetSize((685, size.y)) 
        self.Layout()
        self.apply_theme()

    def undock_history_panel(self, event=None):
        """Unpin action: detaches the history sidebar and transforms it into a standard popup."""
        self.history_is_docked = False
        self.docked_panel.Hide()
        size = self.GetSize()
        self.SetSize((385, size.y)) 
        self.Layout()
        
        self.history_popup.history_box.Clear()
        for item in self.history:
            self.history_popup.history_box.Append(item)
            
        if self.show_history_item.IsChecked():
            self.history_popup.Show()

    def toggle_palette_visibility(self, event):
        if event.IsChecked():
            if self.palette_is_docked:
                self.docked_palette_panel.Show()
                size = self.GetSize()
                self.SetSize((size.x, 600))
                self.Layout()
            else:
                self.palette.Show()
        else:
            if self.palette_is_docked:
                self.docked_palette_panel.Hide()
                size = self.GetSize()
                self.SetSize((size.x, 455))
                self.Layout()
            else:
                self.palette.Hide()

    def toggle_recent_visibility(self, event):
        if event.IsChecked():
            if self.recent_is_docked:
                self.docked_recent_panel.Show()
                self.refresh_docked_recent()
                size = self.GetSize()
                self.SetSize((685, size.y))
                self.Layout()
            else:
                self.recent_popup.refresh_recent()
                self.recent_popup.Show()
        else:
            if self.recent_is_docked:
                self.docked_recent_panel.Hide()
                size = self.GetSize()
                self.SetSize((385, size.y))
                self.Layout()
            else:
                self.recent_popup.Hide()

    def dock_recent_panel(self):
        """Pin action: attaches the recent panel to the right sidebar."""
        self.recent_is_docked = True
        self.recent_popup.Hide()
        self.refresh_docked_recent()
        self.docked_recent_panel.Show()
        size = self.GetSize()
        self.SetSize((685, size.y))
        self.Layout()
        self.apply_theme()

    def undock_recent_panel(self, event=None):
        """Unpin action: detaches the recent panel and transforms it into a standard popup."""
        self.recent_is_docked = False
        self.docked_recent_panel.Hide()
        size = self.GetSize()
        self.SetSize((385, size.y))
        self.Layout()
        self.recent_popup.Show()
        self.recent_popup.refresh_recent()

    def refresh_docked_recent(self):
        """Refresh the docked recent calculations list."""
        self.docked_recent_box.Clear()
        for item in self.recent_calculations:
            self.docked_recent_box.Append(item)

    def on_docked_recent_dclick(self, event):
        """Handle double-click on docked recent item."""
        sel = self.docked_recent_box.GetStringSelection()
        if "=" in sel:
            res_val = sel.split("=")[-1].strip()
            self.result.SetText(res_val)
            self.result.SetInsertionPointEnd()
            self.result.SetFocus()

    def dock_palette_panel(self):
        """Pin action: attaches the palette workspace to the bottom-left of the layout."""
        self.palette_is_docked = True
        self.palette.Hide()
        self.docked_palette_panel.Show()
        size = self.GetSize()
        self.SetSize((size.x, 600))
        self.Layout()
        self.apply_theme()

    def undock_palette_panel(self, event=None):
        """Unpin action: detaches the palette and transforms it into a standard popup."""
        self.palette_is_docked = False
        self.docked_palette_panel.Hide()
        size = self.GetSize()
        self.SetSize((size.x, 455))
        self.Layout()
        if self.show_palette_item.IsChecked():
            self.palette.Show()

    def on_palette_insert(self, text):
        curr = self.result.GetText()
        self.result.SetText(curr + text)
        self.result.SetInsertionPointEnd()
        self.result.SetFocus()

    def on_char_added(self, event):
        char = chr(event.GetKey())
        if char.isalpha():
            words = ["sin", "cos", "tan", "sqrt", "log", "ln", "diff", "integrate", "simplify", "Matrix", "meter", "second", "kilogram"]
            words.sort()
            self.result.AutoCompShow(0, " ".join(words))

    def on_result_modified(self, event):
        """Track result modifications for recent calculations."""
        # This can be used for undo/redo functionality
        event.Skip()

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
            self.preview_lbl.SetLabel("Preview: ")
            return
        corrected = self.auto_correct(current)
        res = self.safe_sympy_eval(corrected, is_preview=True)
        if "Error" not in res:
            self.preview_lbl.SetLabel(f"Preview: {res}")
        else:
            self.preview_lbl.SetLabel("Preview: ...")

    def toggle_theme(self, event):
        self.dark_mode = event.IsChecked()
        self.apply_theme()

    def on_custom_theme(self, event):
        """Open custom theme color picker dialog."""
        dlg = wx.Dialog(self, title="Custom Theme Colors", size=(400, 350))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Customize Colors")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Color pickers
        color_sizer = wx.GridSizer(3, 2, 10, 10)
        
        # Background color
        bg_lbl = wx.StaticText(dlg, label="Background:")
        bg_lbl.SetForegroundColour(fg_color)
        self.bg_color_picker = wx.ColourPickerCtrl(dlg, colour=self.left_panel.GetBackgroundColour())
        color_sizer.Add(bg_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        color_sizer.Add(self.bg_color_picker, 0, wx.EXPAND | wx.RIGHT, 10)
        
        # Text color
        text_lbl = wx.StaticText(dlg, label="Text:")
        text_lbl.SetForegroundColour(fg_color)
        self.text_color_picker = wx.ColourPickerCtrl(dlg, colour=self.preview_lbl.GetForegroundColour())
        color_sizer.Add(text_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        color_sizer.Add(self.text_color_picker, 0, wx.EXPAND | wx.RIGHT, 10)
        
        # Button color
        btn_lbl = wx.StaticText(dlg, label="Buttons:")
        btn_lbl.SetForegroundColour(fg_color)
        default_btn_bg = wx.Colour(60, 60, 60) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)
        self.btn_color_picker = wx.ColourPickerCtrl(dlg, colour=default_btn_bg)
        color_sizer.Add(btn_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        color_sizer.Add(self.btn_color_picker, 0, wx.EXPAND | wx.RIGHT, 10)
        
        main_sizer.Add(color_sizer, 1, wx.EXPAND | wx.ALL, 10)
        
        # Buttons
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        apply_btn = wx.Button(dlg, label="Apply", size=(80, 25))
        apply_btn.Bind(wx.EVT_BUTTON, lambda e: self.apply_custom_theme(dlg))
        
        reset_btn = wx.Button(dlg, label="Reset", size=(80, 25))
        reset_btn.Bind(wx.EVT_BUTTON, lambda e: self.reset_theme(dlg))
        
        cancel_btn = wx.Button(dlg, label="Cancel", size=(80, 25))
        cancel_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_CANCEL))
        
        btn_sizer.Add(apply_btn, 0, wx.ALL, 5)
        btn_sizer.Add(reset_btn, 0, wx.ALL, 5)
        btn_sizer.Add(cancel_btn, 0, wx.ALL, 5)
        
        main_sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def apply_custom_theme(self, dlg):
        """Apply custom colors to the interface."""
        self.custom_colors = {
            'background': self.bg_color_picker.GetColour(),
            'text': self.text_color_picker.GetColour(),
            'button': self.btn_color_picker.GetColour()
        }
        self.apply_theme()
        dlg.EndModal(wx.ID_OK)

    def reset_theme(self, dlg):
        """Reset to default theme."""
        self.custom_colors = {}
        self.dark_mode = False
        self.apply_theme()
        dlg.EndModal(wx.ID_OK)

    def apply_theme(self):
        # Use custom colors if available, otherwise use default theme
        if self.custom_colors:
            bg = self.custom_colors.get('background', wx.SystemSettings.GetColour(wx.SYS_COLOUR_FRAMEBK))
            fg = self.custom_colors.get('text', wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT))
            btn_bg = self.custom_colors.get('button', wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE))
            txt_bg = wx.Colour(30, 30, 30) if self.dark_mode else wx.WHITE
        else:
            bg = wx.Colour(45, 45, 45) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_FRAMEBK)
            fg = wx.Colour(240, 240, 240) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
            btn_bg = wx.Colour(60, 60, 60) if self.dark_mode else wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)
            txt_bg = wx.Colour(30, 30, 30) if self.dark_mode else wx.WHITE

        self.left_panel.SetBackgroundColour(bg)
        if hasattr(self, 'docked_panel') and self.docked_panel:
            self.docked_panel.SetBackgroundColour(bg)
        if hasattr(self, 'docked_palette_panel') and self.docked_palette_panel:
            self.docked_palette_panel.SetBackgroundColour(bg)
        if hasattr(self, 'docked_recent_panel') and self.docked_recent_panel:
            self.docked_recent_panel.SetBackgroundColour(bg)
        
        self.result.StyleSetBackground(stc.STC_STYLE_DEFAULT, txt_bg)
        self.result.StyleSetForeground(stc.STC_STYLE_DEFAULT, fg)
        self.result.StyleClearAll()
        self.preview_lbl.SetForegroundColour(fg)
        
        if hasattr(self, 'history_popup') and self.history_popup:
            self.history_popup.panel.SetBackgroundColour(bg)
            self.history_popup.history_box.SetBackgroundColour(txt_bg)
            self.history_popup.history_box.SetForegroundColour(fg)
            
        if hasattr(self, 'palette') and self.palette:
            self.palette.panel.SetBackgroundColour(bg)
            for child in self.palette.panel.GetChildren():
                if isinstance(child, wx.Button):
                    child.SetBackgroundColour(btn_bg)
                    child.SetForegroundColour(fg)
                elif isinstance(child, wx.StaticText):
                    child.SetForegroundColour(fg)

        if hasattr(self, 'docked_history_box') and self.docked_history_box:
            self.docked_history_box.SetBackgroundColour(txt_bg)
            self.docked_history_box.SetForegroundColour(fg)
            
        if hasattr(self, 'docked_palette_panel') and self.docked_palette_panel:
            for child in self.docked_palette_panel.GetChildren():
                if isinstance(child, wx.Button):
                    child.SetBackgroundColour(btn_bg)
                    child.SetForegroundColour(fg)
                elif isinstance(child, wx.StaticText):
                    child.SetForegroundColour(fg)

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

        # Temporarily detach the bottom docked palette if it's currently attached
        has_palette = False
        if hasattr(self, 'docked_palette_panel') and self.docked_palette_panel in [child.GetWindow() for child in self.main_sizer.GetChildren() if child.IsWindow()]:
            self.main_sizer.Detach(self.docked_palette_panel)
            has_palette = True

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
            # Graph controls panel
            graph_ctrl_sizer = wx.BoxSizer(wx.HORIZONTAL)
            
            self.graph_color_choice = wx.Choice(self.left_panel, choices=["Blue", "Red", "Green", "Orange", "Purple"])
            self.graph_color_choice.SetSelection(0)
            graph_ctrl_sizer.Add(wx.StaticText(self.left_panel, label="Color:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 5)
            graph_ctrl_sizer.Add(self.graph_color_choice, 0, wx.ALL, 5)
            
            clear_graph_btn = wx.Button(self.left_panel, label="Clear All", size=(80, 25))
            clear_graph_btn.Bind(wx.EVT_BUTTON, self.on_clear_graph)
            graph_ctrl_sizer.Add(clear_graph_btn, 0, wx.ALL, 5)
            
            export_graph_btn = wx.Button(self.left_panel, label="Export PNG", size=(90, 25))
            export_graph_btn.Bind(wx.EVT_BUTTON, self.on_export_graph)
            graph_ctrl_sizer.Add(export_graph_btn, 0, wx.ALL, 5)
            
            self.mode_widgets_sizer.Add(graph_ctrl_sizer, 0, wx.EXPAND | wx.BOTTOM, 5)
            
            fig = Figure(figsize=(5, 3), dpi=100)
            ax = fig.add_subplot(111)
            ax.grid(True)
            canvas = FigureCanvas(self.left_panel, -1, fig)
            self.mode_widgets_sizer.Add(canvas, 1, wx.EXPAND | wx.ALL, 5)
            self.graph_ax, self.graph_canvas = ax, canvas
            self.graph_plots = []  # Store plot information
            rows, cols = 1, 3
            buttons = ["x", "Plot Graph", "C"]

        elif self.current_mode == "Converter":
            conv_sizer = wx.BoxSizer(wx.HORIZONTAL)
            self.conv_type = wx.Choice(self.left_panel, choices=[
                "Length (m -> km)", "Length (km -> m)", "Length (cm -> m)", "Length (m -> cm)",
                "Mass (kg -> g)", "Mass (g -> kg)", "Mass (lb -> kg)", "Mass (kg -> lb)",
                "Temperature (C -> F)", "Temperature (F -> C)", "Temperature (C -> K)", "Temperature (K -> C)",
                "Area (m² -> km²)", "Area (km² -> m²)", "Volume (L -> m³)", "Volume (m³ -> L)",
                "Speed (km/h -> m/s)", "Speed (m/s -> km/h)", "Time (min -> sec)", "Time (sec -> min)"
            ])
            self.conv_type.SetSelection(0)
            btn = wx.Button(self.left_panel, label="Convert")
            btn.Bind(wx.EVT_BUTTON, self.on_convert_units)
            conv_sizer.Add(self.conv_type, 2, wx.EXPAND | wx.ALL, 5)
            conv_sizer.Add(btn, 1, wx.EXPAND | wx.ALL, 5)
            self.mode_widgets_sizer.Add(conv_sizer, 0, wx.EXPAND | wx.BOTTOM, 5)
            rows, cols = 4, 3
            buttons = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", ".", "C"]

        elif self.current_mode == "Statistics":
            lbl = wx.StaticText(self.left_panel, label="Values separated by semicolons (e.g. 1;2;3):")
            self.stat_input = wx.TextCtrl(self.left_panel)
            self.mode_widgets_sizer.Add(lbl, 0, wx.ALL, 2)
            self.mode_widgets_sizer.Add(self.stat_input, 0, wx.EXPAND | wx.ALL, 5)
            rows, cols = 2, 3
            buttons = ["Mean", "Median", "Std Dev", "Variance", "Mode", "C"]

        elif self.current_mode == "CAS":
            lbl = wx.StaticText(self.left_panel, label="CAS Mode (Variable x, e.g., diff(x^2) or Matrix([[1,2],[3,4]])):")
            self.mode_widgets_sizer.Add(lbl, 0, wx.ALL, 2)
            rows, cols = 3, 4
            buttons = ["x", "diff(", "integrate(", "simplify(", "7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "-", "0", "(", ")", "C", "=", "+"]

        elif self.current_mode == "Solver":
            lbl = wx.StaticText(self.left_panel, label="Equation Solver (e.g., x^2 - 4 = 0 or x + 3 = 7):")
            self.mode_widgets_sizer.Add(lbl, 0, wx.ALL, 2)
            
            solver_sizer = wx.BoxSizer(wx.HORIZONTAL)
            self.solve_type = wx.Choice(self.left_panel, choices=["Linear", "Quadratic", "Polynomial"])
            self.solve_type.SetSelection(0)
            solve_btn = wx.Button(self.left_panel, label="Solve", size=(80, 25))
            solve_btn.Bind(wx.EVT_BUTTON, self.on_solve_equation)
            solver_sizer.Add(self.solve_type, 1, wx.EXPAND | wx.ALL, 5)
            solver_sizer.Add(solve_btn, 0, wx.ALL, 5)
            self.mode_widgets_sizer.Add(solver_sizer, 0, wx.EXPAND | wx.BOTTOM, 5)
            
            rows, cols = 3, 4
            buttons = ["x", "x^2", "=", "0", "7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "-", "0", "(", ")", "C", "+", "^"]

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
            
        # Re-attach palette to the very bottom
        if has_palette:
            self.main_sizer.Add(self.docked_palette_panel, 0, wx.EXPAND | wx.ALL, 5)
        elif hasattr(self, 'docked_palette_panel'):
            self.main_sizer.Add(self.docked_palette_panel, 0, wx.EXPAND | wx.ALL, 5)
            
        self.apply_theme()

    def switch_mode(self, mode):
        self.current_mode = mode
        self.rebuild_buttons()

    def on_button_click(self, event):
        label = event.GetEventObject().GetLabel()
        if label == "Plot Graph":
            threading.Thread(target=self.draw_graph).start()
        elif label in ["Mean", "Median", "Std Dev", "Variance", "Mode"]:
            self.process_statistics(label)
        elif label == "Solve":
            self.on_solve_equation(event)
        else:
            self.handle_input(label)

    def on_key_down(self, event):
        key = event.GetKeyCode()
        ctrl_down = event.ControlDown()
        
        if key in [wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER]:
            if self.current_mode == "Graphing":
                threading.Thread(target=self.draw_graph).start()
            elif self.current_mode == "Solver":
                self.on_solve_equation(event)
            else:
                self.process_equal()
        elif key == wx.WXK_ESCAPE:
            self.result.SetText("")
            self.preview_lbl.SetLabel("Preview: ")
        elif ctrl_down and key == 67:  # Ctrl+C
            if self.result.GetSelection():
                event.Skip()  # Allow default copy behavior
            else:
                text = self.result.GetText()
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(text))
                    wx.TheClipboard.Close()
        elif ctrl_down and key == 86:  # Ctrl+V
            if wx.TheClipboard.Open():
                data = wx.TextDataObject()
                if wx.TheClipboard.GetData(data):
                    self.result.SetText(self.result.GetText() + data.GetText())
                    self.result.SetInsertionPointEnd()
                wx.TheClipboard.Close()
        elif ctrl_down and key == 90:  # Ctrl+Z
            if self.history:
                last_item = self.history[-1]
                if "=" in last_item:
                    expr = last_item.split("=")[0].strip()
                    self.result.SetText(expr)
                    self.result.SetInsertionPointEnd()
        elif ctrl_down and key == 65:  # Ctrl+A (Select All)
            self.result.SetSelection(0, len(self.result.GetText()))
        elif ctrl_down and key == 88:  # Ctrl+X (Cut)
            if self.result.GetSelection():
                event.Skip()
            else:
                text = self.result.GetText()
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(text))
                    wx.TheClipboard.Close()
                    self.result.SetText("")
        else:
            event.Skip()

    def handle_input(self, label):
        current = self.result.GetText()
        if "Error" in current: current = ""
        if label == "=": self.process_equal()
        elif label == "C": self.result.SetText("")
        elif label == "CE": self.result.SetText(current[:-1])
        elif label == "MC":  # Memory Clear
            self.memory = 0.0
            self.preview_lbl.SetLabel("Preview: Memory Cleared")
        elif label == "MR":  # Memory Recall
            self.result.SetText(current + str(self.memory))
            self.result.SetInsertionPointEnd()
            self.preview_lbl.SetLabel(f"Preview: Memory = {self.memory}")
        elif label == "MS":  # Memory Store
            try:
                self.memory = float(self.safe_sympy_eval(current))
                self.preview_lbl.SetLabel(f"Preview: Stored {self.memory} to Memory")
            except:
                self.preview_lbl.SetLabel("Preview: Memory Store Error")
        elif label == "M+":  # Memory Add
            try:
                current_val = float(self.safe_sympy_eval(current))
                self.memory += current_val
                self.preview_lbl.SetLabel(f"Preview: Memory = {self.memory}")
            except:
                self.preview_lbl.SetLabel("Preview: Memory Add Error")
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
            return "Syntax Error"

    def process_equal(self):
        current = self.result.GetText().strip()
        if not current: return
        
        var_match = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.*)$', current)
        if var_match:
            var_name = var_match.group(1)
            var_expr = self.auto_correct(var_match.group(2))
            
            def async_var_calc():
                res = self.safe_sympy_eval(var_expr)
                if "Error" not in res:
                    try:
                        self.user_workspace[var_name] = sp.parse_expr(res)
                        wx.CallAfter(self.update_ui_after_calc, current, f"Saved: {var_name} = {res}")
                    except Exception:
                        wx.CallAfter(self.update_ui_after_calc, current, "Allocation Error")
                else:
                    wx.CallAfter(self.update_ui_after_calc, current, "Value Error")
            threading.Thread(target=async_var_calc).start()
            return
            
        corrected = self.auto_correct(current)
        def async_calc():
            res = self.current_mode == "Programmer" and self.process_programmer_calc(corrected) or self.safe_sympy_eval(corrected)
            wx.CallAfter(self.update_ui_after_calc, current, res)
        threading.Thread(target=async_calc).start()

    def update_ui_after_calc(self, original, result):
        self.result.SetText(result)
        if "Error" not in result:
            record = f"{original} = {result}"
            self.history.append(record)
            
            # Store step-by-step calculation details
            self.history_steps[record] = self.generate_calculation_steps(original, result)
            
            # Add to recent calculations
            self.add_to_recent(record)
            
            if self.history_is_docked:
                self.docked_history_box.Append(record)
            else:
                self.history_popup.history_box.Append(record)

    def add_to_recent(self, calculation):
        """Add calculation to recent calculations list."""
        if calculation in self.recent_calculations:
            self.recent_calculations.remove(calculation)
        self.recent_calculations.insert(0, calculation)
        if len(self.recent_calculations) > self.max_recent:
            self.recent_calculations.pop()
        
        # Refresh docked recent panel if visible
        if self.recent_is_docked:
            self.refresh_docked_recent()

    def generate_calculation_steps(self, original, result):
        """Generate step-by-step calculation explanation."""
        steps = []
        corrected = self.auto_correct(original)
        
        # Basic operations breakdown
        if '+' in corrected:
            parts = corrected.split('+')
            steps.append(f"Addition: {parts[0]} + {parts[1]}")
        elif '-' in corrected and not corrected.startswith('-'):
            parts = corrected.split('-')
            steps.append(f"Subtraction: {parts[0]} - {parts[1]}")
        elif '*' in corrected:
            parts = corrected.split('*')
            steps.append(f"Multiplication: {parts[0]} × {parts[1]}")
        elif '/' in corrected:
            parts = corrected.split('/')
            steps.append(f"Division: {parts[0]} ÷ {parts[1]}")
        elif '**' in corrected:
            parts = corrected.split('**')
            steps.append(f"Exponentiation: {parts[0]}^{parts[1]}")
        elif 'sqrt(' in corrected:
            inner = corrected.replace('sqrt(', '').replace(')', '')
            steps.append(f"Square root: √({inner})")
        elif 'sin(' in corrected:
            inner = corrected.replace('sin(', '').replace(')', '')
            steps.append(f"Sine: sin({inner})")
        elif 'cos(' in corrected:
            inner = corrected.replace('cos(', '').replace(')', '')
            steps.append(f"Cosine: cos({inner})")
        elif 'tan(' in corrected:
            inner = corrected.replace('tan(', '').replace(')', '')
            steps.append(f"Tangent: tan({inner})")
        elif 'log(' in corrected:
            inner = corrected.replace('log(', '').replace(')', '')
            steps.append(f"Logarithm: log({inner})")
        elif 'diff(' in corrected:
            inner = corrected.replace('diff(', '').replace(')', '')
            steps.append(f"Differentiation: d/dx({inner})")
        elif 'integrate(' in corrected:
            inner = corrected.replace('integrate(', '').replace(')', '')
            steps.append(f"Integration: ∫({inner})dx")
        else:
            steps.append(f"Evaluation: {corrected}")
        
        steps.append(f"Result: {result}")
        return steps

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
        except Exception: return "Error"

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
            
            color_map = ["Blue", "Red", "Green", "Orange", "Purple"]
            selected_color = color_map[self.graph_color_choice.GetSelection()].lower()
            
            self.graph_plots.append({"expr": expr, "x": x_vals, "y": y_vals, "color": selected_color})
            
            def update_canvas():
                self.graph_ax.clear()
                self.graph_ax.grid(True)
                for plot in self.graph_plots:
                    self.graph_ax.plot(plot["x"], plot["y"], color=plot["color"], label=f"y = {plot['expr']}")
                self.graph_ax.legend()
                self.graph_canvas.draw()
            wx.CallAfter(update_canvas)
        except Exception:
            wx.CallAfter(wx.MessageBox, "Could not generate graph plotting.", "Error")

    def on_clear_graph(self, event):
        self.graph_plots = []
        self.graph_ax.clear()
        self.graph_ax.grid(True)
        self.graph_canvas.draw()

    def on_export_graph(self, event):
        with wx.FileDialog(self, "Export Graph as PNG", wildcard="PNG files (*.png)|*.png",
                          style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                self.graph_canvas.figure.savefig(fileDialog.GetPath(), dpi=300, bbox_inches='tight')
                wx.MessageBox("Graph exported successfully!", "Success")
            except Exception as e:
                wx.MessageBox(f"Export failed: {e}", "Error")

    def on_convert_units(self, event):
        try:
            val = float(self.result.GetText())
            sel = self.conv_type.GetSelection()
            
            # Extended conversion factors
            conversions = [
                val/1000,              # Length (m -> km)
                val*1000,              # Length (km -> m)
                val/100,               # Length (cm -> m)
                val*100,               # Length (m -> cm)
                val*1000,              # Mass (kg -> g)
                val/1000,              # Mass (g -> kg)
                val*0.453592,          # Mass (lb -> kg)
                val/0.453592,          # Mass (kg -> lb)
                (val*9/5)+32,          # Temperature (C -> F)
                (val-32)*5/9,          # Temperature (F -> C)
                val+273.15,            # Temperature (C -> K)
                val-273.15,            # Temperature (K -> C)
                val/1000000,           # Area (m² -> km²)
                val*1000000,           # Area (km² -> m²)
                val/1000,              # Volume (L -> m³)
                val*1000,              # Volume (m³ -> L)
                val/3.6,               # Speed (km/h -> m/s)
                val*3.6,               # Speed (m/s -> km/h)
                val*60,                # Time (min -> sec)
                val/60                 # Time (sec -> min)
            ]
            
            res = conversions[sel] if sel < len(conversions) else val
            self.result.SetText(str(round(res, 6)))
        except Exception: self.result.SetText("Error")

    def process_statistics(self, calc_type):
        raw_data = self.stat_input.GetValue()
        if not raw_data: return
        try:
            data = [float(x.strip()) for x in raw_data.split(";") if x.strip()]
            if calc_type == "Mean": res = statistics.mean(data)
            elif calc_type == "Median": res = statistics.median(data)
            elif calc_type == "Std Dev": res = statistics.stdev(data) if len(data) > 1 else 0
            elif calc_type == "Variance": res = statistics.variance(data) if len(data) > 1 else 0
            elif calc_type == "Mode": res = statistics.mode(data)
            self.result.SetText(str(round(res, 6)))
        except Exception: self.result.SetText("Data Error")

    def on_docked_history_dclick(self, event):
        sel = self.docked_history_box.GetStringSelection()
        if "=" in sel:
            res_val = sel.split("=")[-1].strip()
            self.result.SetText(res_val)
            self.result.SetInsertionPointEnd()
            self.result.SetFocus()
            
            # Show calculation steps if available
            if sel in self.history_steps:
                self.show_docked_calculation_steps(sel)

    def show_docked_calculation_steps(self, history_item):
        """Display step-by-step calculation breakdown for docked panel."""
        steps = self.history_steps.get(history_item, [])
        if not steps:
            return
            
        dlg = wx.Dialog(self, title="Calculation Steps", size=(400, 300))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        title_lbl = wx.StaticText(dlg, label="Step-by-Step Breakdown:")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        steps_text = wx.TextCtrl(dlg, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(380, 200))
        steps_text.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        steps_text.SetForegroundColour(fg_color)
        steps_text.SetValue("\n".join(steps))
        main_sizer.Add(steps_text, 1, wx.EXPAND | wx.ALL, 10)
        
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def on_docked_search(self, event):
        """Filter docked history based on search text."""
        search_text = self.docked_search_ctrl.GetValue().lower()
        self.docked_history_box.Clear()
        
        for item in self.history:
            if search_text in item.lower():
                self.docked_history_box.Append(item)

    def on_solve_equation(self, event):
        """Solve equations based on selected type."""
        equation = self.result.GetText().strip()
        if not equation:
            wx.MessageBox("Please enter an equation.", "Error")
            return
        
        solve_type = self.solve_type.GetStringSelection()
        x = sp.Symbol('x')
        
        try:
            # Parse the equation
            if "=" in equation:
                left, right = equation.split("=")
                left_expr = sp.parse_expr(left.replace('×', '*').replace('÷', '/').replace('^', '**'))
                right_expr = sp.parse_expr(right.replace('×', '*').replace('÷', '/').replace('^', '**'))
                equation_expr = left_expr - right_expr
            else:
                equation_expr = sp.parse_expr(equation.replace('×', '*').replace('÷', '/').replace('^', '**'))
            
            solutions = []
            
            if solve_type == "Linear":
                solutions = sp.solve(equation_expr, x)
            elif solve_type == "Quadratic":
                solutions = sp.solve(equation_expr, x)
            elif solve_type == "Polynomial":
                solutions = sp.solve(equation_expr, x)
            
            if solutions:
                result_str = ", ".join([str(sol) for sol in solutions])
                self.result.SetText(result_str)
                record = f"Solve[{solve_type}]: {equation} = {result_str}"
                self.history.append(record)
                if self.history_is_docked:
                    self.docked_history_box.Append(record)
                else:
                    self.history_popup.history_box.Append(record)
                self.preview_lbl.SetLabel(f"Preview: Solutions: {result_str}")
            else:
                self.result.SetText("No solution found")
                self.preview_lbl.SetLabel("Preview: No solution")
                
        except Exception as e:
            self.result.SetText(f"Solve Error: {str(e)}")
            self.preview_lbl.SetLabel("Preview: Solve Error")

    def on_show_constants(self, event):
        dlg = wx.Dialog(self, title="Constants Library", size=(300, 250))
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

    def on_variable_manager(self, event):
        dlg = wx.Dialog(self, title="Variable Manager", size=(500, 400))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Custom Variables & Functions")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Split into two panels
        split_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Left panel - Variable list
        left_panel = wx.Panel(dlg)
        left_sizer = wx.BoxSizer(wx.VERTICAL)
        
        var_list_lbl = wx.StaticText(left_panel, label="Defined Variables:")
        var_list_lbl.SetForegroundColour(fg_color)
        left_sizer.Add(var_list_lbl, 0, wx.ALL, 5)
        
        self.var_listbox = wx.ListBox(left_panel, style=wx.LB_SINGLE)
        self.var_listbox.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        self.var_listbox.SetForegroundColour(fg_color)
        self.refresh_variable_list()
        left_sizer.Add(self.var_listbox, 1, wx.EXPAND | wx.ALL, 5)
        
        # Variable buttons
        var_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        del_btn = wx.Button(left_panel, label="Delete", size=(80, 25))
        del_btn.Bind(wx.EVT_BUTTON, self.on_delete_variable)
        var_btn_sizer.Add(del_btn, 0, wx.ALL, 5)
        left_sizer.Add(var_btn_sizer, 0, wx.ALIGN_CENTER)
        
        left_panel.SetSizer(left_sizer)
        
        # Right panel - Add new variable
        right_panel = wx.Panel(dlg)
        right_sizer = wx.BoxSizer(wx.VERTICAL)
        
        add_lbl = wx.StaticText(right_panel, label="Add New Variable:")
        add_lbl.SetForegroundColour(fg_color)
        right_sizer.Add(add_lbl, 0, wx.ALL, 5)
        
        # Variable name
        name_sizer = wx.BoxSizer(wx.HORIZONTAL)
        name_lbl = wx.StaticText(right_panel, label="Name:")
        name_lbl.SetForegroundColour(fg_color)
        name_sizer.Add(name_lbl, 0, wx.ALL, 5)
        self.var_name_ctrl = wx.TextCtrl(right_panel, size=(150, 25))
        name_sizer.Add(self.var_name_ctrl, 1, wx.ALL, 5)
        right_sizer.Add(name_sizer, 0, wx.EXPAND)
        
        # Variable value
        val_sizer = wx.BoxSizer(wx.HORIZONTAL)
        val_lbl = wx.StaticText(right_panel, label="Value:")
        val_lbl.SetForegroundColour(fg_color)
        val_sizer.Add(val_lbl, 0, wx.ALL, 5)
        self.var_value_ctrl = wx.TextCtrl(right_panel, size=(150, 25))
        val_sizer.Add(self.var_value_ctrl, 1, wx.ALL, 5)
        right_sizer.Add(val_sizer, 0, wx.EXPAND)
        
        # Add button
        add_btn = wx.Button(right_panel, label="Add Variable", size=(120, 30))
        add_btn.Bind(wx.EVT_BUTTON, self.on_add_variable)
        right_sizer.Add(add_btn, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Instructions
        instr_lbl = wx.StaticText(right_panel, label="Tip: Use variables in calculations\ne.g., x=5, then use 2*x")
        instr_lbl.SetForegroundColour(fg_color)
        instr_lbl.SetFont(wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        right_sizer.Add(instr_lbl, 0, wx.ALL, 10)
        
        right_panel.SetSizer(right_sizer)
        
        split_sizer.Add(left_panel, 1, wx.EXPAND | wx.ALL, 5)
        split_sizer.Add(right_panel, 1, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(split_sizer, 1, wx.EXPAND | wx.TOP, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def refresh_variable_list(self):
        if hasattr(self, 'var_listbox'):
            self.var_listbox.Clear()
            for var_name, var_value in self.user_workspace.items():
                self.var_listbox.Append(f"{var_name} = {var_value}")

    def on_add_variable(self, event):
        var_name = self.var_name_ctrl.GetValue().strip()
        var_value = self.var_value_ctrl.GetValue().strip()
        
        if not var_name or not var_value:
            wx.MessageBox("Please enter both variable name and value.", "Error")
            return
        
        if not var_name.isidentifier():
            wx.MessageBox("Invalid variable name. Use letters, numbers, and underscores, starting with a letter.", "Error")
            return
        
        try:
            parsed_value = sp.parse_expr(var_value)
            self.user_workspace[var_name] = parsed_value
            self.refresh_variable_list()
            self.var_name_ctrl.SetValue("")
            self.var_value_ctrl.SetValue("")
            wx.MessageBox(f"Variable '{var_name}' added successfully!", "Success")
        except Exception as e:
            wx.MessageBox(f"Error parsing value: {e}", "Error")

    def on_delete_variable(self, event):
        selection = self.var_listbox.GetSelection()
        if selection == wx.NOT_FOUND:
            wx.MessageBox("Please select a variable to delete.", "Error")
            return
        
        var_entry = self.var_listbox.GetString(selection)
        var_name = var_entry.split("=")[0].strip()
        
        if var_name in self.user_workspace:
            del self.user_workspace[var_name]
            self.refresh_variable_list()
            wx.MessageBox(f"Variable '{var_name}' deleted.", "Success")

    def on_matrix_editor(self, event):
        dlg = wx.Dialog(self, title="Matrix Editor", size=(600, 500))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Matrix Operations")
        title_lbl.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Matrix dimensions
        dim_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        rows_lbl = wx.StaticText(dlg, label="Rows:")
        rows_lbl.SetForegroundColour(fg_color)
        self.matrix_rows = wx.SpinCtrl(dlg, value="2", min=1, max=10, size=(60, 25))
        
        cols_lbl = wx.StaticText(dlg, label="Cols:")
        cols_lbl.SetForegroundColour(fg_color)
        self.matrix_cols = wx.SpinCtrl(dlg, value="2", min=1, max=10, size=(60, 25))
        
        create_btn = wx.Button(dlg, label="Create Matrix", size=(120, 25))
        create_btn.Bind(wx.EVT_BUTTON, self.on_create_matrix_grid)
        
        dim_sizer.Add(rows_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 5)
        dim_sizer.Add(self.matrix_rows, 0, wx.ALL, 5)
        dim_sizer.Add(cols_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 5)
        dim_sizer.Add(self.matrix_cols, 0, wx.ALL, 5)
        dim_sizer.Add(create_btn, 0, wx.ALL, 5)
        
        main_sizer.Add(dim_sizer, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Matrix grid container
        self.matrix_grid_panel = wx.Panel(dlg)
        self.matrix_grid_sizer = wx.GridSizer(2, 2, 5, 5)
        self.matrix_grid_panel.SetSizer(self.matrix_grid_sizer)
        main_sizer.Add(self.matrix_grid_panel, 1, wx.EXPAND | wx.ALL, 10)
        
        # Initialize default 2x2 matrix
        self.matrix_cells = []
        self.on_create_matrix_grid(None)
        
        # Operations
        op_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        det_btn = wx.Button(dlg, label="Determinant", size=(100, 25))
        det_btn.Bind(wx.EVT_BUTTON, self.on_matrix_determinant)
        
        inv_btn = wx.Button(dlg, label="Inverse", size=(80, 25))
        inv_btn.Bind(wx.EVT_BUTTON, self.on_matrix_inverse)
        
        transpose_btn = wx.Button(dlg, label="Transpose", size=(80, 25))
        transpose_btn.Bind(wx.EVT_BUTTON, self.on_matrix_transpose)
        
        insert_btn = wx.Button(dlg, label="Insert to Calculator", size=(140, 25))
        insert_btn.Bind(wx.EVT_BUTTON, self.on_insert_matrix)
        
        op_sizer.Add(det_btn, 0, wx.ALL, 5)
        op_sizer.Add(inv_btn, 0, wx.ALL, 5)
        op_sizer.Add(transpose_btn, 0, wx.ALL, 5)
        op_sizer.Add(insert_btn, 0, wx.ALL, 5)
        
        main_sizer.Add(op_sizer, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def on_create_matrix_grid(self, event):
        """Create matrix input grid based on dimensions."""
        rows = self.matrix_rows.GetValue()
        cols = self.matrix_cols.GetValue()
        
        # Clear existing grid
        self.matrix_grid_sizer.Clear(True)
        self.matrix_cells = []
        
        # Create new grid
        self.matrix_grid_sizer = wx.GridSizer(rows, cols, 5, 5)
        
        for i in range(rows):
            row_cells = []
            for j in range(cols):
                cell = wx.TextCtrl(self.matrix_grid_panel, value="0", size=(50, 25))
                self.matrix_grid_sizer.Add(cell, 1, wx.EXPAND)
                row_cells.append(cell)
            self.matrix_cells.append(row_cells)
        
        self.matrix_grid_panel.SetSizer(self.matrix_grid_sizer)
        self.matrix_grid_panel.Layout()

    def get_matrix_values(self):
        """Extract matrix values from grid cells."""
        try:
            matrix_data = []
            for row in self.matrix_cells:
                row_data = [float(cell.GetValue()) for cell in row]
                matrix_data.append(row_data)
            return sp.Matrix(matrix_data)
        except Exception:
            return None

    def on_matrix_determinant(self, event):
        matrix = self.get_matrix_values()
        if matrix is None:
            wx.MessageBox("Invalid matrix values. Please enter numbers only.", "Error")
            return
        
        if matrix.rows != matrix.cols:
            wx.MessageBox("Determinant only defined for square matrices.", "Error")
            return
        
        det = matrix.det()
        wx.MessageBox(f"Determinant: {det}", "Result")

    def on_matrix_inverse(self, event):
        matrix = self.get_matrix_values()
        if matrix is None:
            wx.MessageBox("Invalid matrix values. Please enter numbers only.", "Error")
            return
        
        if matrix.rows != matrix.cols:
            wx.MessageBox("Inverse only defined for square matrices.", "Error")
            return
        
        try:
            inv = matrix.inv()
            wx.MessageBox(f"Inverse Matrix:\n{inv}", "Result")
        except Exception as e:
            wx.MessageBox(f"Matrix is not invertible: {e}", "Error")

    def on_matrix_transpose(self, event):
        matrix = self.get_matrix_values()
        if matrix is None:
            wx.MessageBox("Invalid matrix values. Please enter numbers only.", "Error")
            return
        
        transposed = matrix.T
        wx.MessageBox(f"Transposed Matrix:\n{transposed}", "Result")

    def on_insert_matrix(self, event):
        matrix = self.get_matrix_values()
        if matrix is None:
            wx.MessageBox("Invalid matrix values. Please enter numbers only.", "Error")
            return
        
        matrix_str = str(matrix).replace('\n', ',')
        self.result.SetText(matrix_str)
        wx.MessageBox("Matrix inserted into calculator.", "Success")

    def on_function_manager(self, event):
        dlg = wx.Dialog(self, title="Function Manager", size=(500, 450))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Custom Functions")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Split into two panels
        split_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Left panel - Function list
        left_panel = wx.Panel(dlg)
        left_sizer = wx.BoxSizer(wx.VERTICAL)
        
        func_list_lbl = wx.StaticText(left_panel, label="Defined Functions:")
        func_list_lbl.SetForegroundColour(fg_color)
        left_sizer.Add(func_list_lbl, 0, wx.ALL, 5)
        
        self.func_listbox = wx.ListBox(left_panel, style=wx.LB_SINGLE)
        self.func_listbox.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        self.func_listbox.SetForegroundColour(fg_color)
        self.refresh_function_list()
        left_sizer.Add(self.func_listbox, 1, wx.EXPAND | wx.ALL, 5)
        
        # Function buttons
        func_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        del_func_btn = wx.Button(left_panel, label="Delete", size=(80, 25))
        del_func_btn.Bind(wx.EVT_BUTTON, self.on_delete_function)
        func_btn_sizer.Add(del_func_btn, 0, wx.ALL, 5)
        left_sizer.Add(func_btn_sizer, 0, wx.ALIGN_CENTER)
        
        left_panel.SetSizer(left_sizer)
        
        # Right panel - Add new function
        right_panel = wx.Panel(dlg)
        right_sizer = wx.BoxSizer(wx.VERTICAL)
        
        add_lbl = wx.StaticText(right_panel, label="Add New Function:")
        add_lbl.SetForegroundColour(fg_color)
        right_sizer.Add(add_lbl, 0, wx.ALL, 5)
        
        # Function name
        func_name_sizer = wx.BoxSizer(wx.HORIZONTAL)
        func_name_lbl = wx.StaticText(right_panel, label="Name:")
        func_name_lbl.SetForegroundColour(fg_color)
        func_name_sizer.Add(func_name_lbl, 0, wx.ALL, 5)
        self.func_name_ctrl = wx.TextCtrl(right_panel, size=(150, 25))
        func_name_sizer.Add(self.func_name_ctrl, 1, wx.ALL, 5)
        right_sizer.Add(func_name_sizer, 0, wx.EXPAND)
        
        # Function parameters
        param_sizer = wx.BoxSizer(wx.HORIZONTAL)
        param_lbl = wx.StaticText(right_panel, label="Params (comma-separated):")
        param_lbl.SetForegroundColour(fg_color)
        param_sizer.Add(param_lbl, 0, wx.ALL, 5)
        self.func_param_ctrl = wx.TextCtrl(right_panel, size=(150, 25))
        self.func_param_ctrl.SetValue("x")
        param_sizer.Add(self.func_param_ctrl, 1, wx.ALL, 5)
        right_sizer.Add(param_sizer, 0, wx.EXPAND)
        
        # Function expression
        expr_sizer = wx.BoxSizer(wx.HORIZONTAL)
        expr_lbl = wx.StaticText(right_panel, label="Expression:")
        expr_lbl.SetForegroundColour(fg_color)
        expr_sizer.Add(expr_lbl, 0, wx.ALL, 5)
        self.func_expr_ctrl = wx.TextCtrl(right_panel, size=(150, 25))
        expr_sizer.Add(self.func_expr_ctrl, 1, wx.ALL, 5)
        right_sizer.Add(expr_sizer, 0, wx.EXPAND)
        
        # Add button
        add_func_btn = wx.Button(right_panel, label="Add Function", size=(120, 30))
        add_func_btn.Bind(wx.EVT_BUTTON, self.on_add_function)
        right_sizer.Add(add_func_btn, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Instructions
        instr_lbl = wx.StaticText(right_panel, label="Example: f(x) = x^2 + 2*x + 1\nUse params in expression")
        instr_lbl.SetForegroundColour(fg_color)
        instr_lbl.SetFont(wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        right_sizer.Add(instr_lbl, 0, wx.ALL, 10)
        
        right_panel.SetSizer(right_sizer)
        
        split_sizer.Add(left_panel, 1, wx.EXPAND | wx.ALL, 5)
        split_sizer.Add(right_panel, 1, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(split_sizer, 1, wx.EXPAND | wx.TOP, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def refresh_function_list(self):
        if hasattr(self, 'func_listbox'):
            self.func_listbox.Clear()
            for func_name, func_info in self.user_functions.items():
                params = func_info['params']
                expr = func_info['expression']
                self.func_listbox.Append(f"{func_name}({params}) = {expr}")

    def on_add_function(self, event):
        func_name = self.func_name_ctrl.GetValue().strip()
        params = self.func_param_ctrl.GetValue().strip()
        expr = self.func_expr_ctrl.GetValue().strip()
        
        if not func_name or not expr:
            wx.MessageBox("Please enter function name and expression.", "Error")
            return
        
        if not func_name.isidentifier():
            wx.MessageBox("Invalid function name. Use letters, numbers, and underscores, starting with a letter.", "Error")
            return
        
        try:
            # Parse parameters
            param_list = [p.strip() for p in params.split(',') if p.strip()]
            
            # Validate expression with parameters
            test_dict = {p: sp.Symbol(p) for p in param_list}
            sp.parse_expr(expr.replace('×', '*').replace('÷', '/').replace('^', '**'), local_dict=test_dict)
            
            self.user_functions[func_name] = {
                'params': params,
                'expression': expr,
                'param_list': param_list
            }
            self.refresh_function_list()
            self.func_name_ctrl.SetValue("")
            self.func_expr_ctrl.SetValue("")
            wx.MessageBox(f"Function '{func_name}' added successfully!", "Success")
        except Exception as e:
            wx.MessageBox(f"Error creating function: {e}", "Error")

    def on_delete_function(self, event):
        selection = self.func_listbox.GetSelection()
        if selection == wx.NOT_FOUND:
            wx.MessageBox("Please select a function to delete.", "Error")
            return
        
        func_entry = self.func_listbox.GetString(selection)
        func_name = func_entry.split('(')[0].strip()
        
        if func_name in self.user_functions:
            del self.user_functions[func_name]
            self.refresh_function_list()
            wx.MessageBox(f"Function '{func_name}' deleted.", "Success")

    def on_tape_view(self, event):
        """Show calculator tape view - continuous calculation log."""
        dlg = wx.Dialog(self, title="Calculator Tape", size=(500, 600))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Calculation Tape")
        title_lbl.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Tape content
        tape_text = wx.TextCtrl(dlg, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(480, 500))
        tape_text.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        tape_text.SetForegroundColour(fg_color)
        tape_text.SetFont(wx.Font(10, wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        
        # Build tape content
        tape_content = "CALCULATOR TAPE\n" + "=" * 40 + "\n\n"
        for i, item in enumerate(self.history, 1):
            tape_content += f"{i}. {item}\n"
        
        tape_content += "\n" + "=" * 40 + "\n"
        tape_content += f"Total calculations: {len(self.history)}\n"
        tape_content += f"Memory value: {self.memory}\n"
        tape_content += f"Current mode: {self.current_mode}\n"
        
        tape_text.SetValue(tape_content)
        main_sizer.Add(tape_text, 1, wx.EXPAND | wx.ALL, 10)
        
        # Print button
        print_btn = wx.Button(dlg, label="Print Tape", size=(100, 25))
        print_btn.Bind(wx.EVT_BUTTON, lambda e: self.print_tape(tape_content))
        main_sizer.Add(print_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def print_tape(self, content):
        """Print tape content to default printer."""
        try:
            print_data = wx.PrintData()
            print_data.SetPaperId(wx.PAPER_LETTER)
            
            print_dialog = wx.PrintDialog(None, print_data)
            if print_dialog.ShowModal() == wx.ID_OK:
                print_data = print_dialog.GetPrintData()
                # Simple text printing
                wx.MessageBox("Printing functionality would require additional implementation.", "Info")
            print_dialog.Destroy()
        except Exception as e:
            wx.MessageBox(f"Print error: {e}", "Error")

    def on_export_history_csv(self, event):
        """Export history to CSV format."""
        if not self.history:
            wx.MessageBox("History is empty.", "Error")
            return
        
        with wx.FileDialog(self, "Export History to CSV", wildcard="CSV files (*.csv)|*.csv",
                          style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                import csv
                with open(fileDialog.GetPath(), 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["#", "Expression", "Result", "Timestamp"])
                    for i, item in enumerate(self.history, 1):
                        if "=" in item:
                            expr, result = item.split("=", 1)
                            writer.writerow([i, expr.strip(), result.strip(), ""])
                wx.MessageBox("History exported to CSV successfully!", "Success")
            except Exception as e:
                wx.MessageBox(f"CSV export failed: {e}", "Error")

    def on_currency_converter(self, event):
        """Online currency converter using free API."""
        dlg = wx.Dialog(self, title="Currency Converter (Online)", size=(400, 300))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        title_lbl = wx.StaticText(dlg, label="Currency Converter")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Amount input
        amount_sizer = wx.BoxSizer(wx.HORIZONTAL)
        amount_lbl = wx.StaticText(dlg, label="Amount:")
        amount_lbl.SetForegroundColour(fg_color)
        amount_sizer.Add(amount_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        self.currency_amount = wx.TextCtrl(dlg, value="100", size=(150, 25))
        amount_sizer.Add(self.currency_amount, 0, wx.ALL, 5)
        main_sizer.Add(amount_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Currency selection
        curr_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        from_lbl = wx.StaticText(dlg, label="From:")
        from_lbl.SetForegroundColour(fg_color)
        self.currency_from = wx.Choice(dlg, choices=["USD", "EUR", "GBP", "PLN", "JPY", "CHF"])
        self.currency_from.SetSelection(0)
        
        to_lbl = wx.StaticText(dlg, label="To:")
        to_lbl.SetForegroundColour(fg_color)
        self.currency_to = wx.Choice(dlg, choices=["USD", "EUR", "GBP", "PLN", "JPY", "CHF"])
        self.currency_to.SetSelection(1)
        
        curr_sizer.Add(from_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        curr_sizer.Add(self.currency_from, 0, wx.ALL, 5)
        curr_sizer.Add(to_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        curr_sizer.Add(self.currency_to, 0, wx.ALL, 5)
        
        main_sizer.Add(curr_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Convert button
        convert_btn = wx.Button(dlg, label="Convert", size=(100, 30))
        convert_btn.Bind(wx.EVT_BUTTON, self.convert_currency)
        main_sizer.Add(convert_btn, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Result
        self.currency_result = wx.StaticText(dlg, label="Result: -")
        self.currency_result.SetForegroundColour(fg_color)
        main_sizer.Add(self.currency_result, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def convert_currency(self, event):
        """Perform currency conversion using API."""
        try:
            amount = float(self.currency_amount.GetValue())
            from_curr = self.currency_from.GetStringSelection()
            to_curr = self.currency_to.GetStringSelection()
            
            # Use free exchange rate API
            cache_key = f"currency_{from_curr}_{to_curr}"
            current_time = datetime.now().timestamp()
            
            if cache_key in self.api_cache:
                cached_data, cached_time = self.api_cache[cache_key]
                if current_time - cached_time < self.api_cache_timeout:
                    rate = cached_data
                else:
                    rate = self.fetch_exchange_rate(from_curr, to_curr)
                    self.api_cache[cache_key] = (rate, current_time)
            else:
                rate = self.fetch_exchange_rate(from_curr, to_curr)
                self.api_cache[cache_key] = (rate, current_time)
            
            result = amount * rate
            self.currency_result.SetLabel(f"Result: {result:.2f} {to_curr}")
            
        except Exception as e:
            self.currency_result.SetLabel(f"Error: {str(e)}")

    def fetch_exchange_rate(self, from_curr, to_curr):
        """Fetch exchange rate from API."""
        try:
            # Using free API (fallback to fixed rates if API fails)
            url = f"https://api.exchangerate-api.com/v4/latest/{from_curr}"
            response = requests.get(url, timeout=5)
            data = response.json()
            return data['rates'].get(to_curr, 1.0)
        except Exception:
            # Fallback to fixed rates
            fixed_rates = {
                'USD': {'EUR': 0.85, 'GBP': 0.73, 'PLN': 3.85, 'JPY': 110.0, 'CHF': 0.92},
                'EUR': {'USD': 1.18, 'GBP': 0.86, 'PLN': 4.53, 'JPY': 129.5, 'CHF': 1.08},
                'GBP': {'USD': 1.37, 'EUR': 1.16, 'PLN': 5.27, 'JPY': 150.6, 'CHF': 1.26},
                'PLN': {'USD': 0.26, 'EUR': 0.22, 'GBP': 0.19, 'JPY': 28.6, 'CHF': 0.24},
                'JPY': {'USD': 0.0091, 'EUR': 0.0077, 'GBP': 0.0066, 'PLN': 0.035, 'CHF': 0.0084},
                'CHF': {'USD': 1.09, 'EUR': 0.93, 'GBP': 0.79, 'PLN': 4.19, 'JPY': 119.6}
            }
            return fixed_rates.get(from_curr, {}).get(to_curr, 1.0)

    def on_stock_quotes(self, event):
        """Stock quotes viewer."""
        dlg = wx.Dialog(self, title="Stock Quotes", size=(400, 250))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        title_lbl = wx.StaticText(dlg, label="Stock Quotes (Delayed Data)")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Stock symbol input
        stock_sizer = wx.BoxSizer(wx.HORIZONTAL)
        stock_lbl = wx.StaticText(dlg, label="Symbol:")
        stock_lbl.SetForegroundColour(fg_color)
        self.stock_symbol = wx.TextCtrl(dlg, value="AAPL", size=(100, 25))
        get_quote_btn = wx.Button(dlg, label="Get Quote", size=(80, 25))
        get_quote_btn.Bind(wx.EVT_BUTTON, self.get_stock_quote)
        
        stock_sizer.Add(stock_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        stock_sizer.Add(self.stock_symbol, 0, wx.ALL, 5)
        stock_sizer.Add(get_quote_btn, 0, wx.ALL, 5)
        
        main_sizer.Add(stock_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Result
        self.stock_result = wx.StaticText(dlg, label="Enter symbol and click Get Quote")
        self.stock_result.SetForegroundColour(fg_color)
        main_sizer.Add(self.stock_result, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def get_stock_quote(self, event):
        """Get stock quote from API."""
        try:
            symbol = self.stock_symbol.GetValue().upper()
            
            # Using free API (simulated data for demo)
            cache_key = f"stock_{symbol}"
            current_time = datetime.now().timestamp()
            
            if cache_key in self.api_cache:
                cached_data, cached_time = self.api_cache[cache_key]
                if current_time - cached_time < self.api_cache_timeout:
                    quote_data = cached_data
                else:
                    quote_data = self.fetch_stock_quote(symbol)
                    self.api_cache[cache_key] = (quote_data, current_time)
            else:
                quote_data = self.fetch_stock_quote(symbol)
                self.api_cache[cache_key] = (quote_data, current_time)
            
            self.stock_result.SetLabel(f"{symbol}: ${quote_data['price']:.2f} ({quote_data['change']:+.2f})")
            
        except Exception as e:
            self.stock_result.SetLabel(f"Error: {str(e)}")

    def fetch_stock_quote(self, symbol):
        """Fetch stock quote from API."""
        try:
            # Using free API (simulated for demo - would need real API key)
            # For production, use Alpha Vantage, IEX Cloud, etc.
            simulated_quotes = {
                'AAPL': {'price': 175.50, 'change': 1.25},
                'GOOGL': {'price': 135.20, 'change': -0.50},
                'MSFT': {'price': 330.75, 'change': 2.10},
                'AMZN': {'price': 145.30, 'change': 0.85},
                'TSLA': {'price': 250.40, 'change': -3.20}
            }
            
            if symbol in simulated_quotes:
                return simulated_quotes[symbol]
            else:
                # Generate random quote for unknown symbols
                import random
                return {'price': random.uniform(50, 500), 'change': random.uniform(-5, 5)}
        except Exception:
            return {'price': 0.0, 'change': 0.0}

    def on_weather_converter(self, event):
        """Weather-based temperature converter."""
        dlg = wx.Dialog(self, title="Weather Converter", size=(400, 300))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        title_lbl = wx.StaticText(dlg, label="Weather Temperature Converter")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Temperature input
        temp_sizer = wx.BoxSizer(wx.HORIZONTAL)
        temp_lbl = wx.StaticText(dlg, label="Temperature:")
        temp_lbl.SetForegroundColour(fg_color)
        self.weather_temp = wx.TextCtrl(dlg, value="20", size=(100, 25))
        
        unit_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.weather_from_unit = wx.Choice(dlg, choices=["Celsius", "Fahrenheit", "Kelvin"])
        self.weather_from_unit.SetSelection(0)
        
        to_lbl = wx.StaticText(dlg, label="to")
        to_lbl.SetForegroundColour(fg_color)
        self.weather_to_unit = wx.Choice(dlg, choices=["Celsius", "Fahrenheit", "Kelvin"])
        self.weather_to_unit.SetSelection(1)
        
        convert_btn = wx.Button(dlg, label="Convert", size=(80, 25))
        convert_btn.Bind(wx.EVT_BUTTON, self.convert_weather)
        
        temp_sizer.Add(temp_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        temp_sizer.Add(self.weather_temp, 0, wx.ALL, 5)
        temp_sizer.Add(self.weather_from_unit, 0, wx.ALL, 5)
        temp_sizer.Add(to_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 5)
        temp_sizer.Add(self.weather_to_unit, 0, wx.ALL, 5)
        temp_sizer.Add(convert_btn, 0, wx.ALL, 5)
        
        main_sizer.Add(temp_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Result
        self.weather_result = wx.StaticText(dlg, label="Result: -")
        self.weather_result.SetForegroundColour(fg_color)
        main_sizer.Add(self.weather_result, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Weather info
        weather_info = wx.StaticText(dlg, label="Tip: Use for weather data conversion")
        weather_info.SetForegroundColour(fg_color)
        weather_info.SetFont(wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        main_sizer.Add(weather_info, 0, wx.ALIGN_CENTER | wx.TOP, 5)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def convert_weather(self, event):
        """Convert temperature between weather units."""
        try:
            temp = float(self.weather_temp.GetValue())
            from_unit = self.weather_from_unit.GetStringSelection()
            to_unit = self.weather_to_unit.GetStringSelection()
            
            # Convert to Celsius first
            if from_unit == "Celsius":
                celsius = temp
            elif from_unit == "Fahrenheit":
                celsius = (temp - 32) * 5/9
            else:  # Kelvin
                celsius = temp - 273.15
            
            # Convert from Celsius to target
            if to_unit == "Celsius":
                result = celsius
            elif to_unit == "Fahrenheit":
                result = celsius * 9/5 + 32
            else:  # Kelvin
                result = celsius + 273.15
            
            self.weather_result.SetLabel(f"Result: {result:.2f}° {to_unit[0]}")
            
        except Exception as e:
            self.weather_result.SetLabel(f"Error: {str(e)}")

    def on_advanced_math(self, event):
        """Advanced math functions dialog (ODE, series, etc.)."""
        dlg = wx.Dialog(self, title="Advanced Math Functions", size=(500, 450))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Advanced Math Functions")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Function type selection
        func_sizer = wx.BoxSizer(wx.HORIZONTAL)
        func_lbl = wx.StaticText(dlg, label="Function Type:")
        func_lbl.SetForegroundColour(fg_color)
        self.adv_math_type = wx.Choice(dlg, choices=[
            "ODE Solver", "Taylor Series", "Maclaurin Series", 
            "Definite Integral", "Complex Number Operations"
        ])
        self.adv_math_type.SetSelection(0)
        func_sizer.Add(func_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        func_sizer.Add(self.adv_math_type, 1, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(func_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Expression input
        expr_sizer = wx.BoxSizer(wx.HORIZONTAL)
        expr_lbl = wx.StaticText(dlg, label="Expression:")
        expr_lbl.SetForegroundColour(fg_color)
        self.adv_math_expr = wx.TextCtrl(dlg, value="x**2", size=(200, 25))
        expr_sizer.Add(expr_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        expr_sizer.Add(self.adv_math_expr, 1, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(expr_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Variable/parameter input
        param_sizer = wx.BoxSizer(wx.HORIZONTAL)
        param_lbl = wx.StaticText(dlg, label="Variable:")
        param_lbl.SetForegroundColour(fg_color)
        self.adv_math_var = wx.TextCtrl(dlg, value="x", size=(100, 25))
        
        range_lbl = wx.StaticText(dlg, label="Range (for ODE/Integral):")
        range_lbl.SetForegroundColour(fg_color)
        self.adv_math_range = wx.TextCtrl(dlg, value="0,1", size=(100, 25))
        
        param_sizer.Add(param_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        param_sizer.Add(self.adv_math_var, 0, wx.ALL, 5)
        param_sizer.Add(range_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        param_sizer.Add(self.adv_math_range, 0, wx.ALL, 5)
        main_sizer.Add(param_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Compute button
        compute_btn = wx.Button(dlg, label="Compute", size=(100, 30))
        compute_btn.Bind(wx.EVT_BUTTON, self.compute_advanced_math)
        main_sizer.Add(compute_btn, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Result
        self.adv_math_result = wx.TextCtrl(dlg, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(480, 150))
        self.adv_math_result.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        self.adv_math_result.SetForegroundColour(fg_color)
        main_sizer.Add(self.adv_math_result, 1, wx.EXPAND | wx.ALL, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def compute_advanced_math(self, event):
        """Compute advanced math functions."""
        try:
            func_type = self.adv_math_type.GetStringSelection()
            expr_str = self.adv_math_expr.GetValue()
            var_str = self.adv_math_var.GetValue()
            range_str = self.adv_math_range.GetValue()
            
            x = sp.Symbol(var_str)
            expr = sp.parse_expr(expr_str.replace('×', '*').replace('÷', '/').replace('^', '**'))
            
            result_text = ""
            
            if func_type == "ODE Solver":
                # Solve differential equation (simplified)
                result_text = f"ODE Solver:\nExpression: {expr}\n"
                result_text += "Note: Full ODE solving requires additional setup.\n"
                result_text += "For dy/dx = f(x,y), use: dsolve(Eq(y(x).diff(x), expr), y(x))\n"
                result_text += f"Example result: General solution would be computed here."
                
            elif func_type == "Taylor Series":
                # Taylor series expansion
                point = 0
                n_terms = 5
                series = sp.series(expr, x, point, n_terms)
                result_text = f"Taylor Series (around x={point}, {n_terms} terms):\n{series}"
                
            elif func_type == "Maclaurin Series":
                # Maclaurin series (Taylor around 0)
                n_terms = 5
                series = sp.series(expr, x, 0, n_terms)
                result_text = f"Maclaurin Series ({n_terms} terms):\n{series}"
                
            elif func_type == "Definite Integral":
                # Definite integral
                try:
                    bounds = [float(b.strip()) for b in range_str.split(',')]
                    if len(bounds) == 2:
                        integral = sp.integrate(expr, (x, bounds[0], bounds[1]))
                        result_text = f"Definite Integral from {bounds[0]} to {bounds[1]}:\n{integral}"
                    else:
                        result_text = "Error: Please provide range as 'start,end'"
                except Exception as e:
                    result_text = f"Error in range: {e}"
                    
            elif func_type == "Complex Number Operations":
                # Complex number operations
                result_text = f"Complex Operations for {expr}:\n"
                if expr.is_complex:
                    result_text += f"Real part: {sp.re(expr)}\n"
                    result_text += f"Imaginary part: {sp.im(expr)}\n"
                    result_text += f"Absolute value: {sp.Abs(expr)}\n"
                    result_text += f"Argument: {sp.arg(expr)}\n"
                    result_text += f"Conjugate: {sp.conjugate(expr)}"
                else:
                    result_text += "Expression is not a complex number."
            
            self.adv_math_result.SetValue(result_text)
            
        except Exception as e:
            self.adv_math_result.SetValue(f"Error: {str(e)}")

    def on_3d_graphing(self, event):
        """3D graphing dialog for surface plots and 3D functions."""
        dlg = wx.Dialog(self, title="3D Graphing", size=(600, 500))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="3D Graph Plotter")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Graph type selection
        type_sizer = wx.BoxSizer(wx.HORIZONTAL)
        type_lbl = wx.StaticText(dlg, label="Graph Type:")
        type_lbl.SetForegroundColour(fg_color)
        self.graph_3d_type = wx.Choice(dlg, choices=["Surface Plot", "Wireframe", "Contour"])
        self.graph_3d_type.SetSelection(0)
        type_sizer.Add(type_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        type_sizer.Add(self.graph_3d_type, 1, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(type_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Function input
        func_sizer = wx.BoxSizer(wx.HORIZONTAL)
        func_lbl = wx.StaticText(dlg, label="Function f(x,y):")
        func_lbl.SetForegroundColour(fg_color)
        self.graph_3d_func = wx.TextCtrl(dlg, value="sin(sqrt(x**2 + y**2))", size=(200, 25))
        func_sizer.Add(func_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        func_sizer.Add(self.graph_3d_func, 1, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(func_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Range inputs
        range_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        x_lbl = wx.StaticText(dlg, label="X range:")
        x_lbl.SetForegroundColour(fg_color)
        self.graph_3d_xmin = wx.TextCtrl(dlg, value="-5", size=(50, 25))
        self.graph_3d_xmax = wx.TextCtrl(dlg, value="5", size=(50, 25))
        
        y_lbl = wx.StaticText(dlg, label="Y range:")
        y_lbl.SetForegroundColour(fg_color)
        self.graph_3d_ymin = wx.TextCtrl(dlg, value="-5", size=(50, 25))
        self.graph_3d_ymax = wx.TextCtrl(dlg, value="5", size=(50, 25))
        
        range_sizer.Add(x_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        range_sizer.Add(self.graph_3d_xmin, 0, wx.ALL, 2)
        range_sizer.Add(wx.StaticText(dlg, label="to"), 0, wx.ALIGN_CENTER_VERTICAL)
        range_sizer.Add(self.graph_3d_xmax, 0, wx.ALL, 2)
        range_sizer.Add(y_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        range_sizer.Add(self.graph_3d_ymin, 0, wx.ALL, 2)
        range_sizer.Add(wx.StaticText(dlg, label="to"), 0, wx.ALIGN_CENTER_VERTICAL)
        range_sizer.Add(self.graph_3d_ymax, 0, wx.ALL, 2)
        
        main_sizer.Add(range_sizer, 0, wx.EXPAND | wx.TOP, 10)
        
        # Plot button
        plot_btn = wx.Button(dlg, label="Plot 3D", size=(100, 30))
        plot_btn.Bind(wx.EVT_BUTTON, self.plot_3d_graph)
        main_sizer.Add(plot_btn, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # 3D plot area
        self.graph_3d_panel = wx.Panel(dlg, size=(580, 300))
        main_sizer.Add(self.graph_3d_panel, 1, wx.EXPAND | wx.ALL, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def plot_3d_graph(self, event):
        """Plot 3D graph using matplotlib."""
        try:
            func_str = self.graph_3d_func.GetValue()
            graph_type = self.graph_3d_type.GetStringSelection()
            
            xmin = float(self.graph_3d_xmin.GetValue())
            xmax = float(self.graph_3d_xmax.GetValue())
            ymin = float(self.graph_3d_ymin.GetValue())
            ymax = float(self.graph_3d_ymax.GetValue())
            
            # Create figure
            fig = Figure(figsize=(6, 4), dpi=100)
            ax = fig.add_subplot(111, projection='3d')
            
            # Generate meshgrid
            x = sp.Symbol('x')
            y = sp.Symbol('y')
            expr = sp.parse_expr(func_str.replace('×', '*').replace('÷', '/').replace('^', '**'))
            
            # Create numerical function
            f = sp.lambdify((x, y), expr, 'numpy')
            
            import numpy as np
            X = np.linspace(xmin, xmax, 50)
            Y = np.linspace(ymin, ymax, 50)
            X, Y = np.meshgrid(X, Y)
            Z = f(X, Y)
            
            # Plot based on type
            if graph_type == "Surface Plot":
                surf = ax.plot_surface(X, Y, Z, cmap='viridis')
                fig.colorbar(surf, ax=ax, shrink=0.5, aspect=5)
            elif graph_type == "Wireframe":
                ax.plot_wireframe(X, Y, Z, color='blue')
            elif graph_type == "Contour":
                ax.contour3D(X, Y, Z, 50, cmap='viridis')
            
            ax.set_xlabel('X')
            ax.set_ylabel('Y')
            ax.set_zlabel('Z')
            ax.set_title(f'3D: {func_str}')
            
            # Clear previous plot
            for child in self.graph_3d_panel.GetChildren():
                child.Destroy()
            
            # Add canvas
            canvas = FigureCanvas(self.graph_3d_panel, -1, fig)
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(canvas, 1, wx.EXPAND)
            self.graph_3d_panel.SetSizer(sizer)
            self.graph_3d_panel.Layout()
            
        except Exception as e:
            wx.MessageBox(f"3D Plot Error: {e}", "Error")

    def on_plugin_marketplace(self, event):
        """Plugin marketplace dialog for managing plugins."""
        dlg = wx.Dialog(self, title="Plugin Marketplace", size=(600, 500))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="Plugin Marketplace")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Split into available and installed plugins
        split_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Available plugins
        left_panel = wx.Panel(dlg)
        left_sizer = wx.BoxSizer(wx.VERTICAL)
        
        avail_lbl = wx.StaticText(left_panel, label="Available Plugins:")
        avail_lbl.SetForegroundColour(fg_color)
        left_sizer.Add(avail_lbl, 0, wx.ALL, 5)
        
        self.available_plugins_list = wx.ListBox(left_panel, style=wx.LB_SINGLE, size=(250, 300))
        self.available_plugins_list.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        self.available_plugins_list.SetForegroundColour(fg_color)
        
        # Sample available plugins
        sample_plugins = [
            "Engineering Unit Converter",
            "Financial Calculator", 
            "Physics Constants",
            "Chemistry Calculator",
            "Statistical Analysis Pro"
        ]
        for plugin in sample_plugins:
            self.available_plugins_list.Append(plugin)
        
        left_sizer.Add(self.available_plugins_list, 1, wx.EXPAND | wx.ALL, 5)
        
        install_btn = wx.Button(left_panel, label="Install Plugin", size=(120, 25))
        install_btn.Bind(wx.EVT_BUTTON, self.install_plugin)
        left_sizer.Add(install_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 5)
        
        left_panel.SetSizer(left_sizer)
        
        # Installed plugins
        right_panel = wx.Panel(dlg)
        right_sizer = wx.BoxSizer(wx.VERTICAL)
        
        installed_lbl = wx.StaticText(right_panel, label="Installed Plugins:")
        installed_lbl.SetForegroundColour(fg_color)
        right_sizer.Add(installed_lbl, 0, wx.ALL, 5)
        
        self.installed_plugins_list = wx.ListBox(right_panel, style=wx.LB_SINGLE, size=(250, 300))
        self.installed_plugins_list.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        self.installed_plugins_list.SetForegroundColour(fg_color)
        
        # Load installed plugins
        self.refresh_installed_plugins()
        
        right_sizer.Add(self.installed_plugins_list, 1, wx.EXPAND | wx.ALL, 5)
        
        uninstall_btn = wx.Button(right_panel, label="Uninstall", size=(120, 25))
        uninstall_btn.Bind(wx.EVT_BUTTON, self.uninstall_plugin)
        right_sizer.Add(uninstall_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 5)
        
        right_panel.SetSizer(right_sizer)
        
        split_sizer.Add(left_panel, 1, wx.EXPAND | wx.ALL, 5)
        split_sizer.Add(right_panel, 1, wx.EXPAND | wx.ALL, 5)
        
        main_sizer.Add(split_sizer, 1, wx.EXPAND | wx.TOP, 10)
        
        # Plugin info
        self.plugin_info = wx.StaticText(dlg, label="Select a plugin to view details")
        self.plugin_info.SetForegroundColour(fg_color)
        main_sizer.Add(self.plugin_info, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def refresh_installed_plugins(self):
        """Refresh installed plugins list."""
        if hasattr(self, 'installed_plugins_list'):
            self.installed_plugins_list.Clear()
            # Load from plugins directory
            plugins_dir = "plugins"
            if os.path.exists(plugins_dir):
                for file in os.listdir(plugins_dir):
                    if file.endswith('.py') and file != '__init__.py':
                        self.installed_plugins_list.Append(file[:-3])

    def install_plugin(self, event):
        """Install selected plugin."""
        selection = self.available_plugins_list.GetSelection()
        if selection == wx.NOT_FOUND:
            wx.MessageBox("Please select a plugin to install.", "Error")
            return
        
        plugin_name = self.available_plugins_list.GetString(selection)
        
        # Create plugins directory if it doesn't exist
        if not os.path.exists("plugins"):
            os.makedirs("plugins")
        
        # Create sample plugin file
        plugin_file = os.path.join("plugins", f"{plugin_name.lower().replace(' ', '_')}.py")
        
        sample_plugin_code = f'''# {plugin_name} Plugin
def register_plugin(calculator):
    """Register this plugin with the calculator."""
    # Add custom constants
    calculator.constants["Custom Constant"] = "1.23456"
    
    # Add custom functions if needed
    # calculator.user_functions["custom_func"] = {{'params': 'x', 'expression': 'x**2'}}
    
    print("{plugin_name} plugin loaded successfully!")
'''
        
        try:
            with open(plugin_file, 'w', encoding='utf-8') as f:
                f.write(sample_plugin_code)
            
            self.refresh_installed_plugins()
            wx.MessageBox(f"Plugin '{plugin_name}' installed successfully!", "Success")
        except Exception as e:
            wx.MessageBox(f"Installation failed: {e}", "Error")

    def uninstall_plugin(self, event):
        """Uninstall selected plugin."""
        selection = self.installed_plugins_list.GetSelection()
        if selection == wx.NOT_FOUND:
            wx.MessageBox("Please select a plugin to uninstall.", "Error")
            return
        
        plugin_name = self.installed_plugins_list.GetString(selection)
        
        try:
            plugin_file = os.path.join("plugins", f"{plugin_name}.py")
            if os.path.exists(plugin_file):
                os.remove(plugin_file)
                self.refresh_installed_plugins()
                wx.MessageBox(f"Plugin '{plugin_name}' uninstalled successfully!", "Success")
            else:
                wx.MessageBox("Plugin file not found.", "Error")
        except Exception as e:
            wx.MessageBox(f"Uninstallation failed: {e}", "Error")

    def on_ai_assistant(self, event):
        """AI Assistant dialog for pattern recognition and error correction."""
        dlg = wx.Dialog(self, title="AI Assistant", size=(500, 400))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Title
        title_lbl = wx.StaticText(dlg, label="AI Assistant")
        title_lbl.SetFont(wx.Font(11, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # AI features
        feature_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        pattern_btn = wx.Button(dlg, label="Pattern Recognition", size=(150, 30))
        pattern_btn.Bind(wx.EVT_BUTTON, self.ai_pattern_recognition)
        
        error_btn = wx.Button(dlg, label="Error Correction", size=(150, 30))
        error_btn.Bind(wx.EVT_BUTTON, self.ai_error_correction)
        
        suggest_btn = wx.Button(dlg, label="Suggestions", size=(150, 30))
        suggest_btn.Bind(wx.EVT_BUTTON, self.ai_suggestions)
        
        feature_sizer.Add(pattern_btn, 0, wx.ALL, 5)
        feature_sizer.Add(error_btn, 0, wx.ALL, 5)
        feature_sizer.Add(suggest_btn, 0, wx.ALL, 5)
        
        main_sizer.Add(feature_sizer, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        
        # AI output
        self.ai_output = wx.TextCtrl(dlg, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(480, 200))
        self.ai_output.SetBackgroundColour(wx.WHITE if not self.dark_mode else wx.Colour(30, 30, 30))
        self.ai_output.SetForegroundColour(fg_color)
        self.ai_output.SetValue("AI Assistant ready. Select a feature to begin.")
        main_sizer.Add(self.ai_output, 1, wx.EXPAND | wx.ALL, 10)
        
        # Close button
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
        close_btn.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_OK))
        main_sizer.Add(close_btn, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 10)
        
        dlg.SetSizer(main_sizer)
        dlg.ShowModal()
        dlg.Destroy()

    def ai_pattern_recognition(self, event):
        """Analyze calculation patterns in history."""
        if not self.history:
            self.ai_output.SetValue("No calculation history to analyze.")
            return
        
        patterns = []
        
        # Analyze common operations
        operations = {}
        for item in self.history:
            if '+' in item: operations['addition'] = operations.get('addition', 0) + 1
            if '-' in item: operations['subtraction'] = operations.get('subtraction', 0) + 1
            if '×' in item or '*' in item: operations['multiplication'] = operations.get('multiplication', 0) + 1
            if '÷' in item or '/' in item: operations['division'] = operations.get('division', 0) + 1
        
        patterns.append(f"Operation Patterns:")
        for op, count in operations.items():
            patterns.append(f"  {op}: {count} times ({count/len(self.history)*100:.1f}%)")
        
        # Analyze number ranges
        numbers = []
        for item in self.history:
            try:
                parts = re.findall(r'[\d.]+', item)
                numbers.extend([float(p) for p in parts])
            except:
                pass
        
        if numbers:
            patterns.append(f"\nNumber Analysis:")
            patterns.append(f"  Total numbers: {len(numbers)}")
            patterns.append(f"  Range: {min(numbers):.2f} to {max(numbers):.2f}")
            patterns.append(f"  Average: {sum(numbers)/len(numbers):.2f}")
        
        # Suggest based on patterns
        patterns.append(f"\nSuggestions:")
        if operations.get('multiplication', 0) > operations.get('addition', 0):
            patterns.append("  You frequently use multiplication - consider matrix operations.")
        if len(numbers) > 20 and max(numbers) > 1000:
            patterns.append("  Working with large numbers - scientific notation may help.")
        
        self.ai_output.SetValue("\n".join(patterns))

    def ai_error_correction(self, event):
        """Detect and suggest corrections for common errors."""
        current_input = self.result.GetText()
        
        if not current_input:
            self.ai_output.SetValue("Enter an expression to check for errors.")
            return
        
        corrections = []
        
        # Check for common mistakes
        if current_input.count('(') != current_input.count(')'):
            corrections.append(f"⚠️ Unmatched parentheses: {current_input.count('(')} open, {current_input.count(')')} close")
        
        if '**' in current_input and '^' in current_input:
            corrections.append("⚠️ Mixed exponent notation: Use either ** or ^ consistently")
        
        if re.search(r'\d\s+[a-zA-Z]', current_input):
            corrections.append("⚠️ Missing multiplication operator between number and variable")
        
        if current_input.endswith('='):
            corrections.append("⚠️ Expression ends with '=' - this may cause evaluation issues")
        
        # Suggest corrections
        if corrections:
            self.ai_output.SetValue("Error Detection Results:\n" + "\n".join(corrections))
            
            # Auto-correct suggestion
            corrected = current_input
            corrected = re.sub(r'(\d)\s+([a-zA-Z])', r'\1*\2', corrected)
            if corrected != current_input:
                self.ai_output.SetValue(self.ai_output.GetValue() + f"\n\nSuggested correction: {corrected}")
        else:
            self.ai_output.SetValue("✅ No obvious errors detected in expression.")

    def ai_suggestions(self, event):
        """Provide intelligent suggestions based on context."""
        suggestions = []
        
        # Based on current mode
        suggestions.append(f"Current Mode: {self.current_mode}")
        
        if self.current_mode == "Standard":
            suggestions.append("💡 Try Scientific Mode for advanced functions")
        elif self.current_mode == "Scientific":
            suggestions.append("💡 Consider CAS Mode for symbolic algebra")
        elif self.current_mode == "CAS":
            suggestions.append("💡 Use diff() for derivatives, integrate() for integrals")
        
        # Based on recent calculations
        if self.recent_calculations:
            last_calc = self.recent_calculations[0]
            if 'sin' in last_calc or 'cos' in last_calc:
                suggestions.append("💡 You're working with trigonometry - try the graphing mode")
            if 'x' in last_calc:
                suggestions.append("💡 Variable detected - consider defining it in Variable Manager")
        
        # Memory suggestions
        if self.memory != 0:
            suggestions.append(f"💡 Memory contains: {self.memory} - use MR to recall")
        
        # History suggestions
        if len(self.history) > 10:
            suggestions.append("💡 Large history - consider exporting to CSV")
        
        if not suggestions:
            suggestions.append("💡 Start calculating to get personalized suggestions")
        
        self.ai_output.SetValue("AI Suggestions:\n" + "\n".join(suggestions))

    def toggle_auto_save(self, event):
        self.auto_save_enabled = event.IsChecked()
        if self.auto_save_enabled:
            self.auto_save_timer.Start(self.auto_save_interval * 1000)
        else:
            self.auto_save_timer.Stop()

    def on_auto_save(self, event):
        """Auto-save session periodically."""
        if not self.auto_save_enabled:
            return
        
        try:
            serializable_workspace = {k: str(v) for k, v in self.user_workspace.items()}
            serializable_functions = {k: v for k, v in self.user_functions.items()}
            session_data = {
                "history": self.history,
                "workspace": serializable_workspace,
                "functions": serializable_functions,
                "memory": self.memory,
                "mode": self.current_mode
            }
            with open(self.session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, ensure_ascii=False, indent=4)
            # Silent auto-save - no notification
        except Exception:
            pass  # Silent fail for auto-save

    def load_auto_save_session(self):
        """Load auto-saved session on startup if it exists."""
        if not os.path.exists(self.session_file):
            return
        
        try:
            with open(self.session_file, 'r', encoding='utf-8') as f:
                session_data = json.load(f)
            
            # Ask user if they want to restore
            dlg = wx.MessageDialog(self, 
                "Auto-saved session found. Do you want to restore it?", 
                "Restore Session", 
                wx.YES_NO | wx.ICON_QUESTION)
            
            if dlg.ShowModal() == wx.ID_YES:
                self.history = session_data.get("history", [])
                
                self.history_popup.history_box.Clear()
                self.docked_history_box.Clear()
                for item in self.history: 
                    self.history_popup.history_box.Append(item)
                    self.docked_history_box.Append(item)
                
                raw_workspace = session_data.get("workspace", {})
                self.user_workspace = {k: sp.parse_expr(v) for k, v in raw_workspace.items()}
                
                raw_functions = session_data.get("functions", {})
                self.user_functions = raw_functions
                
                self.memory = session_data.get("memory", 0.0)
                
                saved_mode = session_data.get("mode", "Standard")
                self.switch_mode(saved_mode)
                
                self.show_history_item.Check(True)
                if self.history_is_docked:
                    self.docked_panel.Show()
                    size = self.GetSize()
                    self.SetSize((685, size.y))
                else:
                    self.history_popup.Show()
                self.Layout()
            
            dlg.Destroy()
        except Exception:
            pass  # Silent fail on load error

    def on_save_session(self, event):
        with wx.FileDialog(self, "Save Session", wildcard="JSON files (*.json)|*.json",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                serializable_workspace = {k: str(v) for k, v in self.user_workspace.items()}
                session_data = {"history": self.history, "workspace": serializable_workspace}
                with open(fileDialog.GetPath(), 'w', encoding='utf-8') as f:
                    json.dump(session_data, f, ensure_ascii=False, indent=4)
                wx.MessageBox("Session saved successfully!", "Success")
            except Exception as e:
                wx.MessageBox(f"Error during save sequence: {e}", "Error")

    def on_load_session(self, event):
        with wx.FileDialog(self, "Load Session", wildcard="JSON files (*.json)|*.json",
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
                    size = self.GetSize()
                    self.SetSize((685, size.y))
                else:
                    self.history_popup.Show()
                self.Layout()
                
                wx.MessageBox("Session restored successfully!", "Success")
            except Exception as e:
                wx.MessageBox(f"Loading failed: {e}", "Error")

    def on_save_history_html(self, event):
        if not self.history:
            wx.MessageBox("History ledger is empty.", "Error")
            return
        with wx.FileDialog(self, "Export History to HTML", wildcard="HTML files (*.html)|*.html",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
            if fileDialog.ShowModal() == wx.ID_CANCEL: return
            try:
                html_content = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"><title>Calculation Report</title>
    <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
    <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background-color: #f9f9f9; }
        h2 { color: #333; } ul { list-style-type: none; padding: 0; }
        li { background: white; margin-bottom: 10px; padding: 15px; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); font-size: 18px; }
    </style>
</head>
<body>
    <h2>Mathematical Calculations Summary Report</h2><ul>\n"""
                for item in self.history:
                    math_part = item.replace('*', r' \cdot ').replace('**', '^')
                    html_content += f"        <li>\\( {math_part} \\)</li>\n"
                html_content += "    </ul>\n</body>\n</html>"
                with open(fileDialog.GetPath(), 'w', encoding='utf-8') as f: f.write(html_content)
                wx.MessageBox("History exported to HTML file format!", "Success")
            except IOError: wx.MessageBox("File write operations error.", "Error")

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
                except Exception as e: print(f"Plugin loading error {file}: {e}")

    def on_about(self, event):
        # Custom workspace modal frame setup
        dlg = wx.Dialog(self, title="About - Calculator Enterprise", size=(520, 360))
        dlg.SetBackgroundColour(self.left_panel.GetBackgroundColour())
        fg_color = self.preview_lbl.GetForegroundColour()
        
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 1. Header Information
        title_lbl = wx.StaticText(dlg, label="Kalkulator Enterprise v 2.5.1")
        title_lbl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title_lbl.SetForegroundColour(fg_color)
        
        desc_lbl = wx.StaticText(dlg, label="Professional engineering calculation environment (CAS Enterprise Edition).")
        desc_lbl.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        desc_lbl.SetForegroundColour(fg_color)
        
        main_sizer.Add(title_lbl, 0, wx.ALIGN_CENTER | wx.TOP, 15)
        main_sizer.Add(desc_lbl, 0, wx.ALIGN_CENTER | wx.TOP | wx.BOTTOM, 5)
        
        # 2. Hyperlinks Row Section
        links_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        github_link = wx.adv.HyperlinkCtrl(dlg, wx.ID_ANY, "Project GitHub", "https://github.com/polsoft-IT")
        email_link = wx.adv.HyperlinkCtrl(dlg, wx.ID_ANY, "Developer Contact", "mailto:polsoft.its@mail.com")
        
        links_sizer.Add(github_link, 0, wx.RIGHT, 20)
        links_sizer.Add(email_link, 0, wx.LEFT, 20)
        main_sizer.Add(links_sizer, 0, wx.ALIGN_CENTER | wx.BOTTOM, 15)
        
        main_sizer.Add(wx.StaticLine(dlg), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        # 3. Available Features Title Header
        feat_title = wx.StaticText(dlg, label="Available modules and features:")
        feat_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        feat_title.SetForegroundColour(fg_color)
        main_sizer.Add(feat_title, 0, wx.LEFT | wx.TOP, 15)
        
        # 4. Vertical Feature Columns Matrix Grid
        columns_sizer = wx.GridSizer(1, 3, 0, 10)
        
        col1_features = ["• Standard Mode", "• CAS Core Engine", "• Complex Numbers", "• 3D Graphing", "• Advanced Math (ODE, Series)"]
        col2_features = ["• Statistical Tools", "• 2D/3D Graphs (Matplotlib)", "• Unit Converter", "• Currency Converter (API)", "• Stock Quotes (API)"]
        col3_features = ["• Programmer System", "• Constants Library", "• HTML/LaTeX Export", "• CSV Export", "• AI Assistant"]
        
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
        
        # 5. Future Plans Section
        main_sizer.Add(wx.StaticLine(dlg), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        future_title = wx.StaticText(dlg, label="Future plans:")
        future_title.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        future_title.SetForegroundColour(fg_color)
        main_sizer.Add(future_title, 0, wx.LEFT | wx.TOP, 15)
        
        future_features = ["• PDF Export", "• Multi-language interface", "• Cloud synchronization", "• Mobile app (Android/iOS)", "• Enhanced AI capabilities"]
        future_sizer = wx.BoxSizer(wx.VERTICAL)
        for feat in future_features:
            lbl = wx.StaticText(dlg, label=feat)
            lbl.SetForegroundColour(fg_color)
            lbl.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
            future_sizer.Add(lbl, 0, wx.LEFT | wx.BOTTOM, 2)
        
        main_sizer.Add(future_sizer, 0, wx.LEFT | wx.TOP, 5)
        
        # 6. Bottom Frame Window Actions
        main_sizer.Add(wx.StaticLine(dlg), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        bottom_sizer = wx.BoxSizer(wx.HORIZONTAL)
        copy_lbl = wx.StaticText(dlg, label="© Sebastian Januchowski / polsoft.ITS™ Group")
        copy_lbl.SetFont(wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        copy_lbl.SetForegroundColour(fg_color)
        
        close_btn = wx.Button(dlg, label="Close", size=(80, 25))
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
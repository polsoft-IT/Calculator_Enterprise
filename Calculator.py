import wx

class Calculator(wx.Frame):
    def __init__(self):
        super().__init__(None, title="PyGUI Calculator", size=(320, 420))
        panel = wx.Panel(self)

        self.result = wx.TextCtrl(panel, style=wx.TE_RIGHT)
        self.result.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        grid = wx.GridSizer(5, 4, 5, 5)

        buttons = [
            "7", "8", "9", "/",
            "4", "5", "6", "*",
            "1", "2", "3", "-",
            "0", ".", "=", "+",
            "C", "CE", "(", ")"
        ]

        for label in buttons:
            btn = wx.Button(panel, label=label, size=(70, 70))
            btn.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
            btn.Bind(wx.EVT_BUTTON, self.on_click)
            grid.Add(btn, 0, wx.EXPAND)

        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.result, 0, wx.EXPAND | wx.ALL, 10)
        vbox.Add(grid, 1, wx.EXPAND | wx.ALL, 10)

        panel.SetSizer(vbox)
        self.Centre()
        self.Show()

    def on_click(self, event):
        label = event.GetEventObject().GetLabel()
        current = self.result.GetValue()

        if label == "=":
            try:
                self.result.SetValue(str(eval(current)))
            except Exception:
                self.result.SetValue("Error")
        elif label == "C":
            self.result.SetValue("")
        elif label == "CE":
            self.result.SetValue(current[:-1])
        else:
            self.result.SetValue(current + label)


if __name__ == "__main__":
    app = wx.App()
    Calculator()
    app.MainLoop()

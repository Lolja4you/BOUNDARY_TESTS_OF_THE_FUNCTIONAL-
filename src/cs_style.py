#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import wx
import os

# ------------------ Цветовая схема CS 1.6 ------------------
BG_COLOR = wx.Colour(76, 88, 68)        # Основной фон (зеленый)
FIELD_BG = wx.Colour(62, 70, 55)        # Фон полей и кнопок
FIELD_FG = wx.Colour(255, 175, 0)       # Золотистый текст
ACCENT_COLOR = wx.Colour(255, 210, 0)   # Ярко-желтый (акцент)
BORDER_COLOR = wx.Colour(40, 45, 35)    # Темные рамки

_cs_font_face = "CS Regular"
_font_loaded = False

def load_all_fonts():
    """Регистрирует все ttf файлы из папки static и устанавливает глобальный флаг."""
    global _font_loaded
    if _font_loaded:
        return
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    if os.path.exists(static_dir):
        for file in os.listdir(static_dir):
            if file.lower().endswith('.ttf'):
                wx.Font.AddPrivateFont(os.path.join(static_dir, file))
    _font_loaded = True

def get_cs_font(size=10, bold=False, weight=None):
    """
    Возвращает шрифт CS 1.6. Если не найден – системный моноширинный.
    """
    load_all_fonts()
    
    is_bold = bold
    if weight is not None:
        is_bold = (weight == wx.FONTWEIGHT_BOLD)
    font_weight = wx.FONTWEIGHT_BOLD if is_bold else wx.FONTWEIGHT_NORMAL
    
    try:
        # Пробуем загрузить кастомный шрифт
        font = wx.Font(size, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL,
                       font_weight, faceName=_cs_font_face)
        if font.IsOk():
            return font
    except:
        pass
    # fallback – системный моноширинный
    return wx.Font(size, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, font_weight)

# --- Кастомный StaticBox ---
class CSStaticBox(wx.StaticBox):
    def __init__(self, parent, label="", *args, **kwargs):
        super().__init__(parent, label=label, *args, **kwargs)
        self.SetForegroundColour(FIELD_FG)
        self.SetBackgroundColour(BG_COLOR)
        self.SetFont(get_cs_font(16, bold=True))

# --- Кастомная Кнопка ---
class CSButton(wx.PyControl):
    def __init__(self, parent, label, size=(120, 25), id=wx.ID_ANY):
        super().__init__(parent, id=id, size=size, style=wx.BORDER_NONE)
        self.label = label
        self.hover = False
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        
        self.Bind(wx.EVT_PAINT, self.OnPaint)
        self.Bind(wx.EVT_ENTER_WINDOW, self.OnEnter)
        self.Bind(wx.EVT_LEAVE_WINDOW, self.OnLeave)
        self.Bind(wx.EVT_LEFT_DOWN, self.OnLeftDown)

    def OnPaint(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
        dc.Clear()
        
        w, h = self.GetSize()
        dc.SetBrush(wx.Brush(FIELD_BG))
        dc.SetPen(wx.Pen(BORDER_COLOR, 1))
        dc.DrawRectangle(0, 0, w, h)
        
        dc.SetFont(get_cs_font(12))
        dc.SetTextForeground(ACCENT_COLOR if self.hover else FIELD_FG)
        tw, th = dc.GetTextExtent(self.label)
        dc.DrawText(self.label, (w-tw)//2, (h-th)//2)

    def OnEnter(self, event): 
        self.hover = True
        self.Refresh()

    def OnLeave(self, event): 
        self.hover = False
        self.Refresh()

    def OnLeftDown(self, event):
        evt = wx.CommandEvent(wx.wxEVT_BUTTON, self.GetId())
        evt.SetEventObject(self)
        self.GetEventHandler().ProcessEvent(evt)

# --- Кастомный Скроллбар (визуальный стиль, не используется в ScrolledWindow) ---
class CSScrollBar(wx.PyControl):
    def __init__(self, parent, size=(18, -1)):
        super().__init__(parent, size=size, style=wx.BORDER_NONE)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.thumb_pos = 20
        self.Bind(wx.EVT_PAINT, self.OnPaint)

    def OnPaint(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        w, h = self.GetSize()
        dc.SetBrush(wx.Brush(wx.Colour(50, 55, 45)))
        dc.SetPen(wx.Pen(BORDER_COLOR, 1))
        dc.DrawRectangle(0, 0, w, h)
        dc.SetBrush(wx.Brush(FIELD_BG))
        dc.DrawRectangle(0, 0, w, 18)
        dc.DrawRectangle(0, h-18, w, 18)
        dc.SetBrush(wx.Brush(FIELD_BG))
        dc.DrawRectangle(2, self.thumb_pos, w-4, 40)
        dc.SetPen(wx.Pen(BORDER_COLOR, 1))
        dc.DrawLine(5, self.thumb_pos + 15, w-5, self.thumb_pos + 15)
        dc.DrawLine(5, self.thumb_pos + 20, w-5, self.thumb_pos + 20)
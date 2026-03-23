#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import wx
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from io import BytesIO
import math
import re
from cs_style import BG_COLOR, FIELD_BG, FIELD_FG, ACCENT_COLOR, get_cs_font, CSButton

# Словарь суффиксов и множителей
UNIT_SUFFIXES = {
    "А": 1, "A": 1, "мА": 1e-3, "MA": 1e-3, "ма": 1e-3,
    "мкА": 1e-6, "мкA": 1e-6, "mkA": 1e-6, "кА": 1e3, "кA": 1e3, "KA": 1e3,
    "МА": 1e6, "МA": 1e6, "MA": 1e6,
    "В": 1, "V": 1, "мВ": 1e-3, "мV": 1e-3, "mV": 1e-3,
    "мкВ": 1e-6, "мкV": 1e-6, "mkV": 1e-6, "кВ": 1e3, "кV": 1e3, "kV": 1e3,
    "МВ": 1e6, "МV": 1e6, "MV": 1e6,
    "Ом": 1, "Om": 1, "ohm": 1, "мОм": 1e-3, "мOm": 1e-3, "mOhm": 1e-3,
    "кОм": 1e3, "кOm": 1e3, "kOhm": 1e3, "МОм": 1e6, "МOm": 1e6, "MOhm": 1e6,
    "Вт": 1, "W": 1, "мВт": 1e-3, "мW": 1e-3, "mW": 1e-3,
    "кВт": 1e3, "кW": 1e3, "kW": 1e3, "МВт": 1e6, "МW": 1e6, "MW": 1e6,
    "%": 0.01,
}

def parse_value_with_unit(text, default_unit=""):
    """Преобразует строку вида "12.3 мА" или "-670мВ" в число в базовых единицах."""
    text = text.strip().replace(',', '.')
    match = re.match(r"^([-+]?\d*\.?\d+)(?:[eE][-+]?\d+)?\s*([а-яА-Яa-zA-Z%μmkM]+)?$", text)
    if not match:
        raise ValueError(f"Не удалось распознать число и единицу: '{text}'")
    num_str, suffix = match.groups()
    value = float(num_str)
    
    if suffix:
        suffix = suffix.strip().lower()
        multiplier = None
        for key, mult in UNIT_SUFFIXES.items():
            if suffix == key.lower() or suffix == key:
                multiplier = mult
                break
        if multiplier is None:
            raise ValueError(f"Неизвестная единица измерения: '{suffix}'")
    else:
        if default_unit == "":
            multiplier = 1
        elif default_unit not in UNIT_SUFFIXES:
            raise ValueError(f"Не задана единица по умолчанию для поля")
        else:
            multiplier = UNIT_SUFFIXES[default_unit]
    
    return value * multiplier

class LatexRenderer:
    @staticmethod
    def render(formula, fontsize=14, dpi=100):
        fig = plt.figure(figsize=(0.01, 0.01), dpi=dpi)
        fig.text(0.5, 0.5, f"${formula}$", fontsize=fontsize,
                 ha='center', va='center', color='white')
        fig.patch.set_alpha(0)
        fig.tight_layout(pad=0)
        with BytesIO() as buf:
            fig.savefig(buf, format='png', bbox_inches='tight',
                        pad_inches=0.02, transparent=True)
            plt.close(fig)
            buf.seek(0)
            img = wx.Image(buf, wx.BITMAP_TYPE_PNG)
            return wx.Bitmap(img)

class CalculatorFrame(wx.Frame):
    def __init__(self, parent):
        super().__init__(parent, title="Калькулятор параметров стабилизатора",
                         size=(700, 800))
        self.SetBackgroundColour(BG_COLOR)

        self.scroll = wx.ScrolledWindow(self)
        self.scroll.SetBackgroundColour(BG_COLOR)
        self.scroll.SetScrollRate(5, 5)

        main_sizer = wx.BoxSizer(wx.VERTICAL)

        info = wx.StaticText(self.scroll,
                             label="Введите значения с суффиксом единицы (мА, кОм и т.д.) – результат обновится автоматически.")
        info.SetForegroundColour(FIELD_FG)
        info.SetFont(get_cs_font(10))
        main_sizer.Add(info, 0, wx.ALL | wx.CENTER, 10)

        # Словарь формул LaTeX
        formulas = {
            'Erange': r'E_\text{min} = E_\text{ном}(1-\delta),\quad E_\text{max} = E_\text{ном}(1+\delta)',
            'E24': r'\text{Номинал из ряда Е24}'
        }

        tooltips = {
            'Eном': "Номинальное напряжение питания (обычно (1.5..2)*Uст)",
            'delta': "Нестабильность питания в процентах",
        }

        # --- Блок: Диапазон входного напряжения ---
        self.add_calculator(main_sizer,
            title="Диапазон входного напряжения",
            formula_latex=formulas['Erange'],
            tooltip_formula="Расчёт Emin и Emax по номинальному напряжению и нестабильности",
            variables=[
                ("Eном (В)", "Eном", "9.4В", tooltips['Eном']),
                ("δ (%)", "delta", "10%", tooltips['delta'])
            ],
            result_callback=self.calc_E_range,
            result_unit=""
        )

        # --- Блок: Ближайший номинал из ряда Е24 ---
        self.add_calculator(main_sizer,
            title="Подбор стандартного номинала (ряд Е24)",
            formula_latex=formulas['E24'],
            tooltip_formula="Введите рассчитанное сопротивление – получите ближайший стандартный номинал из ряда Е24",
            variables=[
                ("R (Ом)", "R", "150Ом", "Рассчитанное сопротивление резистора")
            ],
            result_callback=self.calc_E24,
            result_unit="Ом"
        )

        # Кнопки управления
        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        zoom_btn = CSButton(self.scroll, label="Увеличить шрифт", size=(140, 30))
        zoom_btn.Bind(wx.EVT_BUTTON, self.on_zoom)
        close_btn = CSButton(self.scroll, label="Закрыть", size=(120, 30))
        close_btn.Bind(wx.EVT_BUTTON, lambda evt: self.Close())
        btn_row.Add(zoom_btn, 0, wx.ALL, 5)
        btn_row.Add(close_btn, 0, wx.ALL, 5)
        main_sizer.Add(btn_row, 0, wx.ALIGN_CENTER | wx.ALL, 10)

        self.scroll.SetSizer(main_sizer)
        self.scroll.FitInside()
        self.Centre()
        self.current_font_size = 10

    def on_zoom(self, event):
        self.current_font_size += 1
        self.set_font_recursive(self.scroll, self.current_font_size)
        self.Layout()

    def set_font_recursive(self, parent, size):
        for child in parent.GetChildren():
            if isinstance(child, (wx.StaticText, wx.TextCtrl, wx.Button, wx.StaticBox)):
                font = child.GetFont()
                if font.IsOk():
                    new_font = get_cs_font(size, weight=font.GetWeight())
                    child.SetFont(new_font)
            if hasattr(child, 'GetChildren'):
                self.set_font_recursive(child, size)

    def add_calculator(self, sizer, title, formula_latex, tooltip_formula, variables, result_callback, result_unit):
        box = wx.StaticBox(self.scroll, label=title)
        box.SetForegroundColour(FIELD_FG)
        box.SetBackgroundColour(BG_COLOR)
        box.SetFont(get_cs_font(11, weight=wx.FONTWEIGHT_BOLD))
        box_sizer = wx.StaticBoxSizer(box, wx.VERTICAL)

        bmp = LatexRenderer.render(formula_latex, fontsize=14)
        formula_bitmap = wx.StaticBitmap(self.scroll, bitmap=bmp)
        formula_bitmap.SetToolTip(tooltip_formula)
        box_sizer.Add(formula_bitmap, 0, wx.ALL | wx.CENTER, 5)

        grid = wx.FlexGridSizer(len(variables), 2, 5, 10)
        grid.AddGrowableCol(1)

        inputs = {}
        for label_text, key, default_value, tooltip in variables:
            lbl = wx.StaticText(self.scroll, label=label_text)
            lbl.SetForegroundColour(FIELD_FG)
            lbl.SetFont(get_cs_font(10))
            lbl.SetToolTip(tooltip)
            grid.Add(lbl, 0, wx.ALIGN_CENTER_VERTICAL)

            tc = wx.TextCtrl(self.scroll, value=default_value, size=(150, -1))
            tc.SetBackgroundColour(FIELD_BG)
            tc.SetForegroundColour(FIELD_FG)
            tc.SetFont(get_cs_font(10))
            tc.SetToolTip(tooltip)
            tc.Bind(wx.EVT_TEXT, self.on_input_change)
            inputs[key] = tc
            grid.Add(tc, 0, wx.EXPAND)

        result_label = wx.StaticText(self.scroll, label="", style=wx.ALIGN_CENTRE)
        result_label.SetForegroundColour(FIELD_FG)
        result_label.SetFont(get_cs_font(11, weight=wx.FONTWEIGHT_BOLD))
        result_label.SetToolTip("Результат вычисления. При ошибке отображается —")

        result_row = wx.BoxSizer(wx.HORIZONTAL)
        result_row.Add(wx.StaticText(self.scroll, label="Результат:"), 0,
                       wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        result_row.Add(result_label, 1, wx.EXPAND)

        copy_btn = CSButton(self.scroll, label="Копировать", size=(80, 25))
        copy_btn.Bind(wx.EVT_BUTTON, lambda evt, lbl=result_label: self.copy_result(lbl))
        result_row.Add(copy_btn, 0, wx.LEFT, 10)

        box_sizer.Add(grid, 0, wx.EXPAND | wx.ALL, 5)
        box_sizer.Add(result_row, 0, wx.EXPAND | wx.ALL, 5)

        if not hasattr(self, 'calculators'):
            self.calculators = []
        self.calculators.append({
            'inputs': inputs,
            'result': result_label,
            'callback': result_callback,
            'result_unit': result_unit
        })

        sizer.Add(box_sizer, 0, wx.EXPAND | wx.ALL, 5)
        self.update_calculator(self.calculators[-1])

    def copy_result(self, label):
        text = label.GetLabel()
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(text))
            wx.TheClipboard.Close()
            wx.MessageBox("Результат скопирован", "Инфо", wx.OK | wx.ICON_INFORMATION)

    def on_input_change(self, event):
        obj = event.GetEventObject()
        for calc in self.calculators:
            if obj in calc['inputs'].values():
                self.update_calculator(calc)
                break

    def update_calculator(self, calc):
        try:
            values = {}
            input_items = calc['inputs']
            for key, tc in input_items.items():
                val = parse_value_with_unit(tc.GetValue())
                values[key] = val

            result = calc['callback'](values)
            unit = calc.get('result_unit', '')
            if unit:
                result_str = f"{result} {unit}"
            else:
                result_str = str(result)

            calc['result'].SetLabel(result_str)
            calc['result'].SetForegroundColour(FIELD_FG)
        except Exception as e:
            calc['result'].SetLabel("—")
            calc['result'].SetForegroundColour(wx.RED)

    # ---------- Функции расчёта ----------
    def calc_E_range(self, v):
        delta = v['delta'] / 100.0
        Emin = v['Eном'] * (1 - delta)
        Emax = v['Eном'] * (1 + delta)
        return f"{Emin:.2f} … {Emax:.2f}"

    def calc_E24(self, v):
        R = v['R']
        e24_base = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
                    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]
        if R <= 0:
            return 0
        order = 10 ** math.floor(math.log10(R))
        norm = R / order
        best = min(e24_base, key=lambda x: abs(x - norm))
        return round(best * order, 2)

if __name__ == "__main__":
    app = wx.App(False)
    frame = CalculatorFrame(None)
    frame.Show()
    app.MainLoop()
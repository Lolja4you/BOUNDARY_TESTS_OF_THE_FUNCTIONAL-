#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import wx
import json
import sys
import re
from pathlib import Path

# Импортируем наши модули (они будут доступны после сборки)
import logic
from graph_viewer import GraphViewerFrame
from calculator import CalculatorFrame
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


class MainFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Граничные испытания параметрического стабилизатора",
                         size=(950, 800))
        self.SetBackgroundColour(BG_COLOR)
        self.font_mono = get_cs_font(10)

        panel = wx.Panel(self)
        panel.SetBackgroundColour(BG_COLOR)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # --- Источник питания ---
        sb_source = wx.StaticBox(panel, label="Источник питания")
        sb_source.SetForegroundColour(FIELD_FG)
        sb_source.SetBackgroundColour(BG_COLOR)
        sbs_source = wx.StaticBoxSizer(sb_source, wx.VERTICAL)
        grid_source = wx.FlexGridSizer(2, 4, 5, 10)

        lbl_min = wx.StaticText(panel, label="Епит.min:")
        lbl_min.SetForegroundColour(FIELD_FG)
        grid_source.Add(lbl_min, 0, wx.ALIGN_CENTER_VERTICAL)
        self.e_min_tc = wx.TextCtrl(panel, value="5.5", size=(100, -1))
        self.e_min_tc.SetBackgroundColour(FIELD_BG)
        self.e_min_tc.SetForegroundColour(FIELD_FG)
        self.e_min_tc.SetFont(self.font_mono)
        grid_source.Add(self.e_min_tc, 0, wx.EXPAND)

        lbl_max = wx.StaticText(panel, label="Епит.max:")
        lbl_max.SetForegroundColour(FIELD_FG)
        grid_source.Add(lbl_max, 0, wx.ALIGN_CENTER_VERTICAL)
        self.e_max_tc = wx.TextCtrl(panel, value="17.0", size=(100, -1))
        self.e_max_tc.SetBackgroundColour(FIELD_BG)
        self.e_max_tc.SetForegroundColour(FIELD_FG)
        self.e_max_tc.SetFont(self.font_mono)
        grid_source.Add(self.e_max_tc, 0, wx.EXPAND)

        sbs_source.Add(grid_source, 0, wx.ALL | wx.EXPAND, 5)
        main_sizer.Add(sbs_source, 0, wx.EXPAND | wx.ALL, 5)

        # --- Стабилитрон ---
        sb_zener = wx.StaticBox(panel, label="Стабилитрон")
        sb_zener.SetForegroundColour(FIELD_FG)
        sb_zener.SetBackgroundColour(BG_COLOR)
        sbs_zener = wx.StaticBoxSizer(sb_zener, wx.VERTICAL)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        left_grid = wx.FlexGridSizer(3, 6, 5, 10)

        left_grid.Add(wx.StaticText(panel, label="Тип:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.zener_type = wx.TextCtrl(panel, value="КС147", size=(80, -1))
        self.zener_type.SetBackgroundColour(FIELD_BG)
        self.zener_type.SetForegroundColour(FIELD_FG)
        self.zener_type.SetFont(self.font_mono)
        left_grid.Add(self.zener_type, 0, wx.EXPAND)

        left_grid.Add(wx.StaticText(panel, label="I(1):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.i1_tc = wx.TextCtrl(panel, value="5 мА", size=(80, -1))
        self.i1_tc.SetBackgroundColour(FIELD_BG)
        self.i1_tc.SetForegroundColour(FIELD_FG)
        self.i1_tc.SetFont(self.font_mono)
        left_grid.Add(self.i1_tc, 0, wx.EXPAND)

        left_grid.Add(wx.StaticText(panel, label="R(1):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.r1_tc = wx.TextCtrl(panel, value="300 Ом", size=(80, -1))
        self.r1_tc.SetBackgroundColour(FIELD_BG)
        self.r1_tc.SetForegroundColour(FIELD_FG)
        self.r1_tc.SetFont(self.font_mono)
        left_grid.Add(self.r1_tc, 0, wx.EXPAND)

        left_grid.Add(wx.StaticText(panel, label="Uст:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.u_stab_tc = wx.TextCtrl(panel, value="4.7", size=(80, -1))
        self.u_stab_tc.SetBackgroundColour(FIELD_BG)
        self.u_stab_tc.SetForegroundColour(FIELD_FG)
        self.u_stab_tc.SetFont(self.font_mono)
        left_grid.Add(self.u_stab_tc, 0, wx.EXPAND)

        left_grid.Add(wx.StaticText(panel, label="I(2):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.i2_tc = wx.TextCtrl(panel, value="15 мА", size=(80, -1))
        self.i2_tc.SetBackgroundColour(FIELD_BG)
        self.i2_tc.SetForegroundColour(FIELD_FG)
        self.i2_tc.SetFont(self.font_mono)
        left_grid.Add(self.i2_tc, 0, wx.EXPAND)

        left_grid.Add(wx.StaticText(panel, label="R(2):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.r2_tc = wx.TextCtrl(panel, value="70 Ом", size=(80, -1))
        self.r2_tc.SetBackgroundColour(FIELD_BG)
        self.r2_tc.SetForegroundColour(FIELD_FG)
        self.r2_tc.SetFont(self.font_mono)
        left_grid.Add(self.r2_tc, 0, wx.EXPAND)

        left_grid.Add(wx.StaticText(panel, label="Число точек:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.num_points_tc = wx.TextCtrl(panel, value="2", size=(80, -1))
        self.num_points_tc.SetBackgroundColour(FIELD_BG)
        self.num_points_tc.SetForegroundColour(FIELD_FG)
        self.num_points_tc.SetFont(self.font_mono)
        left_grid.Add(self.num_points_tc, 0, wx.EXPAND)

        left_grid.AddSpacer(1)
        left_grid.AddSpacer(1)
        left_grid.AddSpacer(1)

        right_sizer = wx.BoxSizer(wx.VERTICAL)
        right_sizer.Add(wx.StaticText(panel, label="Предельные параметры:"), 0, wx.ALL, 5)

        sizer_imin = wx.BoxSizer(wx.HORIZONTAL)
        sizer_imin.Add(wx.StaticText(panel, label="Iст.min:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.i_stab_min_tc = wx.TextCtrl(panel, value="3 мА", size=(100, -1))
        self.i_stab_min_tc.SetBackgroundColour(FIELD_BG)
        self.i_stab_min_tc.SetForegroundColour(FIELD_FG)
        self.i_stab_min_tc.SetFont(self.font_mono)
        sizer_imin.Add(self.i_stab_min_tc, 0, wx.EXPAND)
        right_sizer.Add(sizer_imin, 0, wx.ALL, 5)

        sizer_imax = wx.BoxSizer(wx.HORIZONTAL)
        sizer_imax.Add(wx.StaticText(panel, label="Iст.max:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.i_stab_max_tc = wx.TextCtrl(panel, value="22 мА", size=(100, -1))
        self.i_stab_max_tc.SetBackgroundColour(FIELD_BG)
        self.i_stab_max_tc.SetForegroundColour(FIELD_FG)
        self.i_stab_max_tc.SetFont(self.font_mono)
        sizer_imax.Add(self.i_stab_max_tc, 0, wx.EXPAND)
        right_sizer.Add(sizer_imax, 0, wx.ALL, 5)

        sizer_inom = wx.BoxSizer(wx.HORIZONTAL)
        sizer_inom.Add(wx.StaticText(panel, label="Iст.ном:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.i_stab_nom_tc = wx.TextCtrl(panel, value="10 мА", size=(100, -1))
        self.i_stab_nom_tc.SetBackgroundColour(FIELD_BG)
        self.i_stab_nom_tc.SetForegroundColour(FIELD_FG)
        self.i_stab_nom_tc.SetFont(self.font_mono)
        sizer_inom.Add(self.i_stab_nom_tc, 0, wx.EXPAND)
        right_sizer.Add(sizer_inom, 0, wx.ALL, 5)

        sizer_p = wx.BoxSizer(wx.HORIZONTAL)
        sizer_p.Add(wx.StaticText(panel, label="Pст.max:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.p_stab_max_tc = wx.TextCtrl(panel, value="0.1", size=(100, -1))
        self.p_stab_max_tc.SetBackgroundColour(FIELD_BG)
        self.p_stab_max_tc.SetForegroundColour(FIELD_FG)
        self.p_stab_max_tc.SetFont(self.font_mono)
        sizer_p.Add(self.p_stab_max_tc, 0, wx.EXPAND)
        right_sizer.Add(sizer_p, 0, wx.ALL, 5)

        hbox.Add(left_grid, 1, wx.EXPAND | wx.ALL, 5)
        hbox.Add(right_sizer, 0, wx.EXPAND | wx.ALL, 10)
        sbs_zener.Add(hbox, 0, wx.EXPAND | wx.ALL, 5)

        # --- Таблица ВАХ (9 точек) ---
        sb_vah = wx.StaticBox(panel, label="Вольт-амперная характеристика (9 точек)")
        sb_vah.SetForegroundColour(FIELD_FG)
        sb_vah.SetBackgroundColour(BG_COLOR)
        sbs_vah = wx.StaticBoxSizer(sb_vah, wx.VERTICAL)
        vah_grid = wx.FlexGridSizer(3, 10, 2, 5)

        for i in range(10):
            lbl = wx.StaticText(panel, label=str(i) if i>0 else "№")
            lbl.SetForegroundColour(FIELD_FG)
            vah_grid.Add(lbl, 0, wx.ALIGN_CENTER)

        lbl_u = wx.StaticText(panel, label="Uст, В")
        lbl_u.SetForegroundColour(FIELD_FG)
        vah_grid.Add(lbl_u, 0, wx.ALIGN_CENTER)
        self.u_points = []
        default_u = ["4.0", "4.7", "4.8", "4.9", "5.0", "5.1", "5.2", "5.3", "5.4"]
        for val in default_u:
            tc = wx.TextCtrl(panel, value=val, size=(70, -1))
            tc.SetBackgroundColour(FIELD_BG)
            tc.SetForegroundColour(FIELD_FG)
            tc.SetFont(self.font_mono)
            self.u_points.append(tc)
            vah_grid.Add(tc, 0, wx.EXPAND)

        lbl_i = wx.StaticText(panel, label="Iст, А")
        lbl_i.SetForegroundColour(FIELD_FG)
        vah_grid.Add(lbl_i, 0, wx.ALIGN_CENTER)
        self.i_points = []
        default_i = ["0", "3 мА", "5.33 мА", "7.67 мА", "10 мА", "14 мА", "18 мА", "22 мА", "25 мА"]
        for val in default_i:
            tc = wx.TextCtrl(panel, value=val, size=(70, -1))
            tc.SetBackgroundColour(FIELD_BG)
            tc.SetForegroundColour(FIELD_FG)
            tc.SetFont(self.font_mono)
            self.i_points.append(tc)
            vah_grid.Add(tc, 0, wx.EXPAND)

        sbs_vah.Add(vah_grid, 0, wx.ALL | wx.EXPAND, 5)
        sbs_zener.Add(sbs_vah, 0, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(sbs_zener, 0, wx.EXPAND | wx.ALL, 5)

        # --- Балластный резистор ---
        sb_ballast = wx.StaticBox(panel, label="Балластный резистор")
        sb_ballast.SetForegroundColour(FIELD_FG)
        sb_ballast.SetBackgroundColour(BG_COLOR)
        sbs_ballast = wx.StaticBoxSizer(sb_ballast, wx.VERTICAL)
        grid_ballast = wx.FlexGridSizer(2, 6, 5, 10)

        lbl_rmin = wx.StaticText(panel, label="Rб.min:")
        lbl_rmin.SetForegroundColour(FIELD_FG)
        grid_ballast.Add(lbl_rmin, 0, wx.ALIGN_CENTER_VERTICAL)
        self.rb_min_tc = wx.TextCtrl(panel, value="50", size=(100, -1))
        self.rb_min_tc.SetBackgroundColour(FIELD_BG)
        self.rb_min_tc.SetForegroundColour(FIELD_FG)
        self.rb_min_tc.SetFont(self.font_mono)
        grid_ballast.Add(self.rb_min_tc, 0, wx.EXPAND)

        lbl_rmax = wx.StaticText(panel, label="Rб.max:")
        lbl_rmax.SetForegroundColour(FIELD_FG)
        grid_ballast.Add(lbl_rmax, 0, wx.ALIGN_CENTER_VERTICAL)
        self.rb_max_tc = wx.TextCtrl(panel, value="600", size=(100, -1))
        self.rb_max_tc.SetBackgroundColour(FIELD_BG)
        self.rb_max_tc.SetForegroundColour(FIELD_FG)
        self.rb_max_tc.SetFont(self.font_mono)
        grid_ballast.Add(self.rb_max_tc, 0, wx.EXPAND)

        lbl_pb = wx.StaticText(panel, label="Pб.max:")
        lbl_pb.SetForegroundColour(FIELD_FG)
        grid_ballast.Add(lbl_pb, 0, wx.ALIGN_CENTER_VERTICAL)
        self.pb_max_tc = wx.TextCtrl(panel, value="0.5", size=(100, -1))
        self.pb_max_tc.SetBackgroundColour(FIELD_BG)
        self.pb_max_tc.SetForegroundColour(FIELD_FG)
        self.pb_max_tc.SetFont(self.font_mono)
        grid_ballast.Add(self.pb_max_tc, 0, wx.EXPAND)

        lbl_ub = wx.StaticText(panel, label="Uб.max:")
        lbl_ub.SetForegroundColour(FIELD_FG)
        grid_ballast.Add(lbl_ub, 0, wx.ALIGN_CENTER_VERTICAL)
        self.ub_max_tc = wx.TextCtrl(panel, value="10", size=(100, -1))
        self.ub_max_tc.SetBackgroundColour(FIELD_BG)
        self.ub_max_tc.SetForegroundColour(FIELD_FG)
        self.ub_max_tc.SetFont(self.font_mono)
        grid_ballast.Add(self.ub_max_tc, 0, wx.EXPAND)

        sbs_ballast.Add(grid_ballast, 0, wx.ALL | wx.EXPAND, 5)
        main_sizer.Add(sbs_ballast, 0, wx.EXPAND | wx.ALL, 5)

        # --- Нагрузка ---
        sb_load = wx.StaticBox(panel, label="Нагрузка")
        sb_load.SetForegroundColour(FIELD_FG)
        sb_load.SetBackgroundColour(BG_COLOR)
        sbs_load = wx.StaticBoxSizer(sb_load, wx.VERTICAL)
        grid_load = wx.FlexGridSizer(2, 4, 5, 10)

        lbl_rnmin = wx.StaticText(panel, label="Rн.min:")
        lbl_rnmin.SetForegroundColour(FIELD_FG)
        grid_load.Add(lbl_rnmin, 0, wx.ALIGN_CENTER_VERTICAL)
        self.rn_min_tc = wx.TextCtrl(panel, value="520", size=(100, -1))
        self.rn_min_tc.SetBackgroundColour(FIELD_BG)
        self.rn_min_tc.SetForegroundColour(FIELD_FG)
        self.rn_min_tc.SetFont(self.font_mono)
        grid_load.Add(self.rn_min_tc, 0, wx.EXPAND)

        lbl_rnmax = wx.StaticText(panel, label="Rн.max:")
        lbl_rnmax.SetForegroundColour(FIELD_FG)
        grid_load.Add(lbl_rnmax, 0, wx.ALIGN_CENTER_VERTICAL)
        self.rn_max_tc = wx.TextCtrl(panel, value="730", size=(100, -1))
        self.rn_max_tc.SetBackgroundColour(FIELD_BG)
        self.rn_max_tc.SetForegroundColour(FIELD_FG)
        self.rn_max_tc.SetFont(self.font_mono)
        grid_load.Add(self.rn_max_tc, 0, wx.EXPAND)

        lbl_duh = wx.StaticText(panel, label="dUh (%):")
        lbl_duh.SetForegroundColour(FIELD_FG)
        grid_load.Add(lbl_duh, 0, wx.ALIGN_CENTER_VERTICAL)
        self.duh_tc = wx.TextCtrl(panel, value="8", size=(100, -1))
        self.duh_tc.SetBackgroundColour(FIELD_BG)
        self.duh_tc.SetForegroundColour(FIELD_FG)
        self.duh_tc.SetFont(self.font_mono)
        grid_load.Add(self.duh_tc, 0, wx.EXPAND)

        sbs_load.Add(grid_load, 0, wx.ALL | wx.EXPAND, 5)
        main_sizer.Add(sbs_load, 0, wx.EXPAND | wx.ALL, 5)

        # --- Кнопки ---
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_calc = CSButton(panel, label="Расчёт (F2)", size=(120, 30))
        self.btn_calc.Bind(wx.EVT_BUTTON, self.on_calculate)

        self.btn_zoom = CSButton(panel, label="Увеличить шрифт", size=(140, 30))
        self.btn_zoom.Bind(wx.EVT_BUTTON, self.on_zoom)

        self.btn_exit = CSButton(panel, label="Выход", size=(120, 30))
        self.btn_exit.Bind(wx.EVT_BUTTON, lambda evt: self.Close())

        btn_sizer.Add(self.btn_calc, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_zoom, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_exit, 0, wx.ALL, 5)
        main_sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.ALL, 5)

        panel.SetSizer(main_sizer)
        self.Bind(wx.EVT_CHAR_HOOK, self.on_key)
        self.SetMinSize((900, 800))
        self.Centre()
        self.current_font_size = 10

    def on_zoom(self, event):
        self.current_font_size += 1
        self.set_font_recursive(self, self.current_font_size)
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

    def on_key(self, event):
        if event.GetKeyCode() == wx.WXK_F2:
            self.on_calculate(None)
        else:
            event.Skip()

    def on_calculate(self, event):
        field_list = [
            ("Епит.min", "E_min", self.e_min_tc, "В"),
            ("Епит.max", "E_max", self.e_max_tc, "В"),
            ("Тип стабилитрона", "zener_type", self.zener_type, None),
            ("Uст", "U_stab", self.u_stab_tc, "В"),
            ("I(1)", "I1", self.i1_tc, "А"),
            ("R(1)", "R1", self.r1_tc, "Ом"),
            ("I(2)", "I2", self.i2_tc, "А"),
            ("R(2)", "R2", self.r2_tc, "Ом"),
            ("Число точек", "num_points", self.num_points_tc, ""),
            ("Iст.min", "I_stab_min", self.i_stab_min_tc, "А"),
            ("Iст.max", "I_stab_max", self.i_stab_max_tc, "А"),
            ("Iст.ном", "I_stab_nom", self.i_stab_nom_tc, "А"),
            ("Pст.max", "P_stab_max", self.p_stab_max_tc, "Вт"),
            ("Rб.min", "R_ballast_min", self.rb_min_tc, "Ом"),
            ("Rб.max", "R_ballast_max", self.rb_max_tc, "Ом"),
            ("Pб.max", "P_ballast_max", self.pb_max_tc, "Вт"),
            ("Uб.max", "U_ballast_max", self.ub_max_tc, "В"),
            ("Rн.min", "R_load_min", self.rn_min_tc, "Ом"),
            ("Rн.max", "R_load_max", self.rn_max_tc, "Ом"),
            ("dUh", "dUh", self.duh_tc, "%"),
        ]

        params = {}
        errors = []

        for name, key, tc, default_unit in field_list:
            try:
                if default_unit is None:
                    params[key] = tc.GetValue().strip()
                else:
                    val = parse_value_with_unit(tc.GetValue(), default_unit)
                    if key == "num_points":
                        params[key] = int(val)
                    else:
                        params[key] = val
            except Exception as e:
                errors.append(f"Поле '{name}': {e}")

        i_points_list = []
        for idx, tc in enumerate(self.i_points):
            try:
                i_points_list.append(parse_value_with_unit(tc.GetValue(), "А"))
            except Exception as e:
                errors.append(f"Ток Iст[{idx+1}]: {e}")
        params['I_points'] = i_points_list

        u_points_list = []
        for idx, tc in enumerate(self.u_points):
            try:
                u_points_list.append(parse_value_with_unit(tc.GetValue(), "В"))
            except Exception as e:
                errors.append(f"Напряжение Uст[{idx+1}]: {e}")
        params['U_points'] = u_points_list

        if errors:
            wx.MessageBox("Ошибки ввода:\n" + "\n".join(errors), "Ошибка", wx.OK | wx.ICON_ERROR)
            return

        # Запускаем расчёт без записи params.json
        try:
            logic.run_calculation(params)
        except Exception as e:
            wx.MessageBox(f"Ошибка при расчёте:\n{e}", "Ошибка", wx.OK | wx.ICON_ERROR)
            return

        # Открываем окно графика
        try:
            graph_frame = GraphViewerFrame()
            graph_frame.Show()
        except Exception as e:
            wx.MessageBox(f"Ошибка при открытии графика:\n{e}", "Ошибка", wx.OK | wx.ICON_ERROR)
            return


if __name__ == "__main__":
    app = wx.App(False)
    frame = MainFrame()
    frame.Show()
    app.MainLoop()
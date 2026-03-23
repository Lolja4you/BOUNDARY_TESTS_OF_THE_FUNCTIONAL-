import wx
import wx.grid
import json
import numpy as np
import matplotlib
matplotlib.use('WXAgg')
from matplotlib.backends.backend_wxagg import FigureCanvasWxAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch
import matplotlib.cm as cm  # Для генерации цветов
import matplotlib.patheffects as path_effects # Добавьте этот импорт в начало файла!


# Импортируем стили CS 1.6
from cs_style import BG_COLOR, FIELD_BG, FIELD_FG, ACCENT_COLOR, get_cs_font, CSButton

def wx_to_mpl(col):
    return (col.Red() / 255.0, col.Green() / 255.0, col.Blue() / 255.0)

class GraphViewerFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Результаты граничных испытаний (Расширенный анализ)", size=(1100, 750))
        self.SetBackgroundColour(BG_COLOR)

        with open('graph_data.json', 'r', encoding='utf-8') as f:
            self.data = json.load(f)

        splitter = wx.SplitterWindow(self, style=wx.SP_LIVE_UPDATE)
        splitter.SetBackgroundColour(BG_COLOR)

        self.graph_panel = wx.Panel(splitter)
        self.graph_panel.SetBackgroundColour(BG_COLOR)
        
        # Генерируем палитру динамически на основе количества типов отказов
        self._prepare_colors()
        self._init_graph()

        self.table_panel = wx.Panel(splitter)
        self.table_panel.SetBackgroundColour(BG_COLOR)
        self._init_table()

        splitter.SplitVertically(self.graph_panel, self.table_panel, 650)
        splitter.SetMinimumPaneSize(400)

        btn_close = CSButton(self, label="Закрыть", size=(120, 30))
        btn_close.Bind(wx.EVT_BUTTON, lambda evt: self.Close())

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(splitter, 1, wx.EXPAND | wx.ALL, 5)
        sizer.Add(btn_close, 0, wx.ALIGN_CENTER | wx.ALL, 10)
        self.SetSizer(sizer)
        self.Centre()

    def _prepare_colors(self):
        """Создает палитру: зеленый для нормы (0), остальные из спектра."""
        num_failures = len(self.data['failure_types'])
        # Используем качественную карту цветов (например, tab20 или jet)
        cmap = cm.get_cmap('jet', num_failures + 1)
        self.color_list = [wx_to_mpl(wx.Colour(0, 255, 0))] # 0 всегда зеленый
        for i in range(num_failures):
            self.color_list.append(cmap(i))


    def _init_graph(self):
        self.figure = Figure(figsize=(8, 8), dpi=100, facecolor=wx_to_mpl(BG_COLOR))
        self.canvas = FigureCanvas(self.graph_panel, -1, self.figure)

        ax = self.figure.add_subplot(111)
        ax.set_facecolor('#1A1A1A')
        text_color = wx_to_mpl(FIELD_FG)
        accent_color_mpl = wx_to_mpl(ACCENT_COLOR)
        
        # Данные
        triangles = np.array(self.data['triangles'])
        states = np.array(self.data['states'])
        
        # 1. СЕТКА (Штриховка осей)
        # Добавляем техническую сетку, как на миллиметровке
        ax.grid(True, which='both', color=text_color, linestyle='--', linewidth=0.5, alpha=0.3)
        ax.set_axisbelow(True) # Сетка под графиком

        # 2. РИСУЕМ ЦВЕТНЫЕ ОБЛАСТИ
        facecolors = [self.color_list[s] for s in states]
        poly = PolyCollection(triangles, facecolors=facecolors, edgecolors='black', linewidths=0, alpha=0.8)
        ax.add_collection(poly)

        # 3. РАЗДЕЛЯЮЩИЕ ЛИНИИ (Границы зон)
        pts = triangles.reshape(-1, 2)
        unique_pts, inverse_indices = np.unique(pts, axis=0, return_inverse=True)
        v_states = np.zeros(len(unique_pts))
        for i, tri_idx in enumerate(range(len(triangles))):
            v_states[inverse_indices[i*3 : i*3+3]] = states[tri_idx]
            
        ax.tricontour(unique_pts[:,0], unique_pts[:,1], v_states, 
                      levels=np.unique(states)[:-1] + 0.5, 
                      colors='black', linewidths=1.5)

        # 4. ДОБАВЛЯЕМ БУКВЫ В ЦЕНТР КАЖДОЙ ОБЛАСТИ
        for ft in self.data['failure_types']:
            code = ft['code']
            letter = ft['letter']
            mask = (states == code)
            if not np.any(mask): continue
            
            avg_pos = triangles[mask].mean(axis=(0, 1))
            txt = ax.text(avg_pos[0], avg_pos[1], letter, color='white', 
                          fontsize=14, fontweight='bold', ha='center', va='center')
            txt.set_path_effects([path_effects.withStroke(linewidth=3, foreground='black')])

        # 5. ЗАГОЛОВОК И ОФОРМЛЕНИЕ
        ax.set_title('ОБЛАСТЬ РЕЖИМОВ', color=accent_color_mpl, fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Напряжение питания E, В', color=text_color, fontsize=11)
        ax.set_ylabel('Сопротивление балласта Rб, Ом', color=text_color, fontsize=11)
        ax.tick_params(colors=text_color)
        ax.autoscale()

        # Компактная легенда
        legend_elements = [Patch(facecolor=self.color_list[0], label="Норма")]
        for ft in self.data['failure_types']:
            legend_elements.append(Patch(facecolor=self.color_list[ft['code']], label=f"{ft['letter']}"))
        
        ax.legend(handles=legend_elements, loc='upper right', fontsize=8, 
                  facecolor=wx_to_mpl(BG_COLOR), labelcolor=text_color, ncol=2)
        
        self.canvas.draw()
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.canvas, 1, wx.EXPAND)
        self.graph_panel.SetSizer(sizer)

    def _init_table(self):
        # Создаем панель-контейнер для таблицы
        table_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Добавляем текстовый заголовок для параметров (имитация объединенной ячейки)
        # Отступ слева, чтобы "Параметры отказа" стояли над нужными колонками
        header_label = wx.StaticText(self.table_panel, label=" " * 50 + "Список отказов")
        header_label.SetForegroundColour(ACCENT_COLOR)
        header_label.SetFont(get_cs_font(10))
        table_sizer.Add(header_label, 0, wx.TOP | wx.LEFT, 5)

        self.grid = wx.grid.Grid(self.table_panel)
        ft_list = self.data['failure_types']
        
        # 8 колонок: №, Обозначение + 6 параметров
        self.grid.CreateGrid(len(ft_list), 8)
        
        # Настройка заголовков
        col_names = ["N\nп/п", "Обозначение\nна графике", "Pб.max", "Iст.max", "Iст.min", "dUh", "Pст.max", "Uб.max"]
        for idx, name in enumerate(col_names):
            self.grid.SetColLabelValue(idx, name)
        
        self.grid.SetRowLabelSize(0) # Убираем стандартные номера строк слева
        self.grid.SetDefaultCellBackgroundColour(FIELD_BG)
        self.grid.SetDefaultCellTextColour(FIELD_FG)
        self.grid.SetLabelBackgroundColour(BG_COLOR)
        self.grid.SetLabelTextColour(ACCENT_COLOR)
        self.grid.SetFont(get_cs_font(10))

        # Маппинг параметров в индексы колонок (согласно вашему скрину)
        # Порядок в таблице: Pб, Iст.max, Iст.min, dUh, Pст.max, Uб.max
        col_map = {
            'Pб.max': 2, 
            'Iст.max': 3, 
            'Iст.min': 4, 
            'dUh': 5, 
            'Pст.max': 6, 
            'Uб.max': 7
        }

        for i, ft in enumerate(ft_list):
            # 1. Номер по порядку
            self.grid.SetCellValue(i, 0, str(i + 1))
            
            # 2. Буквенное обозначение (B, C, G...)
            self.grid.SetCellValue(i, 1, ft['letter'])
            
            # Центрируем первые две колонки
            self.grid.SetCellAlignment(i, 0, wx.ALIGN_CENTER, wx.ALIGN_CENTER)
            self.grid.SetCellAlignment(i, 1, wx.ALIGN_CENTER, wx.ALIGN_CENTER)
            self.grid.SetCellTextColour(i, 1, ACCENT_COLOR) # Выделяем букву цветом
            
            # 3. Расстановка крестиков "X"
            for param in ft['parameters']:
                if param in col_map:
                    col_idx = col_map[param]
                    self.grid.SetCellValue(i, col_idx, "X")
                    self.grid.SetCellAlignment(i, col_idx, wx.ALIGN_CENTER, wx.ALIGN_CENTER)

            # Делаем ячейки только для чтения
            for col in range(8):
                self.grid.SetReadOnly(i, col, True)

        # Автоподбор ширины и высоты
        self.grid.AutoSize()
        self.grid.SetColSize(0, 40) # Узкая колонка для №
        self.grid.SetColSize(1, 100) # Шире для букв
        
        table_sizer.Add(self.grid, 1, wx.ALL | wx.EXPAND, 5)
        self.table_panel.SetSizer(table_sizer)

if __name__ == '__main__':
    app = wx.App(False)
    frame = GraphViewerFrame()
    frame.Show()
    app.MainLoop()

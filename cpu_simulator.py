import tkinter as tk
from tkinter import ttk
import threading
import time
import math
import multiprocessing
import random
import subprocess
import platform

class CPULoadSimulator:
    def __init__(self, root):
        self.root = root
        self.root.title("🌡️ CPU Load Simulator")
        self.root.geometry("800x650")
        self.root.minsize(700, 550)
        self.root.configure(bg="#0f172a")
        
        self.is_running = False
        self.target_load = 0.3  # 30%
        self.processes = []
        self.manager = multiprocessing.Manager()
        self.stop_event = self.manager.Event()
        self.shared_load = self.manager.Value('d', 0.3)  # Shared double value
        self.current_load = 0
        self.num_cores = multiprocessing.cpu_count()
        
        # Стиль
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0f172a")
        style.configure("Header.TLabel", font=("Segoe UI", 20, "bold"), background="#0f172a", foreground="#f1f5f9")
        style.configure("Subtitle.TLabel", font=("Segoe UI", 11), background="#0f172a", foreground="#94a3b8")
        style.configure("TLabel", background="#0f172a", font=("Segoe UI", 10), foreground="#cbd5e1")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)
        style.configure("Accent.TButton", foreground="white", background="#3b82f6")
        style.map("Accent.TButton", background=[("active", "#2563eb"), ("pressed", "#1d4ed8")])
        style.configure("Stop.TButton", foreground="white", background="#ef4444")
        style.map("Stop.TButton", background=[("active", "#dc2626"), ("pressed", "#b91c1c")])
        style.configure("TScale", background="#1e293b", troughcolor="#334155", borderwidth=0)

        # Главный контейнер с отступами
        main_frame = ttk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)

        # Заголовок
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 25))
        ttk.Label(header_frame, text="🌡️ CPU Load Simulator", style="Header.TLabel").pack()
        ttk.Label(header_frame, text=f"Реальная нагрузка процессора • {self.num_cores} ядер(а)",
                  style="Subtitle.TLabel").pack(pady=(5, 0))

        # Карточка управления
        control_card = tk.Frame(main_frame, bg="#1e293b", relief=tk.FLAT, bd=0)
        control_card.pack(fill=tk.X, pady=(0, 20))
        
        control_inner = ttk.Frame(control_card)
        control_inner.pack(fill=tk.BOTH, padx=20, pady=20)
        control_inner.configure(style="TFrame")
        style.configure("Control.TFrame", background="#1e293b")
        control_inner.configure(style="Control.TFrame")
        
        ttk.Label(control_inner, text="Уровень нагрузки:", font=("Segoe UI", 11, "bold"), 
                  style="TLabel", foreground="#f1f5f9").pack(anchor=tk.W, pady=(0, 10))
        
        slider_frame = ttk.Frame(control_inner)
        slider_frame.pack(fill=tk.X, pady=(0, 5))
        self.load_var = tk.IntVar(value=30)
        self.slider = ttk.Scale(slider_frame, from_=10, to=100, variable=self.load_var, 
                               orient=tk.HORIZONTAL, length=400, command=self.on_slider_change)
        self.slider.pack(fill=tk.X, side=tk.LEFT, expand=True)
        self.load_label = ttk.Label(slider_frame, text="30%", font=("Segoe UI", 12, "bold"),
                                    foreground="#60a5fa", style="TLabel")
        self.load_label.pack(side=tk.LEFT, padx=(15, 0))

        # Кнопки
        btn_frame = ttk.Frame(control_inner)
        btn_frame.pack(fill=tk.X, pady=(15, 0))
        self.start_btn = ttk.Button(btn_frame, text="▶️ Запустить нагрузку", 
                                    command=self.start_load, style="Accent.TButton", width=20)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_btn = ttk.Button(btn_frame, text="⏹️ Остановить", 
                                   command=self.stop_load, state=tk.DISABLED, 
                                   style="Stop.TButton", width=18)
        self.stop_btn.pack(side=tk.LEFT)

        # Карточка визуализации
        vis_card = tk.Frame(main_frame, bg="#1e293b", relief=tk.FLAT, bd=0)
        vis_card.pack(fill=tk.BOTH, expand=True)
        
        vis_inner = ttk.Frame(vis_card)
        vis_inner.pack(fill=tk.BOTH, padx=20, pady=20)
        vis_inner.configure(style="Control.TFrame")
        
        # Индикатор нагрузки
        load_header = ttk.Frame(vis_inner)
        load_header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(load_header, text="Текущая нагрузка:", font=("Segoe UI", 11, "bold"),
                  foreground="#f1f5f9", style="TLabel").pack(side=tk.LEFT)
        self.heat_label = ttk.Label(load_header, text="0%", font=("Segoe UI", 14, "bold"),
                                    foreground="#60a5fa", style="TLabel")
        self.heat_label.pack(side=tk.RIGHT)

        self.heat_canvas = tk.Canvas(vis_inner, height=50, bg="#0f172a", relief=tk.FLAT, 
                                    highlightthickness=0, borderwidth=0)
        self.heat_canvas.pack(fill=tk.X, pady=(0, 20))
        self.heat_rect = self.heat_canvas.create_rectangle(0, 0, 0, 50, fill="#10b981", outline="")

        # Температура CPU
        temp_frame = ttk.Frame(vis_inner)
        temp_frame.pack(fill=tk.X, pady=(0, 15))
        ttk.Label(temp_frame, text="Температура CPU:", font=("Segoe UI", 11, "bold"),
                  foreground="#f1f5f9", style="TLabel").pack(side=tk.LEFT)
        self.temp_label = ttk.Label(temp_frame, text="N/A", font=("Segoe UI", 14, "bold"),
                                    foreground="#f59e0b", style="TLabel")
        self.temp_label.pack(side=tk.RIGHT)
        
        # График
        graph_header = ttk.Frame(vis_inner)
        graph_header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(graph_header, text="График нагрузки (последние 60 секунд):", 
                 font=("Segoe UI", 11, "bold"), foreground="#f1f5f9", style="TLabel").pack(anchor=tk.W)
        
        self.graph_canvas = tk.Canvas(vis_inner, height=150, bg="#0f172a", relief=tk.FLAT,
                                     highlightthickness=0, borderwidth=0)
        self.graph_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Привязка к изменению размера для правильной отрисовки графика
        self.graph_canvas.bind('<Configure>', lambda e: self.draw_graph())

        self.graph_points = []
        self.temp_points = []
        self.max_points = 60
        self.cpu_temp = None
        self.temp_available = False
        
        # Инициализация температуры
        self.init_temp_monitoring()

        # Информационная панель
        info_frame = tk.Frame(main_frame, bg="#1e293b", relief=tk.FLAT, bd=0)
        info_frame.pack(fill=tk.X, pady=(15, 0))
        
        info_inner = ttk.Frame(info_frame)
        info_inner.pack(fill=tk.BOTH, padx=20, pady=15)
        info_inner.configure(style="Control.TFrame")
        
        info_text = (
            "ℹ️ Приложение создает реальную нагрузку на процессор используя отдельные потоки.\n"
            "Нагрузка отображается в диспетчере задач Windows. Для остановки используйте кнопку."
        )
        ttk.Label(info_inner, text=info_text, foreground="#94a3b8", 
                 background="#1e293b", justify=tk.LEFT, font=("Segoe UI", 9)).pack(anchor=tk.W)

        # Запуск обновления интерфейса
        self.update_display_loop()
        
        # Запуск мониторинга температуры
        self.update_temp_loop()
        
        # Принудительная отрисовка графика после инициализации
        self.root.after(500, lambda: self.draw_graph())

    def on_slider_change(self, event=None):
        val = self.load_var.get()
        self.load_label.config(text=f"{val}%")
        if self.is_running:
            self.target_load = val / 100.0
            # Обновляем общее значение нагрузки
            self.shared_load.value = self.target_load

    def start_load(self):
        if self.is_running:
            return
        self.is_running = True
        self.stop_event.clear()
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.target_load = self.load_var.get() / 100.0
        self.shared_load.value = self.target_load
        
        # Создаем процессы для нагрузки CPU (multiprocessing обходит GIL)
        # Используем все доступные ядра
        num_processes = self.num_cores
        for i in range(num_processes):
            process = multiprocessing.Process(target=cpu_load_worker_process, 
                                             args=(self.stop_event, self.shared_load),
                                             daemon=True)
            process.start()
            self.processes.append(process)

    def stop_load(self):
        self.is_running = False
        self.stop_event.set()
        # Ждем завершения процессов
        for process in self.processes:
            process.join(timeout=0.5)
            if process.is_alive():
                process.terminate()
        self.processes.clear()
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.current_load = 0

    def init_temp_monitoring(self):
        """Инициализация мониторинга температуры CPU"""
        try:
            # Пробуем использовать psutil (если установлен)
            import psutil
            self.temp_available = True
            self.get_temp_psutil = psutil.sensors_temperatures
        except ImportError:
            # Fallback на другие методы
            self.temp_available = self.check_temp_availability()
    
    def check_temp_availability(self):
        """Проверка доступности получения температуры"""
        if platform.system() == "Windows":
            try:
                # Пробуем через wmic
                result = subprocess.run(['wmic', 'cpu', 'get', 'temperature', '/format:value'],
                                      capture_output=True, text=True, timeout=2)
                return 'Temperature' in result.stdout
            except:
                return False
        return False
    
    def get_cpu_temperature(self):
        """Получение температуры CPU"""
        try:
            # Метод 1: psutil (если доступен)
            if hasattr(self, 'get_temp_psutil'):
                try:
                    import psutil
                    temps = psutil.sensors_temperatures()
                    if temps:
                        # Ищем температуру CPU
                        for name, entries in temps.items():
                            if 'cpu' in name.lower() or 'core' in name.lower():
                                for entry in entries:
                                    if entry.current:
                                        return entry.current
                        # Если не нашли CPU, берем первую доступную
                        for name, entries in temps.items():
                            for entry in entries:
                                if entry.current:
                                    return entry.current
                except:
                    pass
        except:
            pass
        
        # Метод 2: Windows WMI через wmic (более надежный способ)
        if platform.system() == "Windows":
            try:
                # Пробуем получить через MSAcpi_ThermalZoneTemperature
                result = subprocess.run(['wmic', '/namespace:\\\\root\\wmi', 'PATH', 
                                       'MSAcpi_ThermalZoneTemperature', 'get', 'CurrentTemperature'],
                                      capture_output=True, text=True, timeout=2, 
                                      creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0)
                if result.returncode == 0 and result.stdout:
                    lines = result.stdout.strip().split('\n')
                    temps = []
                    for line in lines:
                        line = line.strip()
                        if line and line.isdigit():
                            # Температура в десятых долях Кельвина
                            temp_kelvin = int(line) / 10.0
                            temp_celsius = temp_kelvin - 273.15
                            if 0 < temp_celsius < 150:  # Разумный диапазон
                                temps.append(temp_celsius)
                    if temps:
                        return max(temps)  # Берем максимальную температуру
            except:
                pass
            
            # Метод 3: Альтернативный способ через wmic cpu
            try:
                result = subprocess.run(['wmic', 'cpu', 'get', 'temperature', '/format:value'],
                                      capture_output=True, text=True, timeout=2,
                                      creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0)
                if result.returncode == 0 and 'Temperature' in result.stdout:
                    for line in result.stdout.split('\n'):
                        if 'Temperature=' in line:
                            try:
                                temp = int(line.split('=')[1].strip())
                                if temp > 0:
                                    return temp
                            except:
                                pass
            except:
                pass
        
        return None
    
    def update_temp_loop(self):
        """Обновление температуры в отдельном цикле"""
        temp = self.get_cpu_temperature()
        if temp is not None:
            self.cpu_temp = temp
            self.temp_available = True
            color = self.get_temp_color(temp)
            self.temp_label.config(text=f"{temp:.1f}°C", foreground=color)
            self.temp_points.append(temp)
            if len(self.temp_points) > 100:
                self.temp_points.pop(0)
        else:
            if not self.temp_available:
                self.temp_label.config(text="N/A", foreground="#64748b")
        
        self.root.after(2000, self.update_temp_loop)  # Обновление каждые 2 секунды
    
    def get_temp_color(self, temp):
        """Цвет в зависимости от температуры"""
        if temp < 40:
            return "#10b981"  # Зеленый
        elif temp < 50:
            return "#84cc16"  # Лайм
        elif temp < 60:
            return "#f59e0b"  # Оранжевый
        elif temp < 70:
            return "#f97316"  # Темно-оранжевый
        else:
            return "#ef4444"  # Красный
    
    def update_display_loop(self):
        """Обновление интерфейса в главном потоке"""
        if self.is_running:
            # Приблизительная оценка нагрузки на основе целевого значения
            self.current_load = min(100, int(self.target_load * 100))
        else:
            self.current_load = max(0, self.current_load - 5)  # Плавное уменьшение
        
        self.update_display(self.current_load)
        self.root.after(100, self.update_display_loop)  # Обновление каждые 100мс

    def update_display(self, percent):
        self.heat_label.config(text=f"{percent}%")
        color = self.get_heat_color(percent)
        
        # Обновление прогресс-бара
        self.heat_canvas.delete("all")
        w = self.heat_canvas.winfo_width()
        if w > 1:
            width = int((percent / 100.0) * w)
            # Градиентный эффект
            self.heat_canvas.create_rectangle(0, 0, width, 50, fill=color, outline="")
            # Добавляем свечение
            if width > 0:
                self.heat_canvas.create_rectangle(0, 0, width, 50, fill="", 
                                                 outline=color, width=2)

        # График
        self.graph_points.append(percent)
        if len(self.graph_points) > self.max_points:
            self.graph_points.pop(0)
        self.draw_graph()

    def draw_graph(self):
        self.graph_canvas.delete("all")
        w = self.graph_canvas.winfo_width()
        h = self.graph_canvas.winfo_height()
        
        # Проверяем размер canvas
        if w <= 1 or h <= 1:
            # Если размер еще не установлен, пробуем получить через update_idletasks
            self.graph_canvas.update_idletasks()
            w = self.graph_canvas.winfo_width()
            h = self.graph_canvas.winfo_height()
            if w <= 1 or h <= 1:
                return

        if len(self.graph_points) < 2:
            # Рисуем пустой график с подсказкой
            self.graph_canvas.create_text(w/2, h/2, text="Запустите нагрузку для отображения графика",
                                         fill="#64748b", font=("Segoe UI", 10))
            # Все равно рисуем сетку
            for i in range(0, 101, 25):
                y = h - (i / 100.0) * h
                self.graph_canvas.create_line(0, y, w, y, fill="#334155", width=1, dash=(2, 2))
                self.graph_canvas.create_text(5, y, text=f"{i}%", fill="#64748b", 
                                             font=("Segoe UI", 8), anchor=tk.W)
            return

        # Сетка
        for i in range(0, 101, 25):
            y = h - (i / 100.0) * h
            self.graph_canvas.create_line(0, y, w, y, fill="#334155", width=1, dash=(2, 2))
        
        # Подписи на оси Y
        for i in range(0, 101, 25):
            y = h - (i / 100.0) * h
            self.graph_canvas.create_text(5, y, text=f"{i}%", fill="#64748b", 
                                         font=("Segoe UI", 8), anchor=tk.W)

        # Линия графика
        points = []
        num_points = len(self.graph_points)
        if num_points > 1:
            for i, val in enumerate(self.graph_points):
                x = i * (w / max(1, num_points - 1)) if num_points > 1 else 0
                y = h - (val / 100.0) * h
                points.extend([x, y])
        
        if len(points) >= 4:
            # Заливка под графиком (сначала, чтобы линия была сверху)
            fill_points = points + [w, h, 0, h]
            self.graph_canvas.create_polygon(fill_points, fill="#3b82f640", outline="")
            # Основная линия
            self.graph_canvas.create_line(points, fill="#3b82f6", width=2.5, smooth=False, capstyle=tk.ROUND, joinstyle=tk.ROUND)
            
            # Точки на графике (только каждую 5-ю точку для производительности)
            for i in range(0, len(points), 10):
                if i + 1 < len(points):
                    x, y = points[i], points[i + 1]
                    self.graph_canvas.create_oval(x - 2, y - 2, x + 2, y + 2, 
                                                 fill="#3b82f6", outline="#60a5fa", width=1)

    def get_heat_color(self, percent):
        """Цветовая схема в зависимости от нагрузки"""
        if percent < 30:
            return "#10b981"  # Зеленый
        elif percent < 50:
            return "#84cc16"  # Лайм
        elif percent < 70:
            return "#f59e0b"  # Оранжевый
        elif percent < 90:
            return "#f97316"  # Темно-оранжевый
        else:
            return "#ef4444"  # Красный

def cpu_load_worker_process(stop_event, shared_load):
    """Рабочий процесс, создающий реальную нагрузку на CPU"""
    cycle_time = 0.05  # 50 мс цикл для более плавного контроля
    
    while not stop_event.is_set():
        cycle_start = time.perf_counter()
        target_load = shared_load.value  # Читаем актуальное значение
        work_time = cycle_time * target_load
        
        # Фаза работы: интенсивные вычисления
        result = 0.0
        iteration = 0
        work_start = time.perf_counter()
        
        while (time.perf_counter() - work_start) < work_time:
            # Множественные сложные математические операции
            for _ in range(100):  # Пакетная обработка для эффективности
                x = math.sqrt(iteration * 1.23456789 + 0.123456)
                y = math.sin(x) * math.cos(x * 0.5)
                z = math.log(abs(y) + 1.0) ** 1.5
                result += z
                iteration += 1
            
            # Предотвращаем оптимизацию компилятором
            if result > 1e10:
                result = result / 1e5
            
            # Случайные операции для разнообразия нагрузки
            if iteration % 5000 == 0:
                result = result * 0.999 + random.random() * 0.001
        
        # Фаза простоя: короткий sleep для контроля уровня нагрузки
        if target_load < 1.0:
            elapsed = time.perf_counter() - cycle_start
            sleep_time = max(0, cycle_time - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)
        else:
            # Для 100% нагрузки продолжаем без пауз
            pass

if __name__ == "__main__":
    # Необходимо для Windows multiprocessing
    multiprocessing.freeze_support()
    
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    app = CPULoadSimulator(root)
    root.mainloop()
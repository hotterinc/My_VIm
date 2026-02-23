"""
Адаптер для библиотеки curses - шаблон проектирования "адаптер"
"""
import sys
import os
import platform

# Добавляем путь к виртуальному окружению в sys.path для windows-curses
if platform.system() == 'Windows':
    script_dir = os.path.dirname(os.path.abspath(__file__))
    venv_site_packages = os.path.join(script_dir, '.venv', 'lib', 'site-packages')
    if os.path.exists(venv_site_packages) and venv_site_packages not in sys.path:
        sys.path.insert(0, venv_site_packages)

# На Windows используем windows-curses вместо стандартного curses
if platform.system() == 'Windows':
    try:
        import curses
    except ImportError:
        raise ImportError("Требуется установить windows-curses для Windows: pip install windows-curses")
else:
    import curses

from typing import Optional, Tuple


class CursesAdapter:
    """Адаптер для работы с библиотекой curses"""
    
    def __init__(self):
        self.stdscr = None
        self.height = 0
        self.width = 0
    
    def init(self):
        """Инициализировать curses"""
        self.stdscr = curses.initscr()
        curses.noecho()
        curses.cbreak()
        self.stdscr.keypad(True)
        curses.curs_set(1)  # Видимый курсор
        
        # Инициализация цветов для подсветки синтаксиса
        try:
            curses.start_color()
            # Разные цветовые пары для разных типов токенов
            curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)    # Ключевые слова
            curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)   # Строки
            curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK) # Числа
            curses.init_pair(4, curses.COLOR_MAGENTA, curses.COLOR_BLACK) # Комментарии
            curses.init_pair(5, curses.COLOR_BLUE, curses.COLOR_BLACK)   # Имена функций/классов
        except:
            pass  # Если цвета не поддерживаются
        
        self.height, self.width = self.stdscr.getmaxyx()
        return True
    
    def deinit(self):
        """Деинициализировать curses"""
        if self.stdscr:
            curses.nocbreak()
            self.stdscr.keypad(False)
            curses.echo()
            curses.endwin()
    
    def get_size(self) -> Tuple[int, int]:
        """Получить размер экрана"""
        if self.stdscr:
            self.height, self.width = self.stdscr.getmaxyx()
        return self.height, self.width
    
    def clear(self):
        """Очистить экран"""
        if self.stdscr:
            self.stdscr.clear()
    
    def refresh(self):
        """Обновить экран"""
        if self.stdscr:
            self.stdscr.refresh()
    
    def addstr(self, y: int, x: int, text: str, attr: int = 0):
        """Добавить строку в позицию (y, x)"""
        if self.stdscr and 0 <= y < self.height and 0 <= x < self.width:
            try:
                # Обрезаем текст, если он не помещается
                max_len = self.width - x - 1
                if max_len > 0:
                    text = text[:max_len]
                    self.stdscr.addstr(y, x, text, attr)
            except curses.error:
                pass  # Игнорируем ошибки выхода за границы
    
    def move(self, y: int, x: int):
        """Переместить курсор в позицию (y, x)"""
        if self.stdscr:
            try:
                # Обновляем размер экрана
                self.height, self.width = self.stdscr.getmaxyx()
                # Ограничиваем координаты границами экрана
                y = max(0, min(y, self.height - 1))
                x = max(0, min(x, self.width - 1))
                self.stdscr.move(y, x)
                # Убеждаемся, что курсор видим
                curses.curs_set(1)
            except curses.error:
                pass
    
    def getch(self) -> int:
        """Получить символ с клавиатуры"""
        if self.stdscr:
            return self.stdscr.getch()
        return -1
    
    def getkey(self) -> str:
        """Получить ключ с клавиатуры"""
        if self.stdscr:
            try:
                return self.stdscr.getkey()
            except curses.error:
                return ''
        return ''
    
    def set_cursor(self, visible: bool):
        """Установить видимость курсора"""
        if visible:
            curses.curs_set(1)
        else:
            curses.curs_set(0)
    
    def get_cursor_pos(self) -> Tuple[int, int]:
        """Получить текущую позицию курсора"""
        if self.stdscr:
            try:
                return self.stdscr.getyx()
            except curses.error:
                return 0, 0
        return 0, 0
    
    def hline(self, y: int, x: int, ch: str, n: int):
        """Нарисовать горизонтальную линию"""
        if self.stdscr and 0 <= y < self.height:
            try:
                self.stdscr.hline(y, x, ord(ch), min(n, self.width - x))
            except curses.error:
                pass
    
    def vline(self, y: int, x: int, ch: str, n: int):
        """Нарисовать вертикальную линию"""
        if self.stdscr and 0 <= y < self.height:
            try:
                self.stdscr.vline(y, x, ord(ch), min(n, self.height - y))
            except curses.error:
                pass
    
    def attron(self, attr: int):
        """Включить атрибут"""
        if self.stdscr:
            self.stdscr.attron(attr)
    
    def attroff(self, attr: int):
        """Выключить атрибут"""
        if self.stdscr:
            self.stdscr.attroff(attr)
    
    def attrset(self, attr: int):
        """Установить атрибут"""
        if self.stdscr:
            self.stdscr.attrset(attr)



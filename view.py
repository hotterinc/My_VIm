"""
View - компонент для отображения через curses адаптер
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

from curses_adapter import CursesAdapter
from model import Model
from typing import Optional


class View:
    """Представление текстового редактора"""
    
    MODE_NAVIGATION = "NAVIGATION"
    MODE_INSERT = "INSERT"
    MODE_COMMAND = "COMMAND"
    MODE_SEARCH = "SEARCH"
    MODE_HELP = "HELP"
    
    def __init__(self, adapter: CursesAdapter):
        self.adapter = adapter
        self.scroll_row = 0  # Первая видимая строка
        self.scroll_col = 0  # Первый видимый столбец
        self.line_numbers = False
        self.model = None  # Будет установлен в update()
        
        # Паттерн "Декоратор" - инициализация рендереров (отложенная)
        self.base_renderer = None
        self.syntax_renderer = None
        self.syntax_highlighting_enabled = False
        self._init_renderers()
    
    def _init_renderers(self):
        """Инициализация рендереров (отложенная, чтобы избежать проблем с импортом curses)"""
        try:
            from decorator_pattern import PlainTextRenderer, SyntaxHighlighterDecorator
            self.base_renderer = PlainTextRenderer()
            self.syntax_renderer = SyntaxHighlighterDecorator(self.base_renderer)
        except ImportError:
            # Если не удалось импортировать, создаём заглушки
            class PlainTextRenderer:
                def render(self, text, row, col):
                    return text, curses.A_NORMAL
            self.base_renderer = PlainTextRenderer()
            self.syntax_renderer = PlainTextRenderer()
        
        self.syntax_highlighting_enabled = False
    
    def update(self, model: Model, cursor_row: int, cursor_col: int, mode: str, 
               command_line: str = "", search_text: str = ""):
        """Обновить отображение"""
        # Сохраняем ссылку на model
        self.model = model
        
        self.adapter.clear()
        height, width = self.adapter.get_size()
        
        # Высота области редактирования (без строки состояния)
        edit_height = height - 1
        
        # Обновляем scroll для курсора
        self._update_scroll(cursor_row, cursor_col, edit_height, width)
        
        # Отображаем строки
        self._draw_lines(model, edit_height, width)
        
        # Отображаем строку состояния
        self._draw_status_line(model, cursor_row, mode, command_line, search_text, width)
        
        # Отображаем курсор ПОСЛЕ всего остального (передаём model первым параметром)
        self._draw_cursor(model, cursor_row, cursor_col, edit_height, width)
        
        self.adapter.refresh()
    
    def _update_scroll(self, cursor_row: int, cursor_col: int, height: int, width: int):
        """Обновить позицию прокрутки"""
        # Вертикальная прокрутка
        if cursor_row < self.scroll_row:
            self.scroll_row = cursor_row
        elif cursor_row >= self.scroll_row + height:
            self.scroll_row = cursor_row - height + 1
        
        # Горизонтальная прокрутка
        line_num_width = len(str(self.scroll_row + height)) + 2 if self.line_numbers else 0
        available_width = width - line_num_width
        
        if cursor_col < self.scroll_col:
            self.scroll_col = cursor_col
        elif cursor_col >= self.scroll_col + available_width:
            self.scroll_col = cursor_col - available_width + 1
    
    def _draw_lines(self, model: Model, height: int, width: int):
        """Отрисовать строки текста"""
        line_num_width = len(str(self.scroll_row + height)) + 2 if self.line_numbers else 0
        available_width = width - line_num_width
        
        for i in range(height):
            line_idx = self.scroll_row + i
            if line_idx < model.get_line_count():
                line_text = model.get_line_text(line_idx)
                
                # Номера строк
                if self.line_numbers:
                    line_num = str(line_idx + 1)
                    self.adapter.addstr(i, 0, line_num.rjust(line_num_width - 1) + " ")
                
                # Текст строки с применением подсветки синтаксиса (паттерн "Декоратор")
                start_col = self.scroll_col
                if start_col < len(line_text):
                    visible_text = line_text[start_col:start_col + available_width]
                    # Применяем подсветку синтаксиса через декоратор
                    if self.syntax_highlighting_enabled and self.syntax_renderer:
                        # Используем улучшенную подсветку с токенами
                        self._draw_syntax_highlighted_text(i, line_num_width, visible_text, line_idx, start_col, available_width)
                    else:
                        rendered_text, attr = self._render_text_with_syntax(visible_text, line_idx, start_col)
                        self.adapter.addstr(i, line_num_width, rendered_text, attr)
                elif line_num_width > 0:
                    # Пустая строка, но показываем номер
                    pass
    
    def _draw_cursor(self, model: Model, cursor_row: int, cursor_col: int, height: int, width: int):
        """Отрисовать курсор"""
        line_num_width = len(str(self.scroll_row + height)) + 2 if self.line_numbers else 0
        
        # Вычисляем видимую позицию курсора (height - это высота области редактирования)
        visible_row = cursor_row - self.scroll_row
        
        # Проверяем, что курсор в видимой области редактирования (не в строке состояния)
        if 0 <= visible_row < height:
            line_idx = self.scroll_row + visible_row
            
            # Получаем реальную позицию курсора в строке
            if line_idx < model.get_line_count():
                line_text = model.get_line_text(line_idx)
                max_col = len(line_text)
                # Ограничиваем курсор длиной строки (можно быть в конце строки)
                actual_col = min(cursor_col, max_col)
            else:
                # Если строка не существует, курсор в начале
                actual_col = 0
            
            # Вычисляем видимую колонку с учётом прокрутки и номеров строк
            # Курсор должен быть на позиции actual_col в тексте, но с учётом прокрутки
            visible_col = actual_col - self.scroll_col + line_num_width
            
            # Убеждаемся, что курсор в пределах видимой области текста
            if visible_col < line_num_width:
                # Курсор слева от видимой области - показываем в начале видимой области текста
                visible_col = line_num_width
            elif visible_col >= width:
                # Курсор справа от видимой области - показываем в конце видимой области
                visible_col = width - 1
            
            # Финальная проверка границ
            visible_col = max(line_num_width, min(visible_col, width - 1))
            visible_row = max(0, min(visible_row, height - 1))
            
            # Перемещаем курсор
            self.adapter.move(visible_row, visible_col)
    
    def _draw_status_line(self, model: Model, cursor_row: int, mode: str, 
                         command_line: str, search_text: str, width: int):
        """Отрисовать строку состояния"""
        height, _ = self.adapter.get_size()
        status_y = height - 1
        
        # Формируем строку состояния
        mode_str = f"-- {mode} --"
        filename = model.filename or "[No Name]"
        line_info = f"{cursor_row + 1}/{model.get_line_count()}"
        modified = "[+]" if model.is_modified() else ""
        
        # Команда или поиск
        input_text = ""
        if mode == self.MODE_COMMAND:
            input_text = ":" + command_line
        elif mode == self.MODE_SEARCH:
            input_text = "/" + search_text if search_text else "/"
        
        # Собираем строку состояния
        status_parts = [mode_str, filename, line_info, modified]
        if input_text:
            status_parts.insert(1, input_text)
        
        status_line = " | ".join(status_parts)
        
        # Обрезаем, если не помещается
        if len(status_line) > width:
            status_line = status_line[:width - 3] + "..."
        
        # Выделяем строку состояния
        self.adapter.attron(curses.A_REVERSE)
        self.adapter.addstr(status_y, 0, status_line.ljust(width))
        self.adapter.attroff(curses.A_REVERSE)
    
    def set_line_numbers(self, enabled: bool):
        """Включить/выключить нумерацию строк"""
        self.line_numbers = enabled
    
    def get_scroll(self) -> tuple:
        """Получить текущую позицию прокрутки"""
        return self.scroll_row, self.scroll_col
    
    def toggle_syntax_highlighting(self):
        """Включить/выключить подсветку синтаксиса (паттерн "Декоратор")"""
        self.syntax_highlighting_enabled = not self.syntax_highlighting_enabled
        if self.syntax_highlighting_enabled:
            self.syntax_renderer.enable()
        else:
            self.syntax_renderer.disable()
    
    def _draw_syntax_highlighted_text(self, y: int, x: int, text: str, line_idx: int, start_col: int, max_width: int):
        """Отрисовать текст с подсветкой синтаксиса токен за токеном"""
        if not self.syntax_renderer or not hasattr(self.syntax_renderer, '_get_tokens_for_line'):
            # Fallback на простую подсветку
            rendered_text, attr = self._render_text_with_syntax(text, line_idx, start_col)
            self.adapter.addstr(y, x, rendered_text, attr)
            return
        
        # Получаем токены из декоратора
        tokens = self.syntax_renderer._get_tokens_for_line(text, line_idx, start_col)
        
        current_x = x
        text_pos = 0
        
        # Отрисовываем токены с разными цветами
        for token_type, token_start, token_end in sorted(tokens, key=lambda t: t[1]):
            # Пропускаем текст до токена
            if text_pos < token_start:
                normal_text = text[text_pos:token_start]
                if current_x + len(normal_text) <= x + max_width:
                    self.adapter.addstr(y, current_x, normal_text, curses.A_NORMAL)
                    current_x += len(normal_text)
                text_pos = token_start
            
            # Отрисовываем токен с цветом
            if text_pos < token_end:
                token_text = text[token_start:min(token_end, len(text))]
                color_attr = self.syntax_renderer._get_color_for_token(token_type)
                if color_attr and current_x + len(token_text) <= x + max_width:
                    try:
                        self.adapter.addstr(y, current_x, token_text, color_attr)
                    except:
                        self.adapter.addstr(y, current_x, token_text, curses.A_NORMAL)
                    current_x += len(token_text)
                text_pos = token_end
        
        # Отрисовываем оставшийся текст
        if text_pos < len(text):
            remaining_text = text[text_pos:]
            if current_x + len(remaining_text) <= x + max_width:
                self.adapter.addstr(y, current_x, remaining_text, curses.A_NORMAL)
    
    def _render_text_with_syntax(self, text: str, row: int, col: int) -> tuple:
        """Отрендерить текст с применением подсветки синтаксиса"""
        if self.base_renderer is None:
            self._init_renderers()
        
        if self.syntax_highlighting_enabled and self.syntax_renderer:
            # Используем улучшенную подсветку с разными цветами
            return self.syntax_renderer.render(text, row, col)
        elif self.base_renderer:
            return self.base_renderer.render(text, row, col)
        else:
            return text, curses.A_NORMAL


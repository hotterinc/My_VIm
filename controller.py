"""
Controller - компонент для обработки команд пользователя
"""
from model import Model
from view import View
from typing import Optional, Tuple
from command_pattern import CommandInvoker, ToggleLineNumbersCommand, SaveFileCommand, QuitCommand
from singleton_pattern import CommandHistorySingleton


class Controller:
    """Контроллер текстового редактора"""
    
    MODE_NAVIGATION = View.MODE_NAVIGATION
    MODE_INSERT = View.MODE_INSERT
    MODE_COMMAND = View.MODE_COMMAND
    MODE_SEARCH = View.MODE_SEARCH
    MODE_SEARCH_BACKWARD = "SEARCH_BACKWARD"
    
    def __init__(self, model: Model, view: View):
        self.model = model
        self.view = view
        self.mode = self.MODE_NAVIGATION
        self.cursor_row = 0
        self.cursor_col = 0
        self.command_buffer = ""
        self.search_text = ""
        self.last_search_forward = True
        self.clipboard = None  # Для копирования/вставки
        self.clipboard_is_line = False  # Флаг: True если скопирована строка (yy), False если слово (yw)
        self.last_command = None
        self.number_buffer = ""  # Буфер для числовых команд (например, 10G)
        self.last_cursor_row = 0  # Для отслеживания изменений строки
        
        # Паттерн "Команда" - вызывающий объект для выполнения команд
        self.command_invoker = CommandInvoker()
        
        # Паттерн "Одиночка" - история команд
        self.command_history_singleton = CommandHistorySingleton()
    
    def handle_key(self, key: str) -> bool:
        """Обработать нажатие клавиши. Возвращает True, если нужно продолжить работу"""
        if self.mode == self.MODE_NAVIGATION:
            return self._handle_navigation(key)
        elif self.mode == self.MODE_INSERT:
            return self._handle_insert(key)
        elif self.mode == self.MODE_COMMAND:
            return self._handle_command(key)
        elif self.mode == self.MODE_SEARCH:
            return self._handle_search(key)
        elif self.mode == self.MODE_SEARCH_BACKWARD:
            return self._handle_search(key)
        return True
    
    def _handle_navigation(self, key: str) -> bool:
        """Обработка режима навигации"""
        if key == '\x1b':  # ESC - ничего не делаем в режиме навигации
            return True
        if key == ':':  # Переход в режим команд
            self.mode = self.MODE_COMMAND
            self.command_buffer = ""
            return True
        
        # Переход в режим ввода
        if key == 'i':
            # Сохраняем снимок строки перед началом редактирования
            self.model.save_line_snapshot(self.cursor_row)
            self.last_cursor_row = self.cursor_row
            self.mode = self.MODE_INSERT
            return True
        if key == 'I':
            # Сохраняем снимок строки перед началом редактирования
            self.model.save_line_snapshot(self.cursor_row)
            self.last_cursor_row = self.cursor_row
            self.cursor_col = 0
            self.mode = self.MODE_INSERT
            return True
        if key == 'A':
            # Сохраняем снимок строки перед началом редактирования
            self.model.save_line_snapshot(self.cursor_row)
            self.last_cursor_row = self.cursor_row
            line = self.model.get_line(self.cursor_row)
            if line:
                self.cursor_col = len(line)
            self.mode = self.MODE_INSERT
            return True
        if key == 'S':
            # Сохраняем снимок строки перед очисткой
            self.model.save_line_snapshot(self.cursor_row)
            self.last_cursor_row = self.cursor_row
            self.model.clear_line(self.cursor_row)
            self.cursor_col = 0
            self.mode = self.MODE_INSERT
            return True
        if key == 'r':
            # Режим замены одного символа - переходим в специальный режим
            self.last_command = 'r'
            return True  # Будет обработано следующим символом
        
        # Поиск
        if key == '/':
            self.mode = self.MODE_SEARCH
            self.search_text = ""
            self.last_search_forward = True
            return True
        if key == '?':
            self.mode = self.MODE_SEARCH_BACKWARD
            self.search_text = ""
            self.last_search_forward = False
            return True
        if key == 'n':
            # Повторить поиск в том же направлении
            if self.search_text:
                forward = self.last_search_forward
                row, col = self.model.find_text(self.search_text, self.cursor_row, 
                                               self.cursor_col + 1 if forward else self.cursor_col - 1, 
                                               forward)
                if row is not None:
                    self.cursor_row = row
                    self.cursor_col = col
            return True
        if key == 'N':
            # Повторить поиск в обратном направлении
            if self.search_text:
                forward = not self.last_search_forward
                row, col = self.model.find_text(self.search_text, self.cursor_row, 
                                               self.cursor_col - 1 if forward else self.cursor_col + 1, 
                                               forward)
                if row is not None:
                    self.cursor_row = row
                    self.cursor_col = col
            return True
        
        # Обработка числовых префиксов
        if key.isdigit():
            self.number_buffer += key
            return True
        
        # Навигация
        # VIM-стиль: h, j, k, l для навигации
        if key == 'KEY_RIGHT' or key == '\x06' or key == 'l':  # Стрелка вправо или 'l'
            self.number_buffer = ""  # Сбрасываем буфер при других командах
            self._move_right()
        elif key == 'KEY_LEFT' or key == '\x02' or key == 'h':  # Стрелка влево или 'h'
            self.number_buffer = ""
            self._move_left()
        elif key == 'KEY_UP' or key == '\x10' or key == 'k':  # Стрелка вверх или 'k'
            self.number_buffer = ""
            self._move_up()
        elif key == 'KEY_DOWN' or key == '\x0e' or key == 'j':  # Стрелка вниз или 'j'
            self.number_buffer = ""
            self._move_down()
        elif key == '^' or key == '0':
            self.number_buffer = ""
            self._move_to_line_start()
        elif key == '$':
            self.number_buffer = ""
            self._move_to_line_end()
        elif key == 'w':
            self.number_buffer = ""
            self._move_word_forward()
        elif key == 'b':
            self.number_buffer = ""
            self._move_word_backward()
        elif key == 'g':
            # Обработка 'gg' будет через буфер команд
            self.number_buffer = ""
            self.last_command = 'g'
            return True
        elif key == 'G':
            # Проверяем, есть ли число в буфере
            if self.number_buffer.isdigit():
                line_num = int(self.number_buffer) - 1
                if 0 <= line_num < self.model.get_line_count():
                    self.cursor_row = line_num
                    self.cursor_col = 0
                self.number_buffer = ""
            else:
                self._move_to_file_end()
            self.number_buffer = ""
        elif key == 'KEY_PPAGE':
            self.number_buffer = ""
            self._page_up()
        elif key == 'KEY_NPAGE':
            self.number_buffer = ""
            self._page_down()
        
        # Редактирование
        elif key == 'x':
            self.number_buffer = ""
            self._delete_char_after()
        elif key == 'dd':
            self.number_buffer = ""
            self._delete_line()
        elif key == 'diw':
            self.number_buffer = ""
            self._delete_word()
        elif key == 'yy':
            self.number_buffer = ""
            self._yank_line()
        elif key == 'yw':
            self.number_buffer = ""
            self._yank_word()
        elif key == 'p':
            self.number_buffer = ""
            self._paste_after()
        elif key == 'u':
            self.number_buffer = ""
            self._undo()
        elif key == 'U':
            self.number_buffer = ""
            self._undo_line()
        elif key == 'gg':
            self.number_buffer = ""
            self._move_to_file_start()
        else:
            # Сбрасываем буфер для неизвестных команд
            self.number_buffer = ""
        
        return True
    
    def _handle_insert(self, key: str) -> bool:
        """Обработка режима ввода"""
        if key == '\x1b':  # ESC
            self.mode = self.MODE_NAVIGATION
            # Сохраняем снимок строки при выходе из режима ввода
            if self.cursor_row != self.last_cursor_row:
                self.model.save_line_snapshot(self.last_cursor_row)
                self.last_cursor_row = self.cursor_row
            return True
        
        # Сохраняем снимок строки при первом изменении
        if self.cursor_row != self.last_cursor_row:
            self.model.save_line_snapshot(self.last_cursor_row)
            self.last_cursor_row = self.cursor_row
        
        if key == 'KEY_BACKSPACE' or key == '\x7f' or key == '\x08':
            self._backspace()
        elif key == '\n' or key == '\r':
            self._insert_newline()
        elif len(key) == 1 and ord(key) >= 32:  # Печатный символ
            self._insert_char(key)
        
        return True
    
    def _handle_command(self, key: str) -> bool:
        """Обработка режима команд"""
        if key == '\x1b':  # ESC
            self.mode = self.MODE_NAVIGATION
            self.command_buffer = ""
            return True
        
        # Навигация по истории команд (стрелки вверх/вниз)
        if key == 'KEY_UP':
            # Получаем предыдущую команду из истории
            history = self.command_history_singleton.get_history()
            if history and len(history) > 0:
                # Находим текущую команду в истории
                try:
                    current_idx = history.index(self.command_buffer) if self.command_buffer in history else len(history)
                    if current_idx > 0:
                        self.command_buffer = history[current_idx - 1]
                except ValueError:
                    # Если команда не найдена, берём последнюю
                    if history:
                        self.command_buffer = history[-1]
            return True
        elif key == 'KEY_DOWN':
            # Получаем следующую команду из истории
            history = self.command_history_singleton.get_history()
            if history and len(history) > 0:
                try:
                    current_idx = history.index(self.command_buffer) if self.command_buffer in history else len(history)
                    if current_idx < len(history) - 1:
                        self.command_buffer = history[current_idx + 1]
                    else:
                        self.command_buffer = ""
                except ValueError:
                    self.command_buffer = ""
            return True
        
        if key == '\n' or key == '\r':  # Enter
            return self._execute_command()
        
        if key == 'KEY_BACKSPACE' or key == '\x7f' or key == '\x08':
            if self.command_buffer:
                self.command_buffer = self.command_buffer[:-1]
        elif len(key) == 1:
            self.command_buffer += key
        
        return True
    
    def _handle_search(self, key: str) -> bool:
        """Обработка режима поиска"""
        if key == '\x1b':  # ESC
            self.mode = self.MODE_NAVIGATION
            self.search_text = ""
            return True
        
        if key == '\n' or key == '\r':  # Enter
            return self._execute_search()
        
        if key == 'KEY_BACKSPACE' or key == '\x7f' or key == '\x08':
            if self.search_text:
                self.search_text = self.search_text[:-1]
        elif len(key) == 1:
            self.search_text += key
        
        return True
    
    def _execute_command(self) -> bool:
        """Выполнить команду"""
        cmd = self.command_buffer.strip()
        
        # Добавляем команду в историю через паттерн "Одиночка"
        self.command_history_singleton.add_command(cmd)
        
        if not cmd:
            self.mode = self.MODE_NAVIGATION
            return True
        
        parts = cmd.split()
        command = parts[0]
        args = parts[1:] if len(parts) > 1 else []
        
        # Используем паттерн "Команда" для выполнения команд
        if command == 'q':
            quit_cmd = QuitCommand(self.model, force=False)
            return self.command_invoker.execute_command(quit_cmd)
        elif command == 'q!':
            quit_cmd = QuitCommand(self.model, force=True)
            return self.command_invoker.execute_command(quit_cmd)
        elif command == 'w':
            save_cmd = SaveFileCommand(self.model, args[0] if args else None)
            self.command_invoker.execute_command(save_cmd)
        elif command == 'wq' or command == 'x':
            save_cmd = SaveFileCommand(self.model)
            self.command_invoker.execute_command(save_cmd)
            quit_cmd = QuitCommand(self.model, force=True)
            return self.command_invoker.execute_command(quit_cmd)
        elif command == 'wq!':
            save_cmd = SaveFileCommand(self.model, args[0] if args else None)
            self.command_invoker.execute_command(save_cmd)
            quit_cmd = QuitCommand(self.model, force=True)
            return self.command_invoker.execute_command(quit_cmd)
        elif command == 'o':
            if args:
                self.model.load_file(args[0])
                self.cursor_row = 0
                self.cursor_col = 0
        elif command == 'e!':
            # Перезагрузить файл
            if self.model.filename:
                self.model.load_file(self.model.filename)
        elif command == 'set' and len(args) > 0 and args[0] == 'num':
            # Используем паттерн "Команда" для переключения нумерации строк
            toggle_cmd = ToggleLineNumbersCommand(self.view)
            self.command_invoker.execute_command(toggle_cmd)
        elif command == 'sy':
            # Подсветка синтаксиса через паттерн "Декоратор"
            self.view.toggle_syntax_highlighting()
        elif command == 'h':
            # Показать историю команд
            history = self.command_history_singleton.get_last(10)
            # В реальной реализации можно показать в отдельном окне
            pass
        elif command == 'history':
            # Показать полную историю команд
            history = self.command_history_singleton.get_history()
            # В реальной реализации можно показать в отдельном окне
            pass
        elif command.isdigit():
            # Переход на строку
            line_num = int(command) - 1
            if 0 <= line_num < self.model.get_line_count():
                self.cursor_row = line_num
                self.cursor_col = 0
        
        self.mode = self.MODE_NAVIGATION
        self.command_buffer = ""
        return True
    
    def _execute_search(self) -> bool:
        """Выполнить поиск"""
        if not self.search_text:
            self.mode = self.MODE_NAVIGATION
            return True
        
        forward = (self.mode == self.MODE_SEARCH)
        row, col = self.model.find_text(self.search_text, self.cursor_row, 
                                       self.cursor_col, forward)
        
        if row is not None:
            self.cursor_row = row
            self.cursor_col = col
            self.mode = self.MODE_NAVIGATION
        else:
            # Текст не найден, остаёмся в режиме поиска
            pass
        
        return True
    
    # Методы навигации
    def _move_right(self):
        line = self.model.get_line(self.cursor_row)
        if line:
            # Ограничиваем курсор длиной строки
            max_col = len(line)
            if self.cursor_col < max_col:
                self.cursor_col += 1
            elif self.cursor_row < self.model.get_line_count() - 1:
                # Если в конце строки, переходим на следующую строку
                self.cursor_row += 1
                self.cursor_col = 0
        else:
            # Пустая строка
            if self.cursor_row < self.model.get_line_count() - 1:
                self.cursor_row += 1
                self.cursor_col = 0
    
    def _move_left(self):
        if self.cursor_col > 0:
            self.cursor_col -= 1
        elif self.cursor_row > 0:
            # Если в начале строки, переходим на предыдущую строку в конец
            self.cursor_row -= 1
            line = self.model.get_line(self.cursor_row)
            if line:
                self.cursor_col = len(line)
            else:
                self.cursor_col = 0
    
    def _move_up(self):
        if self.cursor_row > 0:
            self.cursor_row -= 1
            line = self.model.get_line(self.cursor_row)
            if line:
                # Сохраняем позицию курсора или ограничиваем длиной строки
                self.cursor_col = min(self.cursor_col, len(line))
            else:
                self.cursor_col = 0
    
    def _move_down(self):
        if self.cursor_row < self.model.get_line_count() - 1:
            self.cursor_row += 1
            line = self.model.get_line(self.cursor_row)
            if line:
                # Сохраняем позицию курсора или ограничиваем длиной строки
                self.cursor_col = min(self.cursor_col, len(line))
            else:
                self.cursor_col = 0
    
    def _move_to_line_start(self):
        self.cursor_col = 0
    
    def _move_to_line_end(self):
        line = self.model.get_line(self.cursor_row)
        if line:
            self.cursor_col = len(line)
        else:
            self.cursor_col = 0
    
    def _move_word_forward(self):
        line = self.model.get_line(self.cursor_row)
        if not line:
            return
        
        line_text = self.model.get_line_text(self.cursor_row)
        if self.cursor_col >= len(line_text):
            if self.cursor_row < self.model.get_line_count() - 1:
                self.cursor_row += 1
                self.cursor_col = 0
            return
        
        # Пропускаем пробелы
        while self.cursor_col < len(line_text) and line_text[self.cursor_col] in ' \t':
            self.cursor_col += 1
        
        # Переходим к концу слова
        while self.cursor_col < len(line_text) and line_text[self.cursor_col] not in ' \t':
            self.cursor_col += 1
    
    def _move_word_backward(self):
        line = self.model.get_line(self.cursor_row)
        if not line:
            return
        
        line_text = self.model.get_line_text(self.cursor_row)
        
        # Если в начале строки, переходим на предыдущую
        if self.cursor_col == 0:
            if self.cursor_row > 0:
                self.cursor_row -= 1
                line_text = self.model.get_line_text(self.cursor_row)
                self.cursor_col = len(line_text)
            else:
                return
        
        # Пропускаем пробелы назад
        while self.cursor_col > 0 and line_text[self.cursor_col - 1] in ' \t':
            self.cursor_col -= 1
        
        # Переходим к началу слова
        while self.cursor_col > 0 and line_text[self.cursor_col - 1] not in ' \t':
            self.cursor_col -= 1
    
    def _move_to_file_start(self):
        self.cursor_row = 0
        self.cursor_col = 0
    
    def _move_to_file_end(self):
        self.cursor_row = self.model.get_line_count() - 1
        line = self.model.get_line(self.cursor_row)
        if line:
            self.cursor_col = len(line)
        else:
            self.cursor_col = 0
    
    def _page_up(self):
        height, _ = self.view.adapter.get_size()
        self.cursor_row = max(0, self.cursor_row - height + 1)
        line = self.model.get_line(self.cursor_row)
        if line:
            self.cursor_col = min(self.cursor_col, len(line))
    
    def _page_down(self):
        height, _ = self.view.adapter.get_size()
        self.cursor_row = min(self.model.get_line_count() - 1, 
                             self.cursor_row + height - 1)
        line = self.model.get_line(self.cursor_row)
        if line:
            self.cursor_col = min(self.cursor_col, len(line))
    
    # Методы редактирования
    def _insert_char(self, char: str):
        self.model.insert_char(self.cursor_row, self.cursor_col, char)
        self.cursor_col += 1
    
    def _insert_newline(self):
        self.model.split_line(self.cursor_row, self.cursor_col)
        self.cursor_row += 1
        self.cursor_col = 0
    
    def _backspace(self):
        if self.cursor_col > 0:
            line = self.model.get_line(self.cursor_row)
            if line:
                line.erase(self.cursor_col - 1, 1)
                self.cursor_col -= 1
        elif self.cursor_row > 0:
            # Объединяем с предыдущей строкой
            prev_line = self.model.get_line(self.cursor_row - 1)
            if prev_line:
                self.cursor_col = len(prev_line)
            self.model.join_line(self.cursor_row - 1)
            self.cursor_row -= 1
    
    def _delete_char_after(self):
        self.model.delete_char(self.cursor_row, self.cursor_col)
    
    def _delete_line(self):
        """Вырезать текущую строку (удалить и сохранить в буфер обмена)"""
        # Сначала копируем строку в буфер обмена
        copied = self.model.copy_line(self.cursor_row)
        if copied:
            self.clipboard = copied
            self.clipboard_is_line = True  # Это строка для вставки
        
        # Затем удаляем строку
        self.model.delete_line(self.cursor_row)
        if self.cursor_row >= self.model.get_line_count():
            self.cursor_row = self.model.get_line_count() - 1
        line = self.model.get_line(self.cursor_row)
        if line:
            self.cursor_col = min(self.cursor_col, len(line))
        else:
            self.cursor_col = 0
    
    def _delete_word(self):
        self.model.delete_word(self.cursor_row, self.cursor_col)
    
    def _yank_line(self):
        """Копировать текущую строку в буфер обмена"""
        copied = self.model.copy_line(self.cursor_row)
        if copied:
            self.clipboard = copied
            # Сохраняем информацию о том, что это строка (для правильной вставки)
            self.clipboard_is_line = True
    
    def _yank_word(self):
        """Копировать слово под курсором в буфер обмена"""
        copied = self.model.copy_word(self.cursor_row, self.cursor_col)
        if copied:
            self.clipboard = copied
            # Сохраняем информацию о том, что это не строка
            self.clipboard_is_line = False
    
    def _paste_after(self):
        """Вставить после курсора"""
        if not self.clipboard:
            return
        
        text = self.clipboard.c_str() if hasattr(self.clipboard, 'c_str') else str(self.clipboard)
        if not text:
            return
        
        # Проверяем, была ли скопирована строка (yy) или слово (yw)
        is_line = getattr(self, 'clipboard_is_line', False)
        
        if is_line:
            # Вставка строки: вставляем как новую строку после текущей
            # Разделяем текущую строку в позиции курсора, если нужно
            line = self.model.get_line(self.cursor_row)
            if line and self.cursor_col < len(line):
                # Если курсор не в конце строки, разделяем строку
                self.model.split_line(self.cursor_row, self.cursor_col)
                self.cursor_row += 1
                self.cursor_col = 0
            else:
                # Курсор в конце строки, просто переходим на следующую
                self.cursor_row += 1
                if self.cursor_row >= self.model.get_line_count():
                    # Добавляем новую пустую строку
                    import mystring_cpp
                    self.model.lines.append(mystring_cpp.MyString())
                self.cursor_col = 0
            
            # Вставляем скопированную строку
            if self.model.paste(self.cursor_row, 0, text):
                self.cursor_col = len(text)
        else:
            # Вставка слова или текста: вставляем в текущую позицию
            if self.model.paste(self.cursor_row, self.cursor_col, text):
                self.cursor_col += len(text)
    
    def _undo(self):
        self.model.undo()
    
    def _undo_line(self):
        """Отмена всех изменений в текущей строке"""
        if self.model.restore_line_snapshot(self.cursor_row):
            # Обновляем позицию курсора
            line = self.model.get_line(self.cursor_row)
            if line:
                self.cursor_col = min(self.cursor_col, len(line))
    
    def get_state(self):
        """Получить текущее состояние для отображения"""
        # Ограничиваем курсор границами документа
        if self.cursor_row < 0:
            self.cursor_row = 0
        if self.cursor_row >= self.model.get_line_count():
            self.cursor_row = max(0, self.model.get_line_count() - 1)
        
        # Ограничиваем курсор длиной текущей строки
        line = self.model.get_line(self.cursor_row)
        if line:
            max_col = len(line)
            if self.cursor_col > max_col:
                self.cursor_col = max_col
        else:
            self.cursor_col = 0
        
        if self.cursor_col < 0:
            self.cursor_col = 0
        
        command_line = ""
        search_text = ""
        
        if self.mode == self.MODE_COMMAND:
            command_line = self.command_buffer
        elif self.mode == self.MODE_SEARCH or self.mode == self.MODE_SEARCH_BACKWARD:
            search_text = self.search_text
        
        return {
            'mode': self.mode,
            'cursor_row': self.cursor_row,
            'cursor_col': self.cursor_col,
            'command_line': command_line,
            'search_text': search_text
        }


"""
Model - компонент для работы с текстом через класс MyString
"""
import mystring_cpp


class Model:
    """Модель данных текстового редактора"""
    
    def __init__(self):
        self.lines = []  # Список строк (каждая строка - объект MyString)
        self.filename = None
        self.modified = False
        self.undo_stack = []  # Стек для отмены операций
        self.line_snapshots = {}  # Снимки строк для отмены изменений в строке
        
    def load_file(self, filename):
        """Загрузить файл"""
        try:
            with open(filename, 'r', encoding='latin-1') as f:  # 1-байтовая кодировка
                self.lines = [mystring_cpp.MyString(line.rstrip('\n\r')) for line in f]
            self.filename = filename
            self.modified = False
            return True
        except FileNotFoundError:
            self.lines = [mystring_cpp.MyString()]
            self.filename = filename
            self.modified = False
            return True
        except Exception as e:
            return False
    
    def save_file(self, filename=None):
        """Сохранить файл"""
        save_name = filename or self.filename
        if not save_name:
            return False
        try:
            with open(save_name, 'w', encoding='latin-1') as f:
                for line in self.lines:
                    f.write(line.c_str() if hasattr(line, 'c_str') else str(line))
                    f.write('\n')
            self.filename = save_name
            self.modified = False
            return True
        except Exception:
            return False
    
    def get_line(self, index):
        """Получить строку по индексу"""
        if 0 <= index < len(self.lines):
            return self.lines[index]
        return None
    
    def get_line_count(self):
        """Получить количество строк"""
        return len(self.lines)
    
    def insert_char(self, row, col, char):
        """Вставить символ в позицию (row, col)"""
        if row < 0 or row >= len(self.lines):
            return False
        line = self.lines[row]
        if col < 0:
            col = 0
        if col > len(line):
            col = len(line)
        try:
            # Сохраняем состояние для undo
            self._save_state_for_undo()
            line.insert(col, ord(char))
            self.modified = True
            return True
        except Exception:
            return False
    
    def delete_char(self, row, col):
        """Удалить символ после курсора (позиция col)"""
        if row < 0 or row >= len(self.lines):
            return False
        line = self.lines[row]
        if col < 0 or col >= len(line):
            return False
        try:
            # Сохраняем состояние для undo
            self._save_state_for_undo()
            line.erase(col, 1)
            self.modified = True
            return True
        except Exception:
            return False
    
    def delete_line(self, row):
        """Удалить строку"""
        if 0 <= row < len(self.lines):
            # Сохраняем состояние для undo
            self._save_state_for_undo()
            del self.lines[row]
            if len(self.lines) == 0:
                self.lines.append(mystring_cpp.MyString())
            self.modified = True
            return True
        return False
    
    def split_line(self, row, col):
        """Разделить строку на две в позиции col"""
        if row < 0 or row >= len(self.lines):
            return False
        line = self.lines[row]
        if col < 0:
            col = 0
        if col > len(line):
            col = len(line)
        
        # Сохраняем состояние для undo
        self._save_state_for_undo()
        
        # Создаём новую строку из части после col
        if col < len(line):
            line_text = self.get_line_text(row)
            new_line = mystring_cpp.MyString(line_text[col:])
        else:
            new_line = mystring_cpp.MyString()
        
        # Обрезаем текущую строку до col
        if col < len(line):
            line.erase(col, len(line) - col)
        
        self.lines.insert(row + 1, new_line)
        self.modified = True
        return True
    
    def join_line(self, row):
        """Объединить строку row со следующей"""
        if row < 0 or row >= len(self.lines) - 1:
            return False
        current = self.lines[row]
        next_line = self.lines[row + 1]
        
        # Добавляем содержимое следующей строки к текущей
        next_line_text = self.get_line_text(row + 1)
        current.append(next_line_text)
        
        del self.lines[row + 1]
        self.modified = True
        return True
    
    def replace_char(self, row, col, char):
        """Заменить символ в позиции (row, col)"""
        if row < 0 or row >= len(self.lines):
            return False
        line = self.lines[row]
        if col < 0 or col >= len(line):
            return False
        try:
            line.erase(col, 1)
            line.insert(col, ord(char))
            self.modified = True
            return True
        except Exception:
            return False
    
    def clear_line(self, row):
        """Очистить строку"""
        if 0 <= row < len(self.lines):
            self.lines[row].clear()
            self.modified = True
            return True
        return False
    
    def get_line_text(self, row):
        """Получить текст строки как строку Python"""
        if 0 <= row < len(self.lines):
            line = self.lines[row]
            if hasattr(line, 'c_str'):
                return line.c_str()
            return str(line)
        return ""
    
    def find_text(self, text, start_row, start_col, forward=True):
        """Найти текст в документе"""
        if forward:
            # Поиск вперёд
            for row in range(start_row, len(self.lines)):
                line_text = self.get_line_text(row)
                start = start_col if row == start_row else 0
                pos = line_text.find(text, start)
                if pos != -1:
                    return row, pos
        else:
            # Поиск назад
            for row in range(start_row, -1, -1):
                line_text = self.get_line_text(row)
                end = start_col if row == start_row else len(line_text)
                pos = line_text.rfind(text, 0, end)
                if pos != -1:
                    return row, pos
        return None, None
    
    def copy_line(self, row):
        """Копировать строку"""
        if 0 <= row < len(self.lines):
            line_text = self.get_line_text(row)
            return mystring_cpp.MyString(line_text)
        return None
    
    def copy_word(self, row, col):
        """Копировать слово под курсором"""
        if row < 0 or row >= len(self.lines):
            return None
        line_text = self.get_line_text(row)
        if col < 0 or col >= len(line_text):
            return None
        
        # Находим начало слова
        start = col
        while start > 0 and line_text[start - 1] not in ' \t\n':
            start -= 1
        
        # Находим конец слова
        end = col
        while end < len(line_text) and line_text[end] not in ' \t\n':
            end += 1
        
        # Если курсор на пробеле, ищем следующее слово
        if col < len(line_text) and line_text[col] in ' \t':
            while end < len(line_text) and line_text[end] in ' \t':
                end += 1
            start = end
            while end < len(line_text) and line_text[end] not in ' \t\n':
                end += 1
        
        word = line_text[start:end]
        if word:
            return mystring_cpp.MyString(word + ' ')
        return None
    
    def delete_word(self, row, col):
        """Удалить слово под курсором"""
        if row < 0 or row >= len(self.lines):
            return False
        line = self.lines[row]
        line_text = self.get_line_text(row)
        if col < 0 or col >= len(line_text):
            return False
        
        # Сохраняем состояние для undo
        self._save_state_for_undo()
        
        # Находим начало слова
        start = col
        while start > 0 and line_text[start - 1] not in ' \t\n':
            start -= 1
        
        # Находим конец слова
        end = col
        while end < len(line_text) and line_text[end] not in ' \t\n':
            end += 1
        
        # Если курсор на пробеле, ищем следующее слово
        if col < len(line_text) and line_text[col] in ' \t':
            while end < len(line_text) and line_text[end] in ' \t':
                end += 1
            start = end
            while end < len(line_text) and line_text[end] not in ' \t\n':
                end += 1
        
        # Удаляем пробел после слова, если есть
        if end < len(line_text) and line_text[end] == ' ':
            end += 1
        
        if start < end:
            line.erase(start, end - start)
            self.modified = True
            return True
        return False
    
    def paste(self, row, col, text):
        """Вставить текст в позицию (row, col)"""
        if row < 0 or row >= len(self.lines):
            return False
        line = self.lines[row]
        if col < 0:
            col = 0
        if col > len(line):
            col = len(line)
        
        if not text:
            return False
        
        try:
            # Сохраняем состояние для undo
            self._save_state_for_undo()
            
            # Вставляем строку напрямую (MyString.insert принимает строку через Python-обёртку)
            line.insert(col, text)
            self.modified = True
            return True
        except Exception:
            return False
    
    def is_modified(self):
        """Проверить, был ли файл изменён"""
        return self.modified
    
    def _save_state_for_undo(self):
        """Сохранить текущее состояние для отмены"""
        # Сохраняем копию всех строк
        state = []
        for line in self.lines:
            line_text = line.c_str() if hasattr(line, 'c_str') else str(line)
            state.append(mystring_cpp.MyString(line_text))
        self.undo_stack.append(state)
        # Ограничиваем размер стека
        if len(self.undo_stack) > 50:
            self.undo_stack.pop(0)
    
    def undo(self):
        """Отменить последнее изменение"""
        if not self.undo_stack:
            return False
        
        # Восстанавливаем предыдущее состояние
        previous_state = self.undo_stack.pop()
        self.lines = previous_state
        self.modified = True
        return True
    
    def save_line_snapshot(self, row):
        """Сохранить снимок строки для отмены изменений в строке"""
        if 0 <= row < len(self.lines):
            line = self.lines[row]
            line_text = line.c_str() if hasattr(line, 'c_str') else str(line)
            self.line_snapshots[row] = mystring_cpp.MyString(line_text)
    
    def restore_line_snapshot(self, row):
        """Восстановить снимок строки"""
        if row in self.line_snapshots:
            if 0 <= row < len(self.lines):
                self.lines[row] = self.line_snapshots[row]
                self.modified = True
                return True
        return False


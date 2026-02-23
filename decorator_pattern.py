"""
Шаблон проектирования "Декоратор" для подсветки синтаксиса
"""
from abc import ABC, abstractmethod
from typing import Tuple, List
import sys
import os
import platform
import re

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
        # Если не удалось импортировать, используем заглушку
        class curses:
            A_NORMAL = 0
            A_BOLD = 1
            COLOR_CYAN = 6
            COLOR_BLACK = 0
            @staticmethod
            def color_pair(n):
                return 0
else:
    import curses


class TextRenderer(ABC):
    """Абстрактный базовый класс для рендерера текста"""
    
    @abstractmethod
    def render(self, text: str, row: int, col: int) -> Tuple[str, int]:
        """Отрендерить текст. Возвращает (текст, атрибут)"""
        pass


class PlainTextRenderer(TextRenderer):
    """Базовый рендерер для обычного текста"""
    
    def render(self, text: str, row: int, col: int) -> Tuple[str, int]:
        """Отрендерить обычный текст"""
        return text, curses.A_NORMAL


class SyntaxHighlighterDecorator(TextRenderer):
    """Декоратор для подсветки синтаксиса"""
    
    def __init__(self, renderer: TextRenderer):
        self._renderer = renderer
        self.enabled = False
        
        # Ключевые слова Python
        self.keywords = {
            'def', 'class', 'import', 'from', 'if', 'else', 'elif', 
            'for', 'while', 'return', 'try', 'except', 'finally', 
            'with', 'as', 'pass', 'break', 'continue', 'yield',
            'True', 'False', 'None', 'and', 'or', 'not', 'in', 'is',
            'lambda', 'del', 'global', 'nonlocal', 'assert', 'raise'
        }
        
        # Регулярные выражения для разных типов токенов
        # Паттерн для строк: одинарные, двойные кавычки (тройные обрабатываются как обычные)
        self.string_pattern = re.compile(r'("""|"""|\'\'\'|\'\'\'|"|\')(?:(?=(\\?))\2.)*?\1')
        self.comment_pattern = re.compile(r'#.*$')
        self.number_pattern = re.compile(r'\b\d+\.?\d*\b')
        # Сортируем ключевые слова по длине (от длинных к коротким) для правильного сопоставления
        sorted_keywords = sorted(self.keywords, key=len, reverse=True)
        self.keyword_pattern = re.compile(r'\b(' + '|'.join(re.escape(kw) for kw in sorted_keywords) + r')\b')
        self.function_pattern = re.compile(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(')
    
    def render(self, text: str, row: int, col: int) -> Tuple[str, int]:
        """Отрендерить текст с подсветкой синтаксиса"""
        base_text, base_attr = self._renderer.render(text, row, col)
        
        if not self.enabled:
            return base_text, base_attr
        
        return self._apply_syntax_highlighting(base_text, base_attr)
    
    def _apply_syntax_highlighting(self, text: str, attr: int) -> Tuple[str, int]:
        """Применить подсветку синтаксиса с разными цветами"""
        if not text:
            return text, attr
        
        # Создаём список символов с атрибутами
        result_chars = list(text)
        result_attrs = [attr] * len(text)
        
        # Находим все токены и их позиции
        tokens = []
        
        # 1. Сначала находим строки (чтобы не подсвечивать их содержимое)
        for match in self.string_pattern.finditer(text):
            start, end = match.span()
            tokens.append(('string', start, end))
        
        # 2. Находим комментарии (после строк, чтобы не подсвечивать комментарии в строках)
        for match in self.comment_pattern.finditer(text):
            start, end = match.span()
            # Проверяем, что комментарий не внутри строки
            in_string = False
            for str_start, str_end in [(t[1], t[2]) for t in tokens if t[0] == 'string']:
                if str_start <= start < str_end:
                    in_string = True
                    break
            if not in_string:
                tokens.append(('comment', start, end))
        
        # 3. Находим числа (только вне строк и комментариев)
        for match in self.number_pattern.finditer(text):
            start, end = match.span()
            if not self._is_in_special_region(start, tokens):
                tokens.append(('number', start, end))
        
        # 4. Находим ключевые слова (только вне строк, комментариев и чисел)
        for match in self.keyword_pattern.finditer(text):
            start, end = match.span()
            if not self._is_in_special_region(start, tokens):
                tokens.append(('keyword', start, end))
        
        # 5. Находим имена функций (только вне строк, комментариев, чисел и ключевых слов)
        for match in self.function_pattern.finditer(text):
            start, end = match.span(1)  # Только имя функции, без скобки
            if not self._is_in_special_region(start, tokens):
                tokens.append(('function', start, end))
        
        # Применяем цвета к токенам
        for token_type, start, end in tokens:
            color_pair = self._get_color_for_token(token_type)
            if color_pair:
                for i in range(start, min(end, len(result_attrs))):
                    try:
                        result_attrs[i] = color_pair
                    except:
                        pass
        
        # Возвращаем текст и атрибут (используем первый атрибут, так как curses не поддерживает разные атрибуты в одной строке)
        # В реальности curses не поддерживает разные цвета в одной строке через addstr,
        # поэтому мы возвращаем основной атрибут, а подсветка будет применяться построчно
        # Для более сложной подсветки нужно использовать addstr для каждого токена отдельно
        
        # Находим основной атрибут (приоритет: keyword > function > string > number > comment > normal)
        main_attr = attr
        for token_type, start, end in sorted(tokens, key=lambda x: self._get_priority(x[0])):
            if 0 <= start < len(text):
                color_pair = self._get_color_for_token(token_type)
                if color_pair:
                    main_attr = color_pair
                    break
        
        return text, main_attr
    
    def _is_in_special_region(self, pos: int, tokens: List[Tuple]) -> bool:
        """Проверить, находится ли позиция внутри строки, комментария или другого токена"""
        for token_type, start, end in tokens:
            if start <= pos < end:
                return True
        return False
    
    def _get_color_for_token(self, token_type: str):
        """Получить цветовой атрибут для типа токена"""
        try:
            if token_type == 'keyword':
                return curses.color_pair(1) | curses.A_BOLD
            elif token_type == 'string':
                return curses.color_pair(2) | curses.A_NORMAL
            elif token_type == 'number':
                return curses.color_pair(3) | curses.A_NORMAL
            elif token_type == 'comment':
                return curses.color_pair(4) | curses.A_DIM
            elif token_type == 'function':
                return curses.color_pair(5) | curses.A_NORMAL
        except curses.error:
            return None
        return None
    
    def _get_priority(self, token_type: str) -> int:
        """Получить приоритет токена для определения основного цвета"""
        priorities = {
            'keyword': 1,
            'function': 2,
            'string': 3,
            'number': 4,
            'comment': 5
        }
        return priorities.get(token_type, 99)
    
    def _get_tokens_for_line(self, text: str, row: int, col: int) -> List[Tuple]:
        """Получить список токенов для строки (для построчной отрисовки)"""
        if not text:
            return []
        
        tokens = []
        
        # 1. Сначала находим строки
        for match in self.string_pattern.finditer(text):
            start, end = match.span()
            tokens.append(('string', start, end))
        
        # 2. Находим комментарии
        for match in self.comment_pattern.finditer(text):
            start, end = match.span()
            in_string = False
            for str_start, str_end in [(t[1], t[2]) for t in tokens if t[0] == 'string']:
                if str_start <= start < str_end:
                    in_string = True
                    break
            if not in_string:
                tokens.append(('comment', start, end))
        
        # 3. Находим числа
        for match in self.number_pattern.finditer(text):
            start, end = match.span()
            if not self._is_in_special_region(start, tokens):
                tokens.append(('number', start, end))
        
        # 4. Находим ключевые слова
        for match in self.keyword_pattern.finditer(text):
            start, end = match.span()
            if not self._is_in_special_region(start, tokens):
                tokens.append(('keyword', start, end))
        
        # 5. Находим имена функций
        for match in self.function_pattern.finditer(text):
            start, end = match.span(1)
            if not self._is_in_special_region(start, tokens):
                tokens.append(('function', start, end))
        
        return sorted(tokens, key=lambda x: x[1])
    
    def enable(self):
        """Включить подсветку синтаксиса"""
        self.enabled = True
    
    def disable(self):
        """Выключить подсветку синтаксиса"""
        self.enabled = False


class NumberedLineRenderer(TextRenderer):
    """Декоратор для добавления номеров строк"""
    
    def __init__(self, renderer: TextRenderer, line_number: int):
        self._renderer = renderer
        self.line_number = line_number
    
    def render(self, text: str, row: int, col: int) -> Tuple[str, int]:
        """Отрендерить текст с номером строки"""
        base_text, base_attr = self._renderer.render(text, row, col)
        line_num_str = f"{self.line_number:4d} "
        return line_num_str + base_text, base_attr


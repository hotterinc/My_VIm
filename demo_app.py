"""
Демонстрационное TUI-приложение: простой калькулятор
Демонстрирует использование MVC-фреймворка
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
from mvc_framework import Model, View, Controller, MVCApplicationBuilder


class CalculatorModel(Model):
    """Модель калькулятора"""
    
    def __init__(self):
        self.value = 0.0
        self.display = "0"
        self.operator = None
        self.operand = None
        self.waiting_for_operand = False
    
    def input_digit(self, digit: str):
        """Ввод цифры"""
        if self.waiting_for_operand:
            self.display = digit
            self.waiting_for_operand = False
        else:
            if self.display == "0":
                self.display = digit
            else:
                self.display += digit
    
    def input_operator(self, op: str):
        """Ввод оператора"""
        if self.operator and not self.waiting_for_operand:
            self.calculate()
        
        self.operand = float(self.display)
        self.operator = op
        self.waiting_for_operand = True
    
    def calculate(self):
        """Выполнить вычисление"""
        if self.operator and self.operand is not None:
            current = float(self.display)
            
            if self.operator == '+':
                result = self.operand + current
            elif self.operator == '-':
                result = self.operand - current
            elif self.operator == '*':
                result = self.operand * current
            elif self.operator == '/':
                if current != 0:
                    result = self.operand / current
                else:
                    result = float('inf')
            else:
                result = current
            
            self.display = str(result)
            self.operator = None
            self.operand = None
            self.waiting_for_operand = True
    
    def clear(self):
        """Очистить"""
        self.display = "0"
        self.operator = None
        self.operand = None
        self.waiting_for_operand = False
    
    def get_state(self):
        """Получить состояние для отображения"""
        return {
            'display': self.display,
            'operator': self.operator
        }


class CalculatorView(View):
    """Представление калькулятора"""
    
    def update(self, model: Model, display: str = None, operator: str = None, **kwargs):
        """Обновить отображение"""
        self.adapter.clear()
        height, width = self.adapter.get_size()
        
        # Получаем данные из модели
        state = model.get_state()
        display = state.get('display', '0')
        operator = state.get('operator', None)
        
        # Центрируем отображение
        title = "Калькулятор"
        title_x = (width - len(title)) // 2
        
        display_text = f"  {display}  "
        display_x = (width - len(display_text)) // 2
        
        operator_text = f"Оператор: {operator}" if operator else "Оператор: нет"
        operator_x = (width - len(operator_text)) // 2
        
        help_text = "Цифры 0-9, + - * /, = (Enter), C (очистить), Q (выход)"
        help_x = (width - len(help_text)) // 2
        
        # Отображаем
        self.adapter.addstr(2, title_x, title, curses.A_BOLD)
        self.adapter.addstr(5, display_x, display_text, curses.A_REVERSE)
        self.adapter.addstr(7, operator_x, operator_text)
        self.adapter.addstr(height - 2, help_x, help_text, curses.A_DIM)
        
        self.adapter.refresh()


class CalculatorController(Controller):
    """Контроллер калькулятора"""
    
    def __init__(self, model: CalculatorModel, view: CalculatorView):
        super().__init__(model, view)
        self.model = model
        self.view = view
    
    def handle_key(self, key: str) -> bool:
        """Обработать нажатие клавиши"""
        if key == 'q' or key == 'Q':
            return False  # Выход
        
        if key == 'c' or key == 'C':
            self.model.clear()
            return True
        
        if key == '=' or key == '\n' or key == '\r':
            self.model.calculate()
            return True
        
        if key in ['+', '-', '*', '/']:
            self.model.input_operator(key)
            return True
        
        if key.isdigit():
            self.model.input_digit(key)
            return True
        
        return True
    
    def get_state(self):
        """Получить текущее состояние"""
        return self.model.get_state()


def key_to_string(key):
    """Преобразовать код клавиши в строку"""
    if isinstance(key, int):
        if key == 10 or key == 13:  # Enter
            return '\n'
        elif 32 <= key <= 126:  # Печатные символы
            return chr(key)
        else:
            return ''
    return str(key)


def main():
    """Главная функция демо-приложения"""
    # Используем MVC-фреймворк с паттерном "Строитель"
    builder = MVCApplicationBuilder()
    
    adapter = CursesAdapter()
    model = CalculatorModel()
    view = CalculatorView(adapter)
    controller = CalculatorController(model, view)
    
    app = (builder
           .set_adapter(adapter)
           .set_model(model)
           .set_view(view)
           .set_controller(controller)
           .set_key_to_string(key_to_string)
           .build())
    
    app.run(key_to_string)


if __name__ == "__main__":
    main()


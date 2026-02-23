"""
Шаблон проектирования "Команда" для обработки команд редактора
"""
from abc import ABC, abstractmethod
from typing import Optional


class Command(ABC):
    """Абстрактный базовый класс для команд"""
    
    @abstractmethod
    def execute(self) -> bool:
        """Выполнить команду. Возвращает True, если нужно продолжить работу"""
        pass
    
    @abstractmethod
    def undo(self):
        """Отменить выполнение команды"""
        pass


class ToggleLineNumbersCommand(Command):
    """Команда для включения/выключения нумерации строк"""
    
    def __init__(self, view):
        self.view = view
        self.previous_state = None
    
    def execute(self) -> bool:
        """Выполнить команду переключения нумерации строк"""
        self.previous_state = self.view.line_numbers
        self.view.set_line_numbers(not self.view.line_numbers)
        return True
    
    def undo(self):
        """Отменить команду"""
        if self.previous_state is not None:
            self.view.set_line_numbers(self.previous_state)


class SaveFileCommand(Command):
    """Команда для сохранения файла"""
    
    def __init__(self, model, filename: Optional[str] = None):
        self.model = model
        self.filename = filename
    
    def execute(self) -> bool:
        """Выполнить команду сохранения"""
        return self.model.save_file(self.filename)
    
    def undo(self):
        """Отмена сохранения не имеет смысла"""
        pass


class QuitCommand(Command):
    """Команда для выхода из редактора"""
    
    def __init__(self, model, force: bool = False):
        self.model = model
        self.force = force
    
    def execute(self) -> bool:
        """Выполнить команду выхода"""
        if self.force or not self.model.is_modified():
            return False  # Выход
        return True  # Не выходим, если файл изменён и не force
    
    def undo(self):
        """Отмена выхода не имеет смысла"""
        pass


class CommandInvoker:
    """Вызывающий объект для выполнения команд"""
    
    def __init__(self):
        self.history = []  # История выполненных команд
    
    def execute_command(self, command: Command) -> bool:
        """Выполнить команду и добавить в историю"""
        result = command.execute()
        self.history.append(command)
        return result
    
    def undo_last(self):
        """Отменить последнюю команду"""
        if self.history:
            command = self.history.pop()
            command.undo()




"""
Шаблон проектирования "Одиночка" для хранения истории команд
"""
from typing import List, Optional


class CommandHistorySingleton:
    """Одиночка для хранения истории команд редактора"""
    
    _instance: Optional['CommandHistorySingleton'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CommandHistorySingleton, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.history: List[str] = []
        self.max_history_size = 100
    
    def add_command(self, command: str):
        """Добавить команду в историю"""
        if command.strip():  # Не добавляем пустые команды
            self.history.append(command)
            # Ограничиваем размер истории
            if len(self.history) > self.max_history_size:
                self.history.pop(0)
    
    def get_history(self, limit: Optional[int] = None) -> List[str]:
        """Получить историю команд"""
        if limit is None:
            return self.history.copy()
        return self.history[-limit:] if limit > 0 else []
    
    def get_last(self, n: int = 1) -> List[str]:
        """Получить последние n команд"""
        return self.history[-n:] if n > 0 else []
    
    def clear(self):
        """Очистить историю"""
        self.history.clear()
    
    def search(self, pattern: str) -> List[str]:
        """Найти команды, содержащие паттерн"""
        return [cmd for cmd in self.history if pattern.lower() in cmd.lower()]




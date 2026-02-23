"""
MVC-фреймворк для разработки приложений с TUI-интерфейсом
Использует паттерн "Строитель" для создания приложений
"""
from abc import ABC, abstractmethod
from typing import Optional, Callable
from curses_adapter import CursesAdapter


class Model(ABC):
    """Абстрактный базовый класс для модели"""
    
    @abstractmethod
    def get_state(self):
        """Получить состояние модели для отображения"""
        pass


class View(ABC):
    """Абстрактный базовый класс для представления"""
    
    def __init__(self, adapter: CursesAdapter):
        self.adapter = adapter
    
    @abstractmethod
    def update(self, model: Model, *args, **kwargs):
        """Обновить отображение"""
        pass


class Controller(ABC):
    """Абстрактный базовый класс для контроллера"""
    
    def __init__(self, model: Model, view: View):
        self.model = model
        self.view = view
    
    @abstractmethod
    def handle_key(self, key: str) -> bool:
        """Обработать нажатие клавиши. Возвращает True, если нужно продолжить работу"""
        pass
    
    @abstractmethod
    def get_state(self):
        """Получить текущее состояние для отображения"""
        pass


class MVCApplication:
    """Класс приложения на базе MVC"""
    
    def __init__(self, model: Model, view: View, controller: Controller, adapter: CursesAdapter):
        self.model = model
        self.view = view
        self.controller = controller
        self.adapter = adapter
        self.running = True
    
    def run(self, key_to_string: Optional[Callable] = None):
        """Запустить приложение"""
        try:
            # Инициализация curses
            self.adapter.init()
            
            # Главный цикл
            while self.running:
                # Обновляем отображение
                state = self.controller.get_state()
                self.view.update(self.model, **state)
                
                # Получаем ввод
                key_code = self.adapter.getch()
                if key_to_string:
                    key = key_to_string(key_code)
                else:
                    key = str(key_code) if key_code != -1 else ''
                
                if key:
                    self.running = self.controller.handle_key(key)
        
        except KeyboardInterrupt:
            pass
        except Exception as e:
            self.adapter.deinit()
            print(f"Ошибка: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.adapter.deinit()
    
    def stop(self):
        """Остановить приложение"""
        self.running = False


class MVCApplicationBuilder:
    """Строитель для создания MVC-приложений (паттерн "Строитель")"""
    
    def __init__(self):
        self._adapter: Optional[CursesAdapter] = None
        self._model: Optional[Model] = None
        self._view: Optional[View] = None
        self._controller: Optional[Controller] = None
        self._key_to_string: Optional[Callable] = None
    
    def set_adapter(self, adapter: CursesAdapter) -> 'MVCApplicationBuilder':
        """Установить адаптер для работы с экраном"""
        self._adapter = adapter
        return self
    
    def set_model(self, model: Model) -> 'MVCApplicationBuilder':
        """Установить модель"""
        self._model = model
        return self
    
    def set_view(self, view: View) -> 'MVCApplicationBuilder':
        """Установить представление"""
        self._view = view
        return self
    
    def set_controller(self, controller: Controller) -> 'MVCApplicationBuilder':
        """Установить контроллер"""
        self._controller = controller
        return self
    
    def set_key_to_string(self, key_to_string: Callable) -> 'MVCApplicationBuilder':
        """Установить функцию преобразования клавиш"""
        self._key_to_string = key_to_string
        return self
    
    def build(self) -> MVCApplication:
        """Построить приложение"""
        if not self._adapter:
            self._adapter = CursesAdapter()
        
        if not self._model:
            raise ValueError("Модель не установлена")
        
        if not self._view:
            raise ValueError("Представление не установлено")
        
        if not self._controller:
            raise ValueError("Контроллер не установлен")
        
        # Устанавливаем связи между компонентами
        if not hasattr(self._view, 'adapter') or self._view.adapter is None:
            self._view.adapter = self._adapter
        
        if not hasattr(self._controller, 'model') or self._controller.model is None:
            self._controller.model = self._model
        
        if not hasattr(self._controller, 'view') or self._controller.view is None:
            self._controller.view = self._view
        
        return MVCApplication(
            model=self._model,
            view=self._view,
            controller=self._controller,
            adapter=self._adapter
        )


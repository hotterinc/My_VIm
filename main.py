"""
Главный файл VIM-подобного текстового редактора
"""
import sys
import os
import platform

# Добавляем путь к виртуальному окружению в sys.path, если он существует
# Это нужно для правильной работы windows-curses в виртуальном окружении
script_dir = os.path.dirname(os.path.abspath(__file__))
venv_site_packages = os.path.join(script_dir, '.venv', 'lib', 'site-packages')
if os.path.exists(venv_site_packages) and venv_site_packages not in sys.path:
    sys.path.insert(0, venv_site_packages)

# На Windows используем windows-curses вместо стандартного curses
# После добавления пути к виртуальному окружению windows-curses должен быть доступен
if platform.system() == 'Windows':
    try:
        import curses
    except (ImportError, ModuleNotFoundError) as e:
        print("Ошибка: требуется установить windows-curses для Windows")
        print("Установите: pip install windows-curses")
        print(f"Детали ошибки: {e}")
        sys.exit(1)
else:
    import curses

import mystring_cpp
from curses_adapter import CursesAdapter
from model import Model
from view import View
from controller import Controller


def key_to_string(key):
    """Преобразовать код клавиши в строку"""
    if isinstance(key, int):
        # Специальные клавиши
        if key == curses.KEY_RIGHT:
            return 'KEY_RIGHT'
        elif key == curses.KEY_LEFT:
            return 'KEY_LEFT'
        elif key == curses.KEY_UP:
            return 'KEY_UP'
        elif key == curses.KEY_DOWN:
            return 'KEY_DOWN'
        elif key == curses.KEY_PPAGE:
            return 'KEY_PPAGE'
        elif key == curses.KEY_NPAGE:
            return 'KEY_NPAGE'
        elif key == curses.KEY_BACKSPACE:
            return 'KEY_BACKSPACE'
        elif key == 27:  # ESC
            return '\x1b'
        elif key == 10 or key == 13:  # Enter
            return '\n'
        elif key == 127:  # Backspace
            return '\x7f'
        elif 32 <= key <= 126:  # Печатные символы
            return chr(key)
        else:
            return ''
    return str(key)


def main():
    """Главная функция"""
    # Получаем имя файла из аргументов командной строки
    filename = sys.argv[1] if len(sys.argv) > 1 else None
    
    # Инициализация компонентов
    adapter = CursesAdapter()
    model = Model()
    view = View(adapter)
    controller = Controller(model, view)
    
    try:
        # Инициализация curses
        adapter.init()
        
        # Загрузка файла
        if filename:
            model.load_file(filename)
        else:
            model.lines = [mystring_cpp.MyString()]
        
        # Инициализация курсора после загрузки файла
        if model.get_line_count() > 0:
            first_line = model.get_line(0)
            if first_line:
                controller.cursor_col = min(controller.cursor_col, len(first_line))
        controller.cursor_row = 0
        controller.cursor_col = 0
        
        # Главный цикл
        running = True
        while running:
            # Обновляем отображение
            state = controller.get_state()
            view.update(
                model,
                state['cursor_row'],
                state['cursor_col'],
                state['mode'],
                state['command_line'],
                state['search_text']
            )
            
            # Получаем ввод
            key_code = adapter.getch()
            key = key_to_string(key_code)
            
            # Обработка специальных последовательностей (например, 'gg', 'dd', 'yy', 'yw', 'diw', 'r')
            if controller.mode == Controller.MODE_NAVIGATION:
                if controller.last_command == 'r':
                    # Обработка замены символа после 'r'
                    if len(key) == 1 and 32 <= ord(key) <= 126:
                        line = controller.model.get_line(controller.cursor_row)
                        if line and controller.cursor_col < len(line):
                            controller.model.replace_char(controller.cursor_row, controller.cursor_col, key)
                        controller.last_command = None
                        continue
                elif key == 'g':
                    # Ждём следующую клавишу для 'gg'
                    next_key_code = adapter.getch()
                    next_key = key_to_string(next_key_code)
                    if next_key == 'g':
                        running = controller.handle_key('gg')
                    else:
                        # Если не 'gg', обрабатываем 'g' отдельно
                        running = controller.handle_key('g')
                        if next_key:
                            running = controller.handle_key(next_key) and running
                    continue
                elif key == 'd':
                    # Ждём следующую клавишу для 'dd' или 'diw'
                    next_key_code = adapter.getch()
                    next_key = key_to_string(next_key_code)
                    if next_key == 'd':
                        running = controller.handle_key('dd')
                    elif next_key == 'i':
                        # Проверяем 'w' для 'diw'
                        next_next_key_code = adapter.getch()
                        next_next_key = key_to_string(next_next_key_code)
                        if next_next_key == 'w':
                            running = controller.handle_key('diw')
                        else:
                            # Если не 'diw', обрабатываем 'd' и 'i' отдельно
                            running = controller.handle_key('d') and running
                            if next_next_key:
                                running = controller.handle_key(next_next_key) and running
                    else:
                        # Если не 'dd' или 'diw', обрабатываем 'd' отдельно
                        running = controller.handle_key('d')
                        if next_key:
                            running = controller.handle_key(next_key) and running
                    continue
                elif key == 'y':
                    # Ждём следующую клавишу для 'yy' или 'yw'
                    next_key_code = adapter.getch()
                    next_key = key_to_string(next_key_code)
                    if next_key == 'y':
                        running = controller.handle_key('yy')
                    elif next_key == 'w':
                        running = controller.handle_key('yw')
                    else:
                        # Если не 'yy' или 'yw', обрабатываем 'y' отдельно
                        running = controller.handle_key('y')
                        if next_key:
                            running = controller.handle_key(next_key) and running
                    continue
            
            if key:
                running = controller.handle_key(key)
    
    except KeyboardInterrupt:
        pass
    except Exception as e:
        adapter.deinit()
        print(f"Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        adapter.deinit()


if __name__ == "__main__":
    main()


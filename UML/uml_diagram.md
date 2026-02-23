# UML Диаграмма классов

## Описание архитектуры

Диаграмма классов отражает архитектуру текстового редактора с использованием паттерна MVC и дополнительных паттернов проектирования.

## Основные компоненты

### MVC Architecture

- **Model** - хранит данные документа (список строк MyString), управляет загрузкой/сохранением файлов
- **View** - отвечает за отображение через CursesAdapter, управляет прокруткой и отрисовкой
- **Controller** - обрабатывает команды пользователя, координирует работу Model и View

### Паттерны проектирования

1. **Adapter Pattern (CursesAdapter)** - адаптирует библиотеку curses для использования в проекте
2. **Command Pattern** - инкапсулирует команды редактора (ToggleLineNumbersCommand, SaveFileCommand, QuitCommand)
3. **Decorator Pattern** - добавляет подсветку синтаксиса к базовому рендереру текста
4. **Singleton Pattern** - обеспечивает единственный экземпляр истории команд

## Связи между классами

- Controller использует Model и View
- Controller использует CommandInvoker для выполнения команд
- Controller использует CommandHistorySingleton для хранения истории
- View использует CursesAdapter для отображения
- View использует SyntaxHighlighterDecorator для подсветки синтаксиса
- Model использует MyString для хранения строк текста
- CommandInvoker выполняет команды через интерфейс Command
- SyntaxHighlighterDecorator декорирует PlainTextRenderer

## Диаграмма в формате PlantUML

Диаграмма сохранена в файле `uml_diagram.puml` и может быть отображена с помощью PlantUML или онлайн-редакторов.


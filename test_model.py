"""
Unit-тесты для базового функционала Model
"""
import pytest
import mystring_cpp
from model import Model


class TestModel:
    """Тесты для класса Model"""
    
    def test_init(self):
        """Тест инициализации модели"""
        model = Model()
        assert model.get_line_count() == 0
        assert model.filename is None
        assert not model.is_modified()
    
    def test_load_file_new(self):
        """Тест загрузки нового файла"""
        model = Model()
        result = model.load_file("nonexistent.txt")
        assert result is True
        assert model.get_line_count() == 1
        assert model.filename == "nonexistent.txt"
    
    def test_load_file_existing(self, tmp_path):
        """Тест загрузки существующего файла"""
        test_file = tmp_path / "test.txt"
        test_file.write_text("line1\nline2\nline3", encoding='latin-1')
        
        model = Model()
        result = model.load_file(str(test_file))
        assert result is True
        assert model.get_line_count() == 3
        assert model.get_line_text(0) == "line1"
        assert model.get_line_text(1) == "line2"
        assert model.get_line_text(2) == "line3"
    
    def test_save_file(self, tmp_path):
        """Тест сохранения файла"""
        test_file = tmp_path / "test.txt"
        model = Model()
        model.lines = [
            mystring_cpp.MyString("line1"),
            mystring_cpp.MyString("line2"),
            mystring_cpp.MyString("line3")
        ]
        model.filename = str(test_file)
        
        result = model.save_file()
        assert result is True
        assert test_file.exists()
        content = test_file.read_text(encoding='latin-1')
        assert "line1" in content
        assert "line2" in content
        assert "line3" in content
    
    def test_insert_char(self):
        """Тест вставки символа"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello")]
        
        result = model.insert_char(0, 5, '!')
        assert result is True
        assert model.get_line_text(0) == "hello!"
        assert model.is_modified()
    
    def test_delete_char(self):
        """Тест удаления символа"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello")]
        
        result = model.delete_char(0, 4)
        assert result is True
        assert model.get_line_text(0) == "hell"
        assert model.is_modified()
    
    def test_delete_line(self):
        """Тест удаления строки"""
        model = Model()
        model.lines = [
            mystring_cpp.MyString("line1"),
            mystring_cpp.MyString("line2"),
            mystring_cpp.MyString("line3")
        ]
        
        result = model.delete_line(1)
        assert result is True
        assert model.get_line_count() == 2
        assert model.get_line_text(0) == "line1"
        assert model.get_line_text(1) == "line3"
    
    def test_split_line(self):
        """Тест разделения строки"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello world")]
        
        result = model.split_line(0, 5)
        assert result is True
        assert model.get_line_count() == 2
        assert model.get_line_text(0) == "hello"
        assert model.get_line_text(1) == " world"
    
    def test_join_line(self):
        """Тест объединения строк"""
        model = Model()
        model.lines = [
            mystring_cpp.MyString("hello"),
            mystring_cpp.MyString("world")
        ]
        
        result = model.join_line(0)
        assert result is True
        assert model.get_line_count() == 1
        assert model.get_line_text(0) == "helloworld"
    
    def test_replace_char(self):
        """Тест замены символа"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello")]
        
        result = model.replace_char(0, 0, 'H')
        assert result is True
        assert model.get_line_text(0) == "Hello"
    
    def test_clear_line(self):
        """Тест очистки строки"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello")]
        
        result = model.clear_line(0)
        assert result is True
        assert model.get_line_text(0) == ""
    
    def test_find_text_forward(self):
        """Тест поиска текста вперёд"""
        model = Model()
        model.lines = [
            mystring_cpp.MyString("hello world"),
            mystring_cpp.MyString("test hello")
        ]
        
        row, col = model.find_text("hello", 0, 0, forward=True)
        assert row == 0
        assert col == 0
        
        row, col = model.find_text("hello", 0, 1, forward=True)
        assert row == 1
        assert col == 5
    
    def test_find_text_backward(self):
        """Тест поиска текста назад"""
        model = Model()
        model.lines = [
            mystring_cpp.MyString("hello world"),
            mystring_cpp.MyString("test hello")
        ]
        
        row, col = model.find_text("hello", 1, 10, forward=False)
        assert row == 1
        assert col == 5
        
        row, col = model.find_text("hello", 1, 4, forward=False)
        assert row == 0
        assert col == 0
    
    def test_copy_line(self):
        """Тест копирования строки"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello")]
        
        copied = model.copy_line(0)
        assert copied is not None
        assert copied.c_str() == "hello"
    
    def test_copy_word(self):
        """Тест копирования слова"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello world")]
        
        copied = model.copy_word(0, 0)
        assert copied is not None
        assert "hello" in copied.c_str()
    
    def test_delete_word(self):
        """Тест удаления слова"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello world test")]
        
        result = model.delete_word(0, 0)
        assert result is True
        assert model.get_line_text(0) == "world test"
    
    def test_paste(self):
        """Тест вставки текста"""
        model = Model()
        model.lines = [mystring_cpp.MyString("hello")]
        
        result = model.paste(0, 5, " world")
        assert result is True
        assert model.get_line_text(0) == "hello world"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])



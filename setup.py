"""
Setup script for building mystring_cpp module
"""
from setuptools import setup, Extension
import sys
import os

# Читаем путь к MyString.h из файла
try:
    with open('mystring_h_path.txt', 'r') as f:
        mystring_h_path = f.read().strip()
except:
    mystring_h_path = '.'

# Определяем флаги компиляции в зависимости от платформы
if sys.platform == 'win32':
    compile_args = ['/std:c++17']
else:
    compile_args = ['-std=c++17']

ext_modules = [
    Extension(
        'mystring_cpp',
        sources=['MyString_wrapper.cpp', 'MyString.cpp'],
        include_dirs=[mystring_h_path, '.'],
        language='c++',
        extra_compile_args=compile_args,
    ),
]

setup(
    name='mystring_cpp',
    version='1.0.0',
    ext_modules=ext_modules,
    zip_safe=False,
)


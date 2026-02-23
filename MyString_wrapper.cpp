// Минимальная Python-обёртка для класса MyString на чистом CPython API.
// Модуль: mystring_cpp
// Тип:    MyString
//
// Доступно в Python:
//   >>> import mystring_cpp as m
//   >>> s = m.MyString("hello")
//   >>> s.append(" world")
//   >>> print(s)       # 'hello world'
//   >>> len(s)         # 11
//   >>> s.find("wor")  # 6
//   >>> s.clear()

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <cstddef>
#include <cstring>
#include "MyString.h"

typedef struct {
    PyObject_HEAD
    MyString* ptr;
} PyMyString;

static void PyMyString_dealloc(PyMyString* self) {
    delete self->ptr;
    Py_TYPE(self)->tp_free((PyObject*)self);
}

static int PyMyString_init(PyMyString* self, PyObject* args, PyObject* kwargs) {
    const char* init_str = nullptr;
    static const char* kwlist[] = {"s", nullptr};
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "|z", (char**)kwlist, &init_str)) {
        return -1;
    }
    try {
        if (self->ptr) { delete self->ptr; self->ptr=nullptr; }
        if (init_str) self->ptr = new MyString(init_str);
        else          self->ptr = new MyString();
    } catch (const std::exception& e) {
        PyErr_SetString(PyExc_RuntimeError, e.what());
        return -1;
    }
    return 0;
}

static PyObject* PyMyString_str(PyMyString* self) {
    return PyUnicode_FromString(self->ptr->c_str());
}
static Py_ssize_t PyMyString_len(PyMyString* self) {
    return (Py_ssize_t)self->ptr->size();
}

static PyObject* PyMyString_getitem(PyMyString* self, Py_ssize_t i) {
    if (i < 0 || (size_t)i >= self->ptr->size()) {
        PyErr_SetString(PyExc_IndexError, "index out of range");
        return nullptr;
    }
    char ch = (*self->ptr)[(MyString::size_type)i];
    return PyUnicode_FromStringAndSize(&ch, 1);
}

static PyObject* PyMyString_c_str(PyMyString* self, PyObject* /*noargs*/) {
    return PyUnicode_FromString(self->ptr->c_str());
}

static PyObject* PyMyString_append(PyMyString* self, PyObject* arg) {
    if (!PyUnicode_Check(arg)) {
        PyErr_SetString(PyExc_TypeError, "append expects str");
        return nullptr;
    }
    Py_ssize_t n;
    const char* s = PyUnicode_AsUTF8AndSize(arg, &n);
    if (!s) return nullptr;
    try {
        self->ptr->append(std::string(s, (size_t)n));
    } catch (const std::exception& e) {
        PyErr_SetString(PyExc_RuntimeError, e.what());
        return nullptr;
    }
    Py_RETURN_NONE;
}

static PyObject* PyMyString_clear(PyMyString* self, PyObject* /*noargs*/) {
    self->ptr->clear();
    Py_RETURN_NONE;
}

static PyObject* PyMyString_find(PyMyString* self, PyObject* args) {
    const char* needle = nullptr;
    int start = 0;
    if (!PyArg_ParseTuple(args, "s|i", &needle, &start)) return nullptr;
    int idx = self->ptr->find(needle, start);
    return PyLong_FromLong(idx);
}

static PyObject* PyMyString_insert(PyMyString* self, PyObject* args) {
    int index;
    PyObject* what;
    if (!PyArg_ParseTuple(args, "iO", &index, &what)) return nullptr;
    if (PyUnicode_Check(what)) {
        Py_ssize_t n;
        const char* s = PyUnicode_AsUTF8AndSize(what, &n);
        if (!s) return nullptr;
        try {
            self->ptr->insert((MyString::size_type)index, std::string(s, (size_t)n));
        } catch (const std::exception& e) {
            PyErr_SetString(PyExc_IndexError, e.what());
            return nullptr;
        }
        Py_RETURN_NONE;
    } else if (PyLong_Check(what)) {
        long l = PyLong_AsLong(what);
        if (PyErr_Occurred()) return nullptr;
        try {
            self->ptr->insert((MyString::size_type)index, 1, (char)l);
        } catch (const std::exception& e) {
            PyErr_SetString(PyExc_IndexError, e.what());
            return nullptr;
        }
        Py_RETURN_NONE;
    } else {
        PyErr_SetString(PyExc_TypeError, "second arg must be str or int (char)");
        return nullptr;
    }
}

static PyObject* PyMyString_erase(PyMyString* self, PyObject* args) {
    int index, count;
    if (!PyArg_ParseTuple(args, "ii", &index, &count)) return nullptr;
    try {
        self->ptr->erase((MyString::size_type)index, count);
    } catch (const std::exception& e) {
        PyErr_SetString(PyExc_IndexError, e.what());
        return nullptr;
    }
    Py_RETURN_NONE;
}

static PyMethodDef PyMyString_methods[] = {
    {"append", (PyCFunction)PyMyString_append, METH_O, "append(str)"},
    {"clear",  (PyCFunction)PyMyString_clear,  METH_NOARGS, "clear()"},
    {"find",   (PyCFunction)PyMyString_find,   METH_VARARGS, "find(substr, start=0) -> int"},
    {"insert", (PyCFunction)PyMyString_insert, METH_VARARGS, "insert(index, str_or_ord)"},
    {"erase",  (PyCFunction)PyMyString_erase,  METH_VARARGS, "erase(index, count)"},
    {"c_str",  (PyCFunction)PyMyString_c_str,  METH_NOARGS, "c_str() -> str"},
    {nullptr, nullptr, 0, nullptr}
};

static PySequenceMethods PyMyString_seq;

static PyTypeObject PyMyStringType;

static PyMethodDef module_methods[] = {
    {nullptr, nullptr, 0, nullptr}
};

static struct PyModuleDef moduledef = {
    PyModuleDef_HEAD_INIT,
    "mystring_cpp",
    "MyString CPython binding",
    -1,
    module_methods
};

PyMODINIT_FUNC PyInit_mystring_cpp(void) {
    // Инициализация PySequenceMethods
    memset(&PyMyString_seq, 0, sizeof(PyMyString_seq));
    PyMyString_seq.sq_length = (lenfunc)PyMyString_len;
    PyMyString_seq.sq_item = (ssizeargfunc)PyMyString_getitem;
    
    // Инициализация PyTypeObject
    PyMyStringType = {
        PyVarObject_HEAD_INIT(nullptr, 0)
        "mystring_cpp.MyString",        // tp_name
        sizeof(PyMyString),              // tp_basicsize
        0,                               // tp_itemsize
        (destructor)PyMyString_dealloc,  // tp_dealloc
        0,                               // tp_vectorcall_offset
        nullptr,                         // tp_getattr
        nullptr,                         // tp_setattr
        nullptr,                         // tp_as_async
        (reprfunc)PyMyString_str,        // tp_repr
        nullptr,                         // tp_as_number
        &PyMyString_seq,                 // tp_as_sequence
        nullptr,                         // tp_as_mapping
        nullptr,                         // tp_hash
        nullptr,                         // tp_call
        (reprfunc)PyMyString_str,        // tp_str
        nullptr,                         // tp_getattro
        nullptr,                         // tp_setattro
        nullptr,                         // tp_as_buffer
        Py_TPFLAGS_DEFAULT,             // tp_flags
        "MyString C++ wrapper",         // tp_doc
        nullptr,                         // tp_traverse
        nullptr,                         // tp_clear
        nullptr,                         // tp_richcompare
        0,                               // tp_weaklistoffset
        nullptr,                         // tp_iter
        nullptr,                         // tp_iternext
        PyMyString_methods,              // tp_methods
        nullptr,                         // tp_members
        nullptr,                         // tp_getset
        nullptr,                         // tp_base
        nullptr,                         // tp_dict
        nullptr,                         // tp_descr_get
        nullptr,                         // tp_descr_set
        0,                               // tp_dictoffset
        (initproc)PyMyString_init,       // tp_init
        nullptr,                         // tp_alloc
        PyType_GenericNew,               // tp_new
        nullptr,                         // tp_free
        nullptr,                         // tp_is_gc
        nullptr,                         // tp_bases
        nullptr,                         // tp_mro
        nullptr,                         // tp_cache
        nullptr,                         // tp_subclasses
        nullptr,                         // tp_weaklist
        nullptr,                         // tp_del
        0,                               // tp_version_tag
        nullptr,                         // tp_finalize
        nullptr                          // tp_vectorcall
    };
    
    if (PyType_Ready(&PyMyStringType) < 0) return nullptr;
    PyObject* m = PyModule_Create(&moduledef);
    if (!m) return nullptr;
    Py_INCREF(&PyMyStringType);
    PyModule_AddObject(m, "MyString", (PyObject*)&PyMyStringType);
    return m;
}


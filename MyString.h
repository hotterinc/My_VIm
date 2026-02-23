#pragma once
#include <cstddef>
#include <cstring>
#include <string>
#include <stdexcept>
#include <iostream>

class MyString {
public:
    using size_type = std::size_t;

private:
    char*     data_;
    size_type size_;
    size_type capacity_; // вместимость БЕЗ учёта завершающего '\0'

    static size_type cstrlen(const char* s) { return s ? std::strlen(s) : 0; }

    // Геометрический рост: 1,2,4,8,... пока не покроем need
    void ensure_capacity(size_type need) {
        if (need <= capacity_) return;
        size_type newcap = capacity_ ? capacity_ : 1;
        while (newcap < need) newcap <<= 1;
        char* nd = new char[newcap + 1];
        if (size_) std::memcpy(nd, data_, size_);
        nd[size_] = '\0';
        delete[] data_;
        data_ = nd;
        capacity_ = newcap;
    }

    static const char* as_cstr(const char* s) { return s ? s : ""; }
    static const char* as_cstr(const std::string& s) { return s.c_str(); }
    static const char* as_cstr(const MyString& s) { return s.c_str(); }

    template <typename Source>
    static size_type src_len(const Source& s) { return cstrlen(as_cstr(s)); }

    void check_index_insert(size_type index) const {
        if (index > size_) throw std::out_of_range("insert index out of range");
    }
    void check_index_access(size_type index) const {
        if (index >= size_) throw std::out_of_range("index out of range");
    }

public:
    // 1) default
    MyString(): data_(new char[1]), size_(0), capacity_(0) { data_[0] = '\0'; }

    // 2) from C-string  (capacity == size+1)
    MyString(const char* s): data_(nullptr), size_(0), capacity_(0) {
        size_type n = cstrlen(s);
        data_ = new char[n + 1 + 1]; // +1 под '\0', +1 чтобы capacity == n+1
        capacity_ = n + 1;
        size_ = n;
        if (n) std::memcpy(data_, s, n);
        data_[size_] = '\0';
    }

    // 3) from std::string
    MyString(const std::string& s): MyString(s.c_str()) {}

    // 4) copy ctor
    MyString(const MyString& s): data_(nullptr), size_(0), capacity_(0) {
        size_type n = s.size_;
        data_ = new char[n + 1 + 1];
        capacity_ = n + 1;
        size_ = n;
        if (n) std::memcpy(data_, s.data_, n);
        data_[size_] = '\0';
    }

    // 5) single char
    MyString(char ch): data_(new char[2 + 1]), size_(1), capacity_(2) {
        data_[0] = ch; data_[1] = '\0';
    }

    // 6) (SOURCE_STR, count) — копируем min(count, strlen) и ставим capacity = size+1
    MyString(const char* s, int count): data_(nullptr), size_(0), capacity_(0) {
        if (count < 0) throw std::out_of_range("count < 0");
        size_type real = cstrlen(s);
        size_type n = (size_type)count;
        if (n > real) n = real;
        data_ = new char[n + 1 + 1];
        capacity_ = n + 1;
        size_ = n;
        if (n) std::memcpy(data_, as_cstr(s), n);
        data_[size_] = '\0';
    }
    MyString(const std::string& s, int count): MyString(s.c_str(), count) {}
    MyString(const MyString& s, int count): MyString(s.c_str(), count) {}

    // 7) (count, ch) — capacity = count+1
    MyString(int count, char ch): data_(nullptr), size_(0), capacity_(0) {
        if (count < 0) throw std::out_of_range("count < 0");
        size_type n = (size_type)count;
        data_ = new char[n + 1 + 1];
        capacity_ = n + 1;
        size_ = n;
        for (size_type i = 0; i < n; ++i) data_[i] = ch;
        data_[size_] = '\0';
    }

    ~MyString() { delete[] data_; }

    void clear() noexcept { size_ = 0; data_[0] = '\0'; }

    // shrink_to_fit: capacity = size + 1 (см. тест capacity == 14 при size==13)
    void shrink_to_fit() {
        size_type need = size_ + 1;
        if (capacity_ == need) return;
        char* nd = new char[need + 1];
        if (size_) std::memcpy(nd, data_, size_);
        nd[size_] = '\0';
        delete[] data_;
        data_ = nd;
        capacity_ = need;
    }

    // assign
    MyString& operator=(const char* s) {
        size_type n = cstrlen(s);
        ensure_capacity(n);
        if (n) std::memcpy(data_, s, n);
        size_ = n; data_[size_] = '\0';
        return *this;
    }
    MyString& operator=(const std::string& s) { return (*this = s.c_str()); }
    MyString& operator=(const MyString& s)    { return (*this = s.c_str()); }
    MyString& operator=(char ch) {
        ensure_capacity(1);
        data_[0] = ch; size_ = 1; data_[1] = '\0';
        return *this;
    }

    // getters
    const char* c_str() const noexcept { return data_; }
    size_type size() const noexcept { return size_; }
    size_type capacity() const noexcept { return capacity_; }
    bool empty() const noexcept { return size_ == 0; }

    // insert(index, count, ch)
    void insert(size_type index, int count, char ch) {
        if (count < 0) throw std::out_of_range("count < 0");
        check_index_insert(index);
        size_type n = (size_type)count;
        ensure_capacity(size_ + n);
        std::memmove(data_ + index + n, data_ + index, size_ - index);
        for (size_type i = 0; i < n; ++i) data_[index + i] = ch;
        size_ += n; data_[size_] = '\0';
    }

    // insert(index, Source) — self-safe
    template <typename Source>
    void insert(size_type index, const Source& s) {
        check_index_insert(index);
        const char* src = as_cstr(s);
        size_type n = src_len(s);
        std::string tmp;
        if (src >= data_ && src <= data_ + size_) { tmp.assign(src, n); src = tmp.c_str(); }
        ensure_capacity(size_ + n);
        std::memmove(data_ + index + n, data_ + index, size_ - index);
        if (n) std::memcpy(data_ + index, src, n);
        size_ += n; data_[size_] = '\0';
    }

    // insert(index, Source, count) — min(count, len)
    template <typename Source>
    void insert(size_type index, const Source& s, int count) {
        if (count < 0) throw std::out_of_range("count < 0");
        check_index_insert(index);
        const char* full = as_cstr(s);
        size_type slen = src_len(s);
        size_type n = (size_type)count;
        if (n > slen) n = slen;
        std::string tmp; const char* src = full;
        if (src >= data_ && src <= data_ + size_) { tmp.assign(full, n); src = tmp.c_str(); }
        ensure_capacity(size_ + n);
        std::memmove(data_ + index + n, data_ + index, size_ - index);
        if (n) std::memcpy(data_ + index, src, n);
        size_ += n; data_[size_] = '\0';
    }

    // insert(index, Source, s_index, count)
    template <typename Source>
    void insert(size_type index, const Source& s, int s_index, int count) {
        if (s_index < 0 || count < 0) throw std::out_of_range("bad args");
        check_index_insert(index);
        const char* full = as_cstr(s);
        size_type slen = src_len(s);
        if ((size_type)s_index > slen) throw std::out_of_range("s_index oob");
        size_type n = (size_type)count;
        if ((size_type)s_index + n > slen) throw std::out_of_range("slice oob");
        const char* slice = full + s_index;
        std::string tmp;
        if (slice >= data_ && slice <= data_ + size_) { tmp.assign(slice, n); slice = tmp.c_str(); }
        ensure_capacity(size_ + n);
        std::memmove(data_ + index + n, data_ + index, size_ - index);
        if (n) std::memcpy(data_ + index, slice, n);
        size_ += n; data_[size_] = '\0';
    }

    // append
    void append(int count, char ch) {
        if (count < 0) throw std::out_of_range("count < 0");
        size_type n = (size_type)count;
        ensure_capacity(size_ + n);
        for (size_type i = 0; i < n; ++i) data_[size_ + i] = ch;
        size_ += n; data_[size_] = '\0';
    }

    template <typename Source>
    void append(const Source& s) {
        const char* full = as_cstr(s);
        size_type n = src_len(s);
        std::string tmp; const char* src = full;
        if (src >= data_ && src <= data_ + size_) { tmp.assign(full, n); src = tmp.c_str(); }
        ensure_capacity(size_ + n);
        if (n) std::memcpy(data_ + size_, src, n);
        size_ += n; data_[size_] = '\0';
    }

    template <typename Source>
    void append(const Source& s, int count) {
        if (count < 0) throw std::out_of_range("count < 0");
        const char* full = as_cstr(s);
        size_type slen = src_len(s);
        size_type n = (size_type)count;
        if (n > slen) n = slen;
        std::string tmp; const char* src = full;
        if (src >= data_ && src <= data_ + size_) { tmp.assign(full, n); src = tmp.c_str(); }
        ensure_capacity(size_ + n);
        if (n) std::memcpy(data_ + size_, src, n);
        size_ += n; data_[size_] = '\0';
    }

    template <typename Source>
    void append(const Source& s, int s_index, int count) {
        if (s_index < 0 || count < 0) throw std::out_of_range("bad args");
        const char* full = as_cstr(s);
        size_type slen = src_len(s);
        if ((size_type)s_index > slen) throw std::out_of_range("s_index oob");
        size_type n = (size_type)count;
        if ((size_type)s_index + n > slen) throw std::out_of_range("slice oob");
        const char* slice = full + s_index;
        std::string tmp;
        if (slice >= data_ && slice <= data_ + size_) { tmp.assign(slice, n); slice = tmp.c_str(); }
        ensure_capacity(size_ + n);
        if (n) std::memcpy(data_ + size_, slice, n);
        size_ += n; data_[size_] = '\0';
    }

    // erase — частично обрезаем, если count "выходит" за строку
    void erase(size_type index, int count) {
        if (count < 0) throw std::out_of_range("count < 0");
        if (index > size_) throw std::out_of_range("index oob");
        size_type n = (size_type)count;
        if (index + n > size_) n = size_ - index;
        std::memmove(data_ + index, data_ + index + n, size_ - (index + n));
        size_ -= n; data_[size_] = '\0';
    }

    // replace — НЕ бросаем, если срез выходит за конец; подрезаем count
    template <typename Source>
    void replace(size_type index, int count, const Source& s) {
        if (count < 0) throw std::out_of_range("count < 0");
        if (index > size_) throw std::out_of_range("index oob");
        size_type rem = (size_type)count;
        if (index + rem > size_) rem = size_ - index;
        erase(index, (int)rem);
        insert(index, s);
    }

    template <typename Source>
    void replace(size_type index, int count, const Source& s, int s_count) {
        if (s_count < 0) throw std::out_of_range("s_count < 0");
        if (count < 0) throw std::out_of_range("count < 0");
        if (index > size_) throw std::out_of_range("index oob");
        size_type rem = (size_type)count;
        if (index + rem > size_) rem = size_ - index;
        erase(index, (int)rem);
        insert(index, s, s_count);
    }

    template <typename Source>
    void replace(size_type index, int count, const Source& s, int s_index, int s_count) {
        if (s_index < 0 || s_count < 0) throw std::out_of_range("bad args");
        if (count < 0) throw std::out_of_range("count < 0");
        if (index > size_) throw std::out_of_range("index oob");
        size_type rem = (size_type)count;
        if (index + rem > size_) rem = size_ - index;
        erase(index, (int)rem);
        insert(index, s, s_index, s_count);
    }

    // substr
    MyString substr(size_type index) const {
        if (index > size_) throw std::out_of_range("index oob");
        MyString r;
        delete[] r.data_;
        r.data_ = new char[(size_ - index) + 1 + 1];
        r.capacity_ = (size_ - index) + 1;
        r.size_ = size_ - index;
        if (r.size_) std::memcpy(r.data_, data_ + index, r.size_);
        r.data_[r.size_] = '\0';
        return r;
    }
    MyString substr(size_type index, int count) const {
        if (count < 0) throw std::out_of_range("count < 0");
        if (index > size_) throw std::out_of_range("index oob");
        size_type n = (size_type)count;
        if (index + n > size_) n = size_ - index;
        MyString r;
        delete[] r.data_;
        r.data_ = new char[n + 1 + 1];
        r.capacity_ = n + 1;
        r.size_ = n;
        if (n) std::memcpy(r.data_, data_ + index, n);
        r.data_[n] = '\0';
        return r;
    }

    // +
    template <typename Source>
    MyString operator+(const Source& s) const {
        MyString r(*this);
        r.append(s);
        return r;
    }

    // +=
    template <typename Source>
    MyString& operator+=(const Source& s) {
        append(s);
        return *this;
    }

    // []
    char& operator[](size_type index) {
        check_index_access(index);
        return data_[index];
    }
    const char& operator[](size_type index) const {
        check_index_access(index);
        return data_[index];
    }

    // compare / relations
    int compare(const MyString& other) const noexcept {
        size_type n = (size_ < other.size_) ? size_ : other.size_;
        int c = std::memcmp(data_, other.data_, n);
        if (c != 0) return (c < 0) ? -1 : 1;
        if (size_ == other.size_) return 0;
        return (size_ < other.size_) ? -1 : 1;
    }
    bool operator==(const MyString& o) const noexcept { return compare(o) == 0; }
    bool operator!=(const MyString& o) const noexcept { return compare(o) != 0; }
    bool operator< (const MyString& o) const noexcept { return compare(o) <  0; }
    bool operator<=(const MyString& o) const noexcept { return compare(o) <= 0; }
    bool operator> (const MyString& o) const noexcept { return compare(o) >  0; }
    bool operator>=(const MyString& o) const noexcept { return compare(o) >= 0; }

    // find
    int find(const char* needle) const noexcept { return find(needle, 0); }
    int find(const std::string& needle) const noexcept { return find(needle.c_str(), 0); }
    int find(const MyString& needle) const noexcept { return find(needle.c_str(), 0); }
    int find(const char* needle, int start) const noexcept {
        if (!needle) return -1;
        if (start < 0) return -1;
        size_type pos = (size_type)start;
        size_type nlen = std::strlen(needle);
        if (nlen == 0) return (int)pos <= (int)size_ ? (int)pos : -1;
        if (nlen > size_ || pos > size_ - nlen) return -1;
        for (size_type i = pos; i + nlen <= size_; ++i) {
            if (std::memcmp(data_ + i, needle, nlen) == 0) return (int)i;
        }
        return -1;
    }
    int find(const std::string& needle, int start) const noexcept {
        return find(needle.c_str(), start);
    }
    int find(const MyString& needle, int start) const noexcept {
        return find(needle.c_str(), start);
    }

    friend std::ostream& operator<<(std::ostream& os, const MyString& s) {
        return os << s.c_str();
    }
};

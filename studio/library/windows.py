"""Accesso locale Win32. I nomi restano stabili finché gli handle sono aperti."""
import ctypes
import msvcrt
import os
import stat
from contextlib import contextmanager
from ctypes import wintypes as w
from pathlib import Path

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
create = kernel.CreateFileW
create.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
create.restype = w.HANDLE
query = kernel.GetFileInformationByHandleEx
query.argtypes = (w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD)
query.restype = w.BOOL
close = kernel.CloseHandle
close.argtypes = (w.HANDLE,)
close.restype = w.BOOL

OPEN_EXISTING = 3
SHARE_READ = 1
READ_ATTRIBUTES = 0x80
GENERIC_READ = 0x80000000
BACKUP_SEMANTICS = 0x02000000
OPEN_REPARSE_POINT = 0x00200000
FILE_ATTRIBUTE_TAG_INFO = 9


def _open(path: Path, folder: bool):
    handle = create(str(path), READ_ATTRIBUTES if folder else GENERIC_READ,
                    SHARE_READ, None, OPEN_EXISTING,
                    BACKUP_SEMANTICS | OPEN_REPARSE_POINT, None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # FILE_ATTRIBUTE_TAG_INFO contains two DWORDs: attributes and reparse tag.
        info = (w.DWORD * 2)()
        if not query(handle, FILE_ATTRIBUTE_TAG_INFO, info, ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        if (info[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or bool(info[0] & stat.FILE_ATTRIBUTE_DIRECTORY) != folder):
            raise PermissionError
        return handle
    except BaseException:
        close(handle)
        raise


@contextmanager
def pinned(path: Path):
    handle = _open(path, True)
    try:
        yield path
    finally:
        close(handle)


def open_binary(path: Path):
    handle = _open(path, False)
    try:
        # Il descrittore CRT assume la proprietà dell'handle.
        return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        close(handle)
        raise

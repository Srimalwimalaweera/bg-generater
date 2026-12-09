"""Launch script for Background Studio targeting the interactive user desktop."""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYTHON_EXE = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
MAIN_PY = PROJECT_ROOT / "main.py"


class STARTUPINFO(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.c_char_p),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


def launch_app() -> int | None:
    si = STARTUPINFO()
    si.cb = ctypes.sizeof(STARTUPINFO)
    si.lpDesktop = r"WinSta0\Default"

    pi = PROCESS_INFORMATION()

    cmd = f'"{PYTHON_EXE}" "{MAIN_PY}"'
    cmd_buf = ctypes.create_unicode_buffer(cmd)
    cwd = str(PROJECT_ROOT)

    CREATE_BREAKAWAY_FROM_JOB = 0x01000000

    flags = CREATE_BREAKAWAY_FROM_JOB

    success = ctypes.windll.kernel32.CreateProcessW(
        None, cmd_buf, None, None, False, flags, None, cwd, ctypes.byref(si), ctypes.byref(pi)
    )

    if not success:
        cmd_buf2 = ctypes.create_unicode_buffer(cmd)
        flags = 0
        success = ctypes.windll.kernel32.CreateProcessW(
            None, cmd_buf2, None, None, False, flags, None, cwd, ctypes.byref(si), ctypes.byref(pi)
        )
        if not success:
            err = ctypes.windll.kernel32.GetLastError()
            print(f"Error launching app: {err}")
            return None

    ctypes.windll.kernel32.CloseHandle(pi.hProcess)
    ctypes.windll.kernel32.CloseHandle(pi.hThread)
    print(f"Background Studio successfully launched on user desktop! PID: {pi.dwProcessId}")
    return pi.dwProcessId


if __name__ == "__main__":
    launch_app()

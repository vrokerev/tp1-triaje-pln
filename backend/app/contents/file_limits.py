"""Parser subprocess: hard OS memory cap, wall deadline, bounded concurrency."""

import ctypes
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

from fastapi import HTTPException

_slots = threading.BoundedSemaphore(2)


class WindowsJob:
    def __init__(self, process):
        from ctypes import wintypes as w

        class Basic(ctypes.Structure):
            _fields_ = [
                ("ProcessTime", ctypes.c_int64),
                ("JobTime", ctypes.c_int64),
                ("Flags", w.DWORD),
                ("MinWorking", ctypes.c_size_t),
                ("MaxWorking", ctypes.c_size_t),
                ("Active", w.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("Priority", w.DWORD),
                ("Scheduling", w.DWORD),
            ]

        class IO(ctypes.Structure):
            _fields_ = [
                (name, ctypes.c_uint64)
                for name in [
                    "ReadOps",
                    "WriteOps",
                    "OtherOps",
                    "ReadBytes",
                    "WriteBytes",
                    "OtherBytes",
                ]
            ]

        class Extended(ctypes.Structure):
            _fields_ = [
                ("Basic", Basic),
                ("IO", IO),
                ("ProcessMemory", ctypes.c_size_t),
                ("JobMemory", ctypes.c_size_t),
                ("PeakProcess", ctypes.c_size_t),
                ("PeakJob", ctypes.c_size_t),
            ]

        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.restype = w.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [
            w.HANDLE,
            ctypes.c_int,
            ctypes.c_void_p,
            w.DWORD,
        ]
        self.kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        self.kernel.CloseHandle.argtypes = [w.HANDLE]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        info = Extended()
        info.Basic.Flags = 0x2000 | 0x100 | 0x200 | 0x4 | 0x8
        info.Basic.Active = 3
        info.Basic.JobTime = 8 * 10_000_000
        info.ProcessMemory = 384 * 1024 * 1024
        info.JobMemory = 512 * 1024 * 1024
        if (
            not self.handle
            or not self.kernel.SetInformationJobObject(
                self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)
            )
            or not self.kernel.AssignProcessToJobObject(self.handle, w.HANDLE(int(process._handle)))
        ):
            self.close()
            raise OSError("No se pudo aislar el parser")

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


UNIX_LAUNCHER = "\n".join(
    [
        "import resource, runpy, sys",
        "resource.setrlimit(resource.RLIMIT_AS, (384 * 1024 * 1024,) * 2)",
        "resource.setrlimit(resource.RLIMIT_CPU, (8, 8))",
        "runpy.run_path(sys.argv[1], run_name='__main__')",
    ]
)


def inspect_file(path: Path, extension: str, timeout=15):
    if not _slots.acquire(blocking=False):
        raise HTTPException(503, "El procesamiento está ocupado. Conserve el archivo y reintente.")
    process = None
    job = None
    try:
        worker = Path(__file__).with_name("file_worker.py")
        kwargs = (
            {"creationflags": subprocess.CREATE_NO_WINDOW}
            if os.name == "nt"
            else {"start_new_session": True}
        )
        # No preexec_fn: FastAPI uses threads; limits run in the freshly exec'd child.
        arguments = (
            [sys.executable, "-I", str(worker)]
            if os.name == "nt"
            else [sys.executable, "-I", "-c", UNIX_LAUNCHER, str(worker)]
        )
        process = subprocess.Popen(
            arguments,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            **kwargs,
        )
        if os.name == "nt":
            job = WindowsJob(process)
        output, _ = process.communicate(
            json.dumps({"path": str(path), "extension": extension}).encode() + b"\n",
            timeout=timeout,
        )
        if process.returncode or len(output) > 1_300_000:
            raise ValueError
        result = json.loads(output)
        if result.get("status") not in {"READY", "NO_TEXT", "FAILED", "REJECTED"}:
            raise ValueError
        if result["status"] == "REJECTED":
            raise HTTPException(422, result["message"])
        if len(result.get("text") or "") > 100000:
            raise ValueError
        return result
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise HTTPException(
            422, "Archivo rechazado: no se pudo validar dentro de los límites de tiempo y memoria."
        ) from None
    finally:
        if job:
            job.close()  # Kills the worker and its OCR child, including on timeout.
        if process and process.poll() is None:
            if os.name != "nt":
                import signal

                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.wait(timeout=5)
        _slots.release()

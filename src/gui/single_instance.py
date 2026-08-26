"""GUI 单实例互斥：Windows 命名互斥体，防止重复打开多个主窗口。

用法：启动 GUI 前调用 acquire_single_instance()，返回 False 表示已有实例在运行，
应提示后退出；返回 True 表示本实例取得唯一运行权。
"""
import sys

# 持有的互斥体句柄必须在进程存活期间保持打开，否则互斥体会随句柄关闭而销毁
_mutex_handles = []


def acquire_single_instance(name="SmartMouseFlow_GUI"):
    """获取单实例权。

    - 成功取得：返回 True；
    - 已有其他实例：返回 False；
    - 非 Windows 平台 / 调用失败：返回 True（不阻塞启动，降级为无锁）。
    """
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel32.CreateMutexW(None, False, "Local\\%s" % name)
        if not handle:
            return True  # 创建失败不阻塞启动
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(handle)
            return False
        _mutex_handles.append(handle)
        return True
    except Exception:
        return True


def release_single_instance():
    """释放已持有的互斥体句柄（供测试清理或程序退出时调用）。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=False)
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        for h in _mutex_handles:
            kernel32.CloseHandle(h)
        _mutex_handles.clear()
    except Exception:
        pass

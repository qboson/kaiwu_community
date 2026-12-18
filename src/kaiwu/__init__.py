# -*- coding: utf-8 -*-
"""
kaiwu-community: 基础版 SDK
"""

import pkgutil

import importlib

# 支持跨目录加载 kaiwu 命名空间下的其他包 (如 enterprise 中的 cim, classical 等)
__path__ = pkgutil.extend_path(__path__, __name__)

__version__ = "1.0.8"


# 显式尝试加载子模块: 前两个是社区版本自带, 其余由 Enterprise 版提供.
# 社区版新增模块请使用不与 Enterprise 重名的名字 (例如 solvers), 同名目录
# 会覆盖 Enterprise 的同名扩展模块.
_EXT_MODULES = [
    "core",
    "common",
    "solvers",
    "cim",
    "classical",
    "hobo",
    "hybrid",
    "license",
    "preprocess",
    "sampler",
    "torch_plugin",
]

for _mod_name in _EXT_MODULES:
    try:
        # 使用绝对导入触发命名空间查找
        _mod = importlib.import_module(f"kaiwu.{_mod_name}")
        # 关键修复: 确保 kaiwu.classical 这种属性访问在 kw.classical 中生效
        globals()[_mod_name] = _mod
        # 同时将非私有成员提取到顶层命名空间 (保持扁平化访问支持)
        for _k, _v in _mod.__dict__.items():
            if not _k.startswith("_"):
                globals()[_k] = _v
    except ImportError:
        pass

# 清理临时变量
del _mod_name, _EXT_MODULES

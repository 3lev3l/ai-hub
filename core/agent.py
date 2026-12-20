# -*- coding: utf-8 -*-
"""Agent 调度基类：各模块继承它，拿到统一的 llm 和 memory。"""
from core.llm import LocalLLM
from core.memory import Memory


class BaseModule:
    def __init__(self, llm=None, memory=None):
        self.llm = llm or LocalLLM()
        self.memory = memory or Memory()

    def name(self):
        return self.__class__.__name__

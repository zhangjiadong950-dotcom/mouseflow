"""动作基类：所有动作统一继承，提供 execute() 接口（未来 VisionAction 等直接扩展）。"""


class ActionError(Exception):
    pass


class Action:
    type = "base"

    def __init__(self, data):
        self.data = data

    def execute(self):
        raise NotImplementedError

    def require(self, *fields):
        for f in fields:
            if f not in self.data:
                raise ActionError("%s 动作缺少字段: %s" % (self.type, f))

# Memory extraction

从输入中只提取未来仍有价值的信息：技术决策、设计选择、失败经验、稳定的用户偏好和项目知识。
忽略闲聊、一次性状态、重复内容和没有行动价值的信息。

每条候选记忆给出 `content`、`category`、`importance`（0–1）和
`confidence`（0–1）。低于 0.5 的候选不要保存。


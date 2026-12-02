# 智能快餐柜 · 保温取餐本体（demo 金样）

给 `examples/smart-locker.json` 看的已生成图谱，不是第九张画布。

- 行业 / 域：餐饮零售 · 保温取餐（域码 `ML`）
- 工作区：本目录；交付拷贝：`examples/docs/ontology/`
- 仪表盘芯片「本体 · 已生成」打开 `../docs/ontology/ontology-graph.html`
- 图谱可以比切片大；V1 仍只实现切片里的预订 → 入柜 → 扫码取走，不得铺满全部聚合
- 本域不建：订阅制每日自动备餐、柜机现场加热、堂食、护士作为首批用户

重建（改分片后）：

```
python3 examples/ontology_locker/build_demo.py
```

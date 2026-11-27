# 填表示例

## 硬约束清单：海战部署题

> **海战部署题填法示例**（仅作通用模板的填表参考，不代表本题）：
>
> | C1 | 战场边界 X/Y ∈ [0, 50km] | `0 ≤ x ≤ 50000` | 所有 unit | 静态 |
> | C2 | 红艇距运输船 1-5km | `1000 ≤ ‖boat-transport‖ ≤ 5000` | red_boats[], transport | 动态 |
> | C3 | 艇间距 ≥ 1km | `min ‖i-j‖ ≥ 1000` | red_boats[] | 静态 |
> | C4 | 小功率激光归属红艇 | `weapon.platform=='red_boat' AND range=f(boat_pos, ±2km)` | weapons[] | **机动** |
>

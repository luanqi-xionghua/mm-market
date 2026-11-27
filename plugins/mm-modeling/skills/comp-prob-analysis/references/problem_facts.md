# PROBLEM_FACTS.json 标准结构（参数密集型题目）

> 来源：原 SKILL.md「五点六、PROBLEM_FACTS.json」中的 JSON 示例（详见 `_utils/error_prevention.md` 第十四章 14.3）。

**JSON 标准结构（详见第十四章 14.3）**：

```json
{
  "_meta": {"problem_id": "Ddd", "source_pages": [1,2,3,4,5,6,7], "source_files": [{"path": "user_data/Ddd_extracted.txt", "sha256": "<题面转写稿的 SHA256：sha256sum 计算，或抄 _extracted_check.md 的 FROZEN 标记>"}]},
  "domain": {"spatial": {...}, "temporal": {...}},
  "entities": [{...}],
  "objects": [
    {"id": "峰谷电价", "type": "tariff", "attrs": {"unit": "元/kWh"},
     "tiers": [{"when": {"时段": "8:00-12:00"}, "values": {"price": 1.2}, "source": "P2, 表1, 行1", "raw_quote": "8:00-12:00 电价 1.2 元/kWh"},
               {"when": {"时段": "0:00-8:00"}, "values": {"price": 0.4}, "source": "P2, 表1, 行3", "raw_quote": "0:00-8:00 电价 0.4 元/kWh"}]},
    {"id": "big_laser", "type": "weapon", "attrs": {"side": "red", "range_km": 5},
     "tiers": [{"when": {"target": "blue_missile"}, "values": {"p_detect": 0.95, "p_hit": 0.95}, "source": "P4, 表1, 行1"}]}
  ],
  "rules": [{"id": "R1", "natural_language": "...", "source": "P?", "machine_check": "..."}],
  "derived_formulas": [{"name": "激光恢复可照射时长", "formula": "..."}],
  "unit_conversions": [{"raw": "18kn", "si_value": 9.26, "si_unit": "m/s"}]
}
```

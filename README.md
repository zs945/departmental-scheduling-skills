# Departmental scheduling Skills
Executable decision rules for an event-driven scheduling study covering procurement, subassembly, final assembly and delivery. Each department receives an observation and uses the selected rule to produce its physical scheduling action.

| Department | Initial seed | Basic menu (ablation E) | Full menu | Historical candidate versions |
| --- | ---: | ---: | ---: | ---: |
| Procurement | 1 | 2 | 25 | 820 |
| Subassembly | 1 | 5 | 45 | 1426 |
| Final assembly | 1 | 4 | 40 | 999 |
| Delivery | 1 | 1 | 6 | 419 |

The four initial seeds and the twelve entries in the basic menu are subsets of the full menu. Historical counts refer to stored versions and include repeated implementations and candidates that never entered the experimental library.

## Reproducing the menus
- [Original seeds](menus/original_seeds.json) identifies the four rules used to seed generation.
- [Basic menu](menus/ablation_E.json) identifies the twelve choices used in the basic-Skill ablation.
- [Full menu](menus/full.json) lists all 116 rules in the recorded catalog order. The experimental router constructs its action indices separately for each department by sorting the routing IDs. The slot field records catalog order only.
- [Rule index](index.csv) maps department, rule name and routing ID to executable Python source and its full SHA-256 digest. Routing IDs are the identifiers in the trained system. The digest identifies the exact released file bytes. All 116 digests were checked against the files used by the frozen full-model run.
- [Candidate history](history/) contains four department archives and matching CSV indexes. Entries retain the version directory names, rule source, and any accompanying configuration and Skill description. The index marks byte-identical matches to the full menu in the same department.

## Using a rule
Read the relative path from a menu and load its Python module. Its entry point is `run(skill_state)`. Pass the event engine's observation for the corresponding department. Rules are scheduling policies and require the engine to simulate a full order, apply buffer constraints, and audit cost. The historical candidates are provided for provenance. Inclusion in an archive does not establish feasibility or selection.

## 中文说明
`menus/original_seeds.json` 为最初四条种子规则，`menus/ablation_E.json` 为 E 组使用的基础规则菜单，`menus/full.json` 为实验使用的正式库。三份清单指向同一套可查阅的源代码。历史目录按部门保留 3,664 个候选版本，包含重复实现和未入库候选。

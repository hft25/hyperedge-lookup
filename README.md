# Hyperedge Lookup · 查询同一事件里的多方共现

“Ada 和 Lee 见过面”加上“Lee 去过罗马”，能否推出三者曾在同一条记录中出现？这个工具要求全部查询名同时出现在一条超边中，并给出原文所在的数组位置。

## 快速运行

使用 Python 3.12 或 3.13，仅依赖标准库。在仓库根目录执行一次命令即可复用索引完成两次查询。

```sh
python -B hyperedge_lookup.py graph.json --query Ada Lee --query Ada Lee Rome
```

| 查询 | 候选数 | 命中的 `edges` 下标 |
| --- | ---: | --- |
| Ada、Lee | 2 | `[0, 2]` |
| Ada、Lee、Rome | 2 | `[0]` |

输出为 JSON 数组，查询次序不变。用 `positions` 中的零基下标回查 [graph.json](graph.json) 即可取得原始片段。

## ✨ 改进点 (My Contributions)

- 在 [EdgeIndex](hyperedge_lookup.py) 中按实体名建立超边位置集合，批量查询只建一次索引。
- 每次从最短的倒排表出发，逐一检查其他实体是否也指向该位置。`candidates` 显示初始候选数。
- 单条边里的重名与重复查询词只计一次，内容相同的不同记录各自保留，结果按输入顺序排列。

## 数据和开销

使用 UTF-8 JSON 对象。`edges` 是数组，每条记录的 `related_entities` 是对象数组，每个对象含非空字符串 `name`。完全按名称匹配，区分大小写和空格，同名不同人需预先消歧。工具读取导出的边，忽略其他字段。空图或未知名称返回空结果和退出码 0，结构不符或读取失败返回 2。

若共有 M 次实体出现，建索引平均耗时 O(M)，空间与不同的实体和超边位置组合数成正比。查询 k 个不同名称，最短倒排表有 c 条，命中 h 条，平均耗时 O(k log k + ck + h log h)。一次性查小图时，建索引也需要遍历输入。

## 验证与来源

运行 `python -B -m unittest -v`。[测试](test_hyperedge_lookup.py) 用固定种子对照全表扫描，并覆盖跨边误配和空图。1,000 条合成超边的三词查询在建索引后检查 4 个候选，双方均命中 `[0, 500]`。候选数仅衡量筛选工作量。

字段参考 [Hyper-Extract 的 HyperGraph_RAG](https://github.com/yifanfeng97/Hyper-Extract/blob/fe950b679d1802865fb1f9895c008bf6e053f126/hyperextract/methods/rag/hypergraph_rag.py#L49)。本仓库独立实现精确共现查询，无需模型或向量库。代码采用 [MIT 许可](LICENSE)。

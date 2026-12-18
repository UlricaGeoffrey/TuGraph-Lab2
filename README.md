# 图算法与社交网络分析 实验报告

> 《区块链与数字货币》实验二
> 姓名：龚贻飞　学号：2025334016　班级：2025双培保险学（智能保险）　日期：2026-12-18

---

## 一、实验目的

1. 掌握图算法在区块链交易网络分析中的应用；
2. 理解社区检测算法（标签传播，LPA）的原理，并能在真实比特币交易网络上实现与运行；
3. 掌握在 TuGraph 中完成子图创建、图建模、CSV 数据导入与 Cypher 查询的方法；
4. 结合 Elliptic++ 比特币交易数据集，理解“社区级”视角在反洗钱等场景下的实际意义。

## 二、实验环境

| 项目 | 配置 |
|---|---|
| 操作系统 | Windows 11 家庭版（25H2，build 26200），AMD64 |
| 容器运行环境 | Docker Desktop 4.100.1（Docker 29.9.3，WSL 2 后端，Ubuntu 发行版） |
| 图数据库镜像 | `docker.m.daocloud.io/tugraph/tugraph-runtime-ubuntu18.04:4.3.1` |
| 子图 | `elliptic_tx`（与实验一的 `bitcoin_otc` 并存） |
| 访问方式 | Web 界面 `http://localhost:7070`；Bolt `localhost:7687` |
| 默认账号 | `admin` / `73@TuGraph` |
| 算法实现语言 | Python 3.13（仅用标准库） |

> 说明：作业 1 已使用 BitcoinOTC 数据集，按“两次作业选用不同数据集”的要求，本实验使用另一个数据集——**Elliptic++ Transactions（比特币交易网络）**。

---

## 三、问题设计与实际意义

### 3.1 数据集

本实验使用 **Elliptic++ Transactions Dataset**（Georgia Tech 发布，KDD '23 论文配套数据，仓库：https://github.com/git-disl/EllipticPlusPlus ）。该数据集将比特币区块链上的交易建成一张**资金流网络**：每一笔交易是一个节点，一笔交易向另一笔交易转移资金形成一条有向边。

经下载核对，数据规模与官方统计一致：

| 指标 | 数值 |
|---|---|
| 交易节点数 | 203,769 |
| 资金流（交易→交易）边数 | 234,355 |
| 时间步 | 49 |
| 非法交易（illicit，class=1） | 4,545 |
| 合法交易（licit，class=2） | 42,019 |
| 未知类别（unknown，class=3） | 157,205 |

数据由三个文件组成：`txs_classes.csv`（交易 ID 与类别）、`txs_edgelist.csv`（资金流边表）、`txs_features.csv`（183 维特征）。本实验只做拓扑层面的社区检测，**不需要** 183 维特征，因此未下载特征文件（约 662 MB）。

### 3.2 问题

**在比特币交易网络中，是否存在由资金流关系紧密联系起来的交易社区？非法交易是否集中出现在某些社区中？**

### 3.3 实际意义

1. **反洗钱（AML）**：传统做法逐笔交易/逐个地址核查，面对 20 万笔交易、23 万条资金流时成本极高。社区检测把分析单位从“单笔交易”提升到“交易团伙/资金网络”：若某个社区内非法交易比例异常高，则社区内的所有交易都值得优先审查。
2. **资源聚焦**：本实验的结果显示，仅 **191 个节点（占全部节点 0.09%）** 的 3 个高危社区就覆盖了 **154 笔非法交易（占全部非法交易的 3.4%）**，可把审查半径大幅缩小。
3. **发现资金闭环特征**：同一社区内部边数接近节点数（69 个节点、68 条内部边），说明这些交易彼此之间由资金流直接串联，符合“资金在少数交易之间流转”的洗钱模式，为侦查提供线索。
4. **为后续建模提供特征**：社区编号可作为节点特征用于机器学习（如 GNN 非法交易识别）。

### 3.4 为什么选择 LPA

- 社区检测不需要预先指定社区数量，而本数据集中社区规模未知；
- LPA 每轮复杂度 O(E)，20 万节点、23 万边在普通笔记本上 62 秒完成，可扩展性好；
- 是实验课件“社区检测”一节介绍的典型算法；
- 社区划分的质量可用**模块度 Q** 定量评估（课件亦介绍了该指标），便于在报告中给出客观评价。

---

## 四、算法原理

### 4.1 标签传播算法（Label Propagation Algorithm，LPA）

LPA 的直觉是：一个标签可以在密集连接的节点组中迅速占据主导，但在稀疏连接的区域难以传播，因此最终拥有相同标签的节点可以认为属于同一社区。

算法步骤：

1. **初始化**：为每个节点分配一个唯一标签（本实验为节点下标）；
2. **迭代**：按某一顺序遍历所有节点，对每个节点统计其邻居的标签出现次数，取出现次数最多的标签作为该节点的新标签（若并列，本实验取编号最小者，使结果确定、可复现）；
3. **终止**：当一轮迭代中没有任何节点改变标签（或达到最大轮数）时停止；
4. **输出**：标签相同的节点归为同一个社区。

**复杂度**：每轮需遍历所有边与节点，O(E)，总复杂度 O(K·E)（K 为迭代轮数）。

**本实验的实现细节**：原图为资金流有向图，而 LPA 一般用于无向图，本实验将每条边视为无向（A→B 与 B→A 均视为邻接）；采用确定性平局规则，保证重复运行结果一致；共迭代 **100 轮**收敛。

### 4.2 模块度（Modularity）Q

模块度用于评估社区划分的质量。对无向图，其定义为：

```
Q = Σ_c [ e_c / m − ( d_c / (2m) )² ]
```

其中：`e_c` 为社区 c 内部的边数，`m` 为全图总边数，`d_c` 为社区 c 内所有节点的度数之和。第一项表示社区内部边占比，第二项是随机网络下社区内部边占比的期望。**Q 越接近 1 说明社区内部连接越密集、划分越明显**（一般 Q < 0.3 被视为无显著社区结构）。

本实验 LPA 划分的 **Q = 0.8518**，说明划分出的社区内部连接远高于随机期望。

---

## 五、实验步骤

### 5.1 数据准备与 LPA 计算

1. **下载数据**：从 Elliptic++ 仓库下载 `txs_classes.csv`（2.36 MB）与 `txs_edgelist.csv`（4.47 MB）；
2. **核对统计**：读入后确认节点 203,769、边 234,355，类别分布 illicit=4,545、licit=42,019、unknown=157,205，与官方一致；
3. **运行 LPA**：执行 `lab2/importer_prep.py`（完整代码见附录），在 203,769 个节点、234,355 条边上运行 100 轮，得到 **16,323 个社区**，模块度 **Q = 0.8518**，耗时 62.3 秒；
4. **生成导入文件**：把每个节点的社区号写入点表（`id, class, community`），并输出边表（`source, target`），供 TuGraph 导入。

> 说明：TuGraph 官方提供的图算法包说明仅适配 4.5.2 版本（本实验使用 4.3.1 镜像），故本实验 LPA 用 Python 标准库实现，并作用在同一份图数据上；社区结果作为节点属性写回 TuGraph，再在 TuGraph 中用 Cypher 完成统计与展示。

**运行结果（图 1）**：控制台输出收敛轮数、社区数、模块度、社区规模与非法比例最高的社区表。可以看到：

- 第 99 轮收敛、迭代 100 轮；
- 社区数 16,323，模块度 Q = 0.8518；
- 规模 ≥ 50 的社区 537 个，覆盖 80,327 个节点；
- 非法比例最高的社区为 **92010（69 个节点、66 个非法、3 个合法，95.7%）**、91402（70、58、0，82.9%）、50616（52、30、4，57.7%）等；
- 非法比例 ≥ 50% 的社区 3 个，覆盖 191 个节点、含 154 笔非法交易。

> **图 1** LPA 运行输出（100 轮收敛、Q=0.8518、高危社区表）
>
> ![图 1 LPA运行结果](01-lpa-run.png)

### 5.2 在 TuGraph 中建模

在 TuGraph Web 的「建模」页面新建子图并定义模型：

- 子图：`elliptic_tx`，容量上限 `max_size_GB = 20`；
- 顶点标签 `tx`：`id`（INT64，主键）、`class`（INT32）、`community`（INT32）；
- 关系标签 `flow`：起点 `tx` → 终点 `tx`，无属性。

> **图 2** 建模完成后的模型视图（tx 节点与 flow 自环）
>
> ![图 2 建模界面](02-model.png)

### 5.3 数据导入

在「导入」页面选择子图 `elliptic_tx`，编码 `UTF-8`：

**（1）点表 `txs_nodes_lpa.csv`**（203,769 行）

1. 选择文件 → 点表；
2. 选择标签：**点** + `tx`；
3. 「从第 1 行开始导入」改为 **2**（跳过表头）；
4. 三列分别映射：`id`→id、`class`→class、`community`→community；
5. 点「映射」→「导入」，状态 100%（图 3）。

> **图 3** 点表导入成功
>
> ![图 3 点表导入成功](03-nodes-import.png)

**（2）边表 `txs_edges.csv`**（234,355 行）

1. 选择文件 → 边表；
2. 选择标签：**边** + `flow`；
3. 起点列设为 **1**（source）、终点列设为 **2**（target），起点/终点下拉均选 `tx`；「从第 1 行开始导入」改为 **2**；
4. 点「映射」→「导入」。

**（3）数量验证**（左侧「查询」）：

```cypher
MATCH (n:tx) RETURN count(n) AS txCount
```
返回 **203769**；

```cypher
MATCH ()-[r:flow]->() RETURN count(r) AS flowCount
```
返回 **234355**，与原始数据一致（图 4）。

> **图 4** 导入后点数与边数验证
>
> ![图 4 数量验证](04-count.png)

### 5.4 用 Cypher 复核社区分析

社区号已经作为节点属性 `community` 存入 TuGraph，可以直接用 Cypher 查询：

**(1) 社区 92010 的类别构成**（图 5）：

```cypher
MATCH (n:tx) WHERE n.community = 92010 RETURN n.class AS class, count(n) AS cnt
```
返回 class=1（非法）**66**、class=2（合法）**3**，与 LPA 输出一致。

> **图 5** 社区 92010 的类别构成
>
> ![图 5 社区92010类别构成](05-community-class.png)

**(2) 社区 92010 的内部资金流边数**（图 6）：

```cypher
MATCH (a:tx)-[r:flow]->(b:tx) WHERE a.community = 92010 AND b.community = 92010
RETURN count(r) AS internalEdges
```
返回 **68**：69 个节点之间有 68 条资金流边。

> **图 6** 社区 92010 的内部资金流边数
>
> ![图 6 内部边数](06-internal-edges.png)

**(3) 社区 92010 的图结构可视化**（图 7）：

```cypher
MATCH (a:tx)-[r:flow]->(b:tx) WHERE a.community = 92010 AND b.community = 92010
RETURN a, r, b LIMIT 100
```
图视图中显示 69 个节点、68 条边，节点间通过资金流连接成链/树状结构。

> **图 7** 社区 92010 的图结构（69 节点、68 边）
>
> ![图 7 社区92010图结构](07-community-graph.png)

---

## 六、实验结果与分析

### 6.1 社区检测结果

LPA 在 203,769 个交易节点、234,355 条资金流边上划分出 **16,323 个社区**，模块度 **Q = 0.8518**，说明社区结构明显。规模 ≥ 50 的社区共 537 个、覆盖 80,327 个节点。

非法比例最高的 10 个社区（规模 ≥ 50）：

| 社区 | 规模 | 非法 | 合法 | 未知 | 非法比例 |
|---|---|---|---|---|---|
| 92010 | 69 | 66 | 3 | 0 | 95.7% |
| 91402 | 70 | 58 | 0 | 12 | 82.9% |
| 50616 | 52 | 30 | 4 | 18 | 57.7% |
| 183861 | 55 | 26 | 4 | 25 | 47.3% |
| 25560 | 57 | 25 | 1 | 31 | 43.9% |
| 188922 | 108 | 45 | 0 | 63 | 41.7% |
| 36141 | 114 | 41 | 13 | 60 | 36.0% |
| 190347 | 67 | 23 | 19 | 25 | 34.3% |
| 3748 | 70 | 24 | 7 | 39 | 34.3% |
| 22285 | 101 | 32 | 12 | 57 | 31.7% |

其中**非法比例 ≥ 50% 的社区 3 个，覆盖 191 个节点、含 154 笔非法交易**（全部非法交易共 4,545 笔）。这 191 个节点仅占全部节点的 **0.09%**，却集中了 **3.4%** 的非法交易。

### 6.2 结果的含义

1. **非法交易并非均匀分布，而是高度聚集**。绝大多数社区只有零星非法交易，但存在少数“高浓度非法社区”：社区 92010 中 69 个节点有 66 个被标注为非法（95.7%）。这说明从“社区/团伙”层面做筛查，比逐笔交易筛查效率高得多。
2. **社区内部高度内聚**。社区 92010 的 69 个节点之间有 68 条内部资金流边，几乎每个节点都与社区内其他节点直接相连，说明这些交易是一个紧密的资金流转链条。结合其 95.7% 的非法标签，该社区很可能对应一段非法资金的转移路径。
3. **可为反洗钱提供可操作的线索**：监管或交易所可先审查“非法比例高、规模足够大”的社区（3 个、191 个节点），再沿资金流边追踪上游来源与下游去向，而无需人工核查全部 20 万笔交易。
4. **结果的可解释性**：LPA 输出的是社区号，通过 `class` 属性可立即得到每个社区的非法比例；通过 TuGraph 图视图可以直接看到社区内部的资金链路，便于调查人员理解。

### 6.3 局限性

- LPA 结果对更新顺序与平局规则敏感，本实验采用确定性规则以保证可复现，但社区划分的稳定性仍需与 Louvain、Leiden 等模块度方法对比；
- 本实验只用了**拓扑结构**，没有使用 183 维交易特征、转账金额、时间步等信息；
- 社区检测结果不能直接作为非法交易的判定依据，需结合特征与人工审核；
- 157,205 个“未知”类别节点无法评估，可能使非法比例被低估。

---

## 七、学习和使用 TuGraph 平台的感受

1. **部署上“先难后易”**：本地用 Docker Desktop 启动 TuGraph 时，先是因为 Docker Hub 直连失败（DNS 污染），改装国内镜像源；又发现 PPT 中的 `4.5.0` 标签在 `ubuntu18.04` 仓库并不存在（4.5.x 只有 centos7 版本），最终使用 `4.3.1`；Windows 上还需先安装 WSL 2。这些排错过程加深了我对镜像仓库、Docker 与 TuGraph 版本管理的理解。
2. **建模是“先定 schema 后建图”**：与关系型数据库先建表类似，TuGraph 要先在建模页定义点/边标签、属性和主键，才能导入。主键会自动建唯一索引，重复 `CREATE` 同一 id 会报 `index value already exists`，这一点在实验中印象深刻。
3. **导入细节较多但直观**：CSV 的表头要跳过（从第 2 行导入）、要指定点/边的标签、边表还要指定起点列/终点列；一旦映射正确，20 万节点、23 万条边的导入很顺畅，可以在界面上直接看到“导入成功 100%”。
4. **Cypher 上手容易、表达力强**：`MATCH` 和 `RETURN` 是核心，聚合是隐式的（没有 GROUP BY），`WITH` 可做多阶段处理。用一句 `MATCH (a:tx)-[r:flow]->(b:tx) WHERE ... RETURN ...` 就能完成关系型数据库需要多次 JOIN 的社区统计；对 20 万节点图的计数查询几乎是“秒出”。
5. **可视化很实用**：社区 92010 的 69 个节点在 graph 视图里呈现为链状/树状结构，能一眼看出资金的流动关系，比表格更直观。
6. **不足与期待**：TuGraph 的图算法（如 LPA、PageRank）需要额外安装算法包/存储过程，而官方算法包说明仅适配 4.5.2，本次只能在 Python 中实现算法；希望后续版本把常用图算法直接内置到镜像中，减少环境依赖。另外，算法结果需要手动导出 CSV 再导入（或写存储过程），与平台的自动化衔接还不够顺畅。

总体感受：TuGraph 中文文档齐全、Web 界面友好、Cypher 与 Neo4j 兼容，适合做图算法的学习与实践；对比关系型数据库，它在“多跳关系”类问题上的建模和查询优势非常明显，但也需要先想清楚“什么是点、什么是边”才能建模。

---

## 八、结论

- 在 Elliptic++ 比特币交易网络上，用 LPA 社区检测得到 16,323 个社区，模块度 Q=0.8518；
- 非法交易高度集中在少数社区：3 个“非法比例 ≥ 50%”的社区（共 191 个节点）包含 154 笔非法交易；
- 最高危社区 92010：69 个节点中 66 个非法（95.7%），内部 68 条资金流边，结构紧密；
- 社区视角可用于反洗钱筛查，把 20 万笔交易缩小到百级节点；
- TuGraph 负责图的建模、导入、Cypher 查询和可视化，验证了社区检测结果的正确性。

---

## 九、报告提交

本报告以公开仓库形式发布于 GitHub，并已按课程要求在对应作业中提交了仓库链接。

- 代码：`lpa_community.py`（LPA 实现与结果输出）
- 数据：Elliptic++ Transactions Dataset（https://github.com/git-disl/EllipticPlusPlus ）

---

## 附录：完整代码

```python
# lpa_community.py
# 实验二：Elliptic++ 比特币交易网络的社区检测（标签传播 LPA）
# 输入：txs_classes.csv、txs_edgelist.csv
# 输出：控制台统计 + import/ 下的三个 CSV
import csv
import os
import time
from collections import defaultdict

t0 = time.time()
BASE = r"D:\DS\区块链\lab2"
DATA = os.path.join(BASE, "data")
IMP = os.path.join(BASE, "import")
os.makedirs(IMP, exist_ok=True)

# ---------- 1. 读数据 ----------
cls = {}
with open(os.path.join(DATA, "txs_classes.csv"), encoding="utf-8") as f:
    r = csv.reader(f)
    next(r)
    for row in r:
        if len(row) >= 2:
            cls[int(row[0])] = int(row[1])

edges = []
with open(os.path.join(DATA, "txs_edgelist.csv"), encoding="utf-8") as f:
    r = csv.reader(f)
    next(r)
    for row in r:
        if len(row) >= 2:
            edges.append((int(row[0]), int(row[1])))

nodes = sorted(cls)              # 节点按 ID 升序，保证结果可复现
idx = {n: i for i, n in enumerate(nodes)}
N = len(nodes)
labels = [cls[n] for n in nodes]
print(f"节点数 N = {N}，边数 E = {len(edges)}")
print(f"类别分布: illicit={sum(1 for x in labels if x==1)}"
      f"，licit={sum(1 for x in labels if x==2)}，unknown={sum(1 for x in labels if x==3)}")

# ---------- 2. 建无向邻接表（LPA 按无向图处理） ----------
adj = [[] for _ in range(N)]
for a, b in edges:
    ia, ib = idx[a], idx[b]
    adj[ia].append(ib)
    adj[ib].append(ia)

# ---------- 3. 标签传播（确定性版本） ----------
# 初始：每个节点一个独立标签（社区号 = 自身下标）
# 迭代：节点取邻居中出现次数最多的标签；并列时取编号最小者（确定性平局规则）
com = list(range(N))
iters = 0
for it in range(200):
    changed = 0
    for i in range(N):
        nbrs = adj[i]
        if not nbrs:
            continue
        cnt = defaultdict(int)
        for j in nbrs:
            cnt[com[j]] += 1
        best = max(cnt.values())
        newc = min(c for c, v in cnt.items() if v == best)
        if newc != com[i]:
            com[i] = newc
            changed += 1
    iters = it
    if changed == 0:
        print(f"第 {it} 轮收敛（本轮无节点改变标签）")
        break
else:
    print("达到最大迭代轮数仍未收敛")
print(f"迭代轮数 = {iters + 1}")

# ---------- 4. 模块度 Q ----------
m = len(edges)
deg = [len(a) for a in adj]
e_in = defaultdict(int)
d_sum = defaultdict(int)
for i in range(N):
    d_sum[com[i]] += deg[i]
for a, b in edges:
    ca, cb = com[idx[a]], com[idx[b]]
    if ca == cb:
        e_in[ca] += 1
Q = sum(e_in[c] / m - (d_sum[c] / (2 * m)) ** 2 for c in d_sum)
n_comm = len(set(com))
print(f"社区数 = {n_comm}，模块度 Q = {Q:.4f}")

sizes = defaultdict(int)
for c in com:
    sizes[c] += 1
big_sizes = sorted(sizes.values(), reverse=True)
print("最大 10 个社区规模:", big_sizes[:10])

# ---------- 5. 社区构成与可疑社区 ----------
stats = defaultdict(lambda: [0, 0, 0, 0])   # size, illicit, licit, unknown
for i in range(N):
    s = stats[com[i]]
    s[0] += 1
    s[labels[i]] += 1

big = [(c, s[0], s[1], s[2], s[3]) for c, s in stats.items() if s[0] >= 50]
big.sort(key=lambda t: -t[2] / t[1])
print(f"\n规模 >= 50 的社区: {len(big)} 个，覆盖节点 {sum(t[1] for t in big)}")
print("非法比例最高的 10 个社区（规模>=50）:")
print(f"{'社区':>8} {'规模':>6} {'非法':>5} {'合法':>5} {'未知':>6} {'非法比例':>8}")
for c, sz, ill, lic, unk in big[:10]:
    print(f"{c:>8} {sz:>6} {ill:>5} {lic:>5} {unk:>6} {ill/sz:>8.3f}")

hi = [t for t in big if t[2] / t[1] >= 0.5]
print(f"\n非法比例 >= 50% 的社区: {len(hi)} 个，"
      f"覆盖节点 {sum(t[1] for t in hi)}，含非法交易 {sum(t[2] for t in hi)} 笔")
print(f"全部非法交易 {sum(1 for x in labels if x==1)} 笔，"
      f"其中 {sum(t[2] for t in hi)} 笔落在这些高危社区")

# ---------- 6. 写导入文件 ----------
with open(os.path.join(IMP, "txs_nodes_lpa.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "class", "community"])
    for i, n in enumerate(nodes):
        w.writerow([n, labels[i], com[i]])

with open(os.path.join(IMP, "txs_edges.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["source", "target"])
    w.writerows(edges)

with open(os.path.join(IMP, "txs_community.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["txId", "community"])
    for i, n in enumerate(nodes):
        w.writerow([n, com[i]])

for fn in ("txs_nodes_lpa.csv", "txs_edges.csv", "txs_community.csv"):
    p = os.path.join(IMP, fn)
    print(fn, os.path.getsize(p), "bytes")

print(f"\n总耗时 {time.time() - t0:.1f} 秒")
```

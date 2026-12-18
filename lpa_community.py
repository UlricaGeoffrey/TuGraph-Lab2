"""实验二：Elliptic++ 比特币交易网络的社区检测（标签传播 LPA）。

输入：txs_classes.csv、txs_edgelist.csv（来自 Elliptic++ Transactions Dataset）
输出：
  - 控制台：收敛轮数、社区数、模块度 Q、可疑社区排名
  - import/txs_nodes_lpa.csv  点表（id, class, community）
  - import/txs_edges.csv      边表（source, target）
  - import/txs_community.csv  社区结果（txId, community）
"""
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

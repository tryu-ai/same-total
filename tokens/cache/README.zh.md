# 同样命中 25%，都该写缓存吗？

[两种账单](https://tryu-ai.github.io/same-total/tokens/cache/zh/) · [切换工作量](https://tryu-ai.github.io/same-total/tokens/cache/zh/#study) · [编程任务合池](https://tryu-ai.github.io/same-total/tokens/cache/zh/#pool) · [本地检查](https://tryu-ai.github.io/same-total/tokens/cache/zh/#check) · [English](README.md)

[![固定输入、命中与写入量。开启写入的费用相对关闭，A 省 5%，B 贵 24.59%。](preview-zh.png)](https://tryu-ai.github.io/same-total/tokens/cache/zh/)

决定是否为新写入付费，要看它**额外换来多少读取**。禁用当轮写入时，已有前缀仍然可以命中。

## 两笔模拟账

构造两种任务。每种都有两次请求，各输入 16,384 个 token。写入开启时，第一次读取 0，第二次读取 8,192，假定合计写入 24,576。A 的第二次请求依赖第一次写入的共同前缀。B 的第二次请求用另一个前缀，同一项目的其他请求已经写过，外部请求费用在两侧固定且不计入这两笔。

| 折成原价输入 token | 开启写入 | 关闭写入 | 开相对关 |
|---|---:|---:|---:|
| [A · 关闭后读不到](https://tryu-ai.github.io/same-total/tokens/cache/zh/#cold-case) | 31,129.6 | 32,768 | −5.00% |
| [B · 关闭后仍全能读](https://tryu-ai.github.io/same-total/tokens/cache/zh/#warm-case) | 31,129.6 | 24,985.6 | +24.59% |

12 月 14 日核对的 [Google 12 月 11 日公告](https://ai.google.dev/gemini-api/docs/changelog)和[缓存说明](https://ai.google.dev/gemini-api/docs/caching)显示，Gemini Developer API 计划于 **2027 年 1 月 12 日**调整 Gemini 4 缓存。默认开启，符合条件的写入按基础输入价 1.25 倍计，读取仍为 0.05 倍，普通未命中且未写入为 1 倍。写入后默认至少五分钟具备享受折扣的资格。这些规则仍可能变动。

- Interactions 的 `cache_control={"mode": "off"}` 只对当轮禁用新写入，后续轮次不继承。参数能提前传，待付费写入开始生效。`store=False` 管会话存储，不能代替这个开关。
- 不含暂未纳入此次调整的 Batch、较早型号、Vertex AI、订阅、输出、工具、存储、税费和合同折扣。页面按 Carbon、Neon、Hydrogen 付费 Standard 每百万输入 4、3、1.50 美元[原价](https://ai.google.dev/gemini-api/docs/pricing)展示。

设输入 I 固定。R 为开写入时的读取量，S 为关写入后的读取量，W 为新增写入量。费用按原价 token 折算，每个 token 只算一次。

```text
开 = I − 0.95R + 0.25W
关 = I − 0.95S
差 = 0.25W − 0.95(R − S)
开启更省的条件为 19(R − S) > 5W
```

写 24,576 个，至少多读 6,468 个才省钱。R 为 8,192 时，S 为 1,724 还有节省，1,725 就转贵。现实前缀可能逐块变化。常见的 5/24 命中率分界只适用于 S 为零且所有输入都非读即写的特殊情况。

## 本机怎么用

直接打开[独立中文页](zh/index.html)。可断网，页面加载后无主动网络请求。打开外部链接或换语言会跳转。汇总及打印包含用量和金额，分享前检查页眉页脚。

1. 固定任务、模型、计费层和时序。每次文本请求一行，重试也计。开启写入的 CSV 必选。关闭写入的对照 CSV 可选，行序和逐行输入量要相同，任务内容和初始缓存仍须单独核对。不要让两轮互相预热。若请求量或交付质量也发生变化，另看[每次按时合格的成本](../switch/README.zh.md)。
2. 两列 `input,cached` 分别填含命中的输入和其中的缓存读取数。[Interactions](https://ai.google.dev/api/interactions) 对应 `total_input_tokens` 和 `total_cached_tokens`。[GenerateContent](https://ai.google.dev/api/generate-content) 对应 `promptTokenCount` 和 `cachedContentTokenCount`。只用已核实的数字。缺失要先查明，不上传提示、真实标识或凭证。
3. 缺关闭组时，暂设已有读取能留下零到全部。若关闭组实测更高，也可以直接填。缺写入量时，下界取零，上界暂取达到 4,096 输入门槛的请求中未命中的总量。手填只给总数时，上限放宽到所有未命中。宽松边界不保证每种组合都能实现。读取量无法单独识别计费写入。如果区间跨零，先找缺的数据。

表头和列顺序固定。UTF-8，逗号分隔，不要空行、引号、符号、前导零和千位分隔符。每份至多 4,000,000 字节、20 万行，每次输入 1 至 2,000,000，命中不能大于输入。试算拒绝未满 4,096 却有读取的行。范围校验不等于服务可接受该长度。

```sh
python3 review.py examples/twins.csv
python3 review.py examples/twins.csv --off examples/cold-off.csv --writes 24576
python3 review.py examples/twins.csv --off examples/warm-off.csv --writes 24576
```

本机脚本只需 Python 3.11 或更新版本。JSON 内以 `20` 结尾的费用字段除以 20 得原价输入 token 等价量，再乘每百万价格除以一百万得美元。差额为负代表开写入更便宜。无写入加价的参考列固定命中量，没有预测切换后会命中多少。

## 什么时候等一次更合算

使用别的模型留下的两套公开序列，按计划规则模拟输入费用。**没有调用 Gemini，没有观察 Gemini 实际账单。** 默认、等一次、已知末次、全冷四种策略分别重算后续读取。主设置要求前缀连续匹配至少 4,096 个 token。前一个请求须在本次开始前完成，间隔大于零且不超过 300 秒。在此窗口内理想留存，读取能刷新。默认写全部合格未命中部分。等一次要求此前先有符合条件的相同前缀，即使先前没写入。已知末次只跳过每条路线最后一次写入，现实中可能无法提前知道。全冷从空缓存开始，一直不写。

| 样本 | 请求数 | 默认相对全冷 | 等一次相对默认 | 等一次更省 / 更贵 / 持平的组数 |
|---|---:|---:|---:|---:|
| FreeInference | 1,186,582 | −89.33% | +25.02% | 309 / 11,653 / 40 |
| 百炼聊天 | 43,058 | −11.13% | +4.43% | 2,600 / 1,404 / 19,097 |
| 编程 | 43,011 | −1.02% | −6.91% | 12,950 / 2,112 / 11,344 |
| 推理 | 10,812 | +2.81% | −8.88% | 2,191 / 216 / 7,205 |
| API | 172,800 | +3.78% | −3.64% | 3,216 / 0 / 169,584 |

- [主计划](study/plan.md) · [119 份输入校验表](study/sources.json) · [全部统计](study/results.json)。16 周的 12,002 个会话。没有单请求会话，8,708 个有 20 次以上。只在同一会话、提供方和模型内共享。保留所有外层请求，用 o200k_base 完整 16-token 块，共 202,923,084,000 个 token。周间不相连，会话可能切断。此口径和[千问换价](../README.zh.md)里的服务方上报用量不同。
- 等一次少写 1,104,495,568 个，却少读 5,995,210,416 个。16 周分别算都更贵。若窗口换为 60 秒或 900 秒，则贵 34.64% 或 16.46%。若保持 300 秒、把门槛调至 8,192，则贵 25.23%。主设置下即使先知道最后一轮，少写 372,906,736 个，输入费也只少 0.43%。
- 见[后加的方案](study/followup.md)和[第二套结果](study/transfer.json)。发现第一批没有单请求会话后才追加。百炼四个短窗口按父子关系划成请求树。缺真实完成时间，暂设到达后五秒可用，另算零和三十秒。末块不完整则去掉。API 每条都是根，限定树内共享天然无复用。编程样本若虚构全体共享，等待会从省 6.91% 变为贵 3.99%。不主张或假定现实中能跨客户、跨项目共享。
- 数据、分词、时钟、接纳策略和容量都可能改变结论。方案只有本机校验，无独立预注册。没有验证实付、性能、吞吐或采纳。四份完整文件共 92 会话、7,274 请求由另一程序复算。第二套数据四个样本各四种设置也由不同算法复算。[命令及依赖](README.md#reproduction)。

[FreeInference 固定版本](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1)来自 William Nixon、Muxin Tian、Yunjia Zheng、Haryadi S. Gunawi 和 Juncheng Yang（2026）。[论文](https://arxiv.org/abs/2612.11778) · [相关研究](https://arxiv.org/abs/2608.13573)。新计算的回放汇总按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 分享。[Qwen-Bailian](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912) 样本按 Apache 2.0。未附任何提示、块标识、账号或原始请求。[项目声明](../../NOTICE)。

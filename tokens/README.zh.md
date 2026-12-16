# 同样命中 20%，换模型贵还是省？

[滑动命中比例](https://tryu-ai.github.io/same-total/tokens/zh/) · [用自己的数字复核](https://tryu-ai.github.io/same-total/tokens/zh/#check) · [试跑验收](https://tryu-ai.github.io/same-total/tokens/zh/#pilot) · [English](README.md)

**[这笔 47.50 美元，谁付大头？](https://tryu-ai.github.io/same-total/tokens/assign/zh/)** 甲用了 1,500 万个 token，可能承担 3 美元，也可能是 37.50 美元。用[两张汇总表](https://tryu-ai.github.io/same-total/tokens/assign/zh/#checker)找出补哪一格能缩小范围。[16 周公开请求复算](https://tryu-ai.github.io/same-total/tokens/assign/zh/#weeks)

**[Gemini 4 · 五次都答对，几次赶得上？](https://tryu-ai.github.io/same-total/tokens/switch/zh/)**　同一题重复十次，400 秒时按更新时间算是 1 比 3，按程序查到的时间算是 1 比 1。[看六个配对任务](https://tryu-ai.github.io/same-total/tokens/switch/zh/#demo-10000) · [本地验收](https://tryu-ai.github.io/same-total/tokens/switch/zh/#check) · [样本与局限](switch/README.zh.md)

**[Gemini 4 · 同样命中 25%，都该写缓存吗？](https://tryu-ai.github.io/same-total/tokens/cache/zh/)**　用两组公开请求回放。编程样本改一个共享假设，等待策略相对默认从省 6.91% 变为贵 3.99%。[自己试](https://tryu-ai.github.io/same-total/tokens/cache/zh/#check) · [研究与局限](cache/README.zh.md)

**[单次更贵，一周反而省钱？](https://tryu-ai.github.io/same-total/tokens/week/zh/)**　16 周公开请求中，单次费用与每个活跃账号周费用有 5 次反向变化。[固定同一批账号](https://tryu-ai.github.io/same-total/tokens/week/zh/#both) · [四行复核](https://tryu-ai.github.io/same-total/tokens/week/zh/#check) · [本地处理 Copilot AI 积分](week/README.zh.md)

把命中优先分给较短请求，模拟费用上涨 **12.78%**。优先分给较长请求，费用下降 **5.46%**。两次试算每周的输入量、输出量和命中总数分别相同。还缺的数是**有多少个命中的输入 token 来自输入长度超过 256,000 的请求**。

[![固定用量下，缓存命中的分布会改变费用的涨跌方向](preview-zh.png)](https://tryu-ai.github.io/same-total/tokens/zh/)

## 这次算哪两个型号

[阿里云 2026 年 11 月 30 日的公告](https://www.aliyun.com/notice/118917)把 `qwen-plus-2025-12-01` 列入下线计划，推荐替换为 `qwen3.7-plus`。按[下线计划](https://help.aliyun.com/zh/model-studio/model-depreciation)，2026 年 12 月 30 日停止新购，2027 年 3 月 1 日停止服务。服务形态、地域和实际生效时间以最新公告及账号为准。

本页在 2026 年 12 月 14 日核对[百炼价格表](https://help.aliyun.com/zh/model-studio/model-pricing)。只取华北 2（北京）、非思考、实时推理、每百万 token 人民币原价。每次请求用输入长度选档，整个输入和整个输出都按这一档的价格算。1K 指 1,000。

| 单次总输入 | 旧快照输入 / 输出 | 新型号输入 / 输出 | 新型号隐式命中 |
|---|---:|---:|---:|
| 1 至 128,000 | 0.8 / 2 | 2 / 8 | 0.4 |
| 128,001 至 256,000 | 2.4 / 20 | 2 / 8 | 0.4 |
| 256,001 至 1,000,000 | 4.8 / 48 | 6 / 24 | 1.2 |

[旧快照](https://help.aliyun.com/zh/model-studio/qwen-plus)与滚动别名 `qwen-plus` 对缓存的支持不同。若旧服务使用缓存或折扣，请在页面填**同一批调用**实际输入和输出的费用。新型号的[隐式缓存价格](https://help.aliyun.com/zh/model-studio/qwen3-7-plus)与[命中机制](https://help.aliyun.com/zh/model-studio/context-cache)另查。这里把优惠和缓存分开试算，不假定两者叠加。批量、显式缓存、赠送额度、包年套餐、工具费用、税费及结算舍入另核。

## 三分钟复核

1. 先点「交换回答」。两个请求分别输入 128,000 和 128,001 个 token，回答长度分别为 12,000 和 1,000。交换回答后，连输入、输出各自的分布都没变。按八折试算，新费用都约 0.493 元，旧费用却从约 0.454 变为 0.652 元。这个例子是构造的。
2. 从日志只保留 `prompt_tokens,completion_tokens` 两列整数。按同地域、同型号、同模式、同一计费周期分开。每次计费调用一行，含重试和零输出。输入用包含命中部分的总数。不要贴原始对话、客户标识、密钥或商业条款。浏览器版可直接打开 [zh/index.html](zh/index.html)，加载后不主动联网。单文件上限为 4 MB 和 20 万行。也可以先在本机汇总，再粘贴三行数据。
3. 若选「原价与隐式缓存」，先填新型号的命中 token 总数。若缺长输入档命中数，先看区间。若区间跨过零，拿到那一项再作判断。下载的汇总只有档位、次数、输入和输出，不含任何单行及缓存明细。打印复核单会出现汇总金额和试算条件，请自行保管。

```sh
python3 summarize.py examples/boundary.csv > bands.csv
```

[逐次样例](examples/boundary.csv) · [汇总结果](examples/summary.csv)。本机脚本仅需 Python 3.11 或更新版本。固定表头，逗号分隔，UTF-8 纯数字，无引号、千位分隔符或多余字段。遇到不合规记录会中止。每条输入为 1 至 1,000,000，输出为 0 至 1,000,000。每份汇总最多 10 亿次。计价范围不能代替实际模型长度校验。三行数据只对这些固定边界足够，新增边界要从逐次记录重算。

上线前请核对[账单详情](https://help.aliyun.com/zh/model-studio/bill-query-and-cost-management)。两边跑同一批任务、用相同通过标准。失败、重试和工具调用都计入总成本。分母是合格任务，另看旧版独有的成功任务。页面演示的 100 个任务为虚构，不能拿来给模型排名。

## 复算公开负载

采用 FreeInference 的 16 周外层请求长度。下表先逐周估算再加总。左列方法用每周平均输入长度给当周所有调用定同一档，右列逐次选档。各列分别对比自己估出的旧金额，先加总后算百分比。

| 试算条件 | 按周平均估 | 逐次计价 | 判断升降相反的周数 |
|---|---:|---:|---:|
| 新型号原价，无缓存 | −13.09% | +22.27% | 9 / 16 |
| 新型号按原价八折，无缓存 | −30.48% | −2.18% | 0 / 16 |

账面保本价约为新型号原价的 81.78%。这里没有验证某个账号享有折扣。计数和定价都是公开材料，试算没有发出模型请求。换模型会改变分词、输出长度、调用次数和成功率。这个样本不能代表整个行业，也不能据此认定任何一方多收费。

- 12,002 个外层会话，1,186,582 条外层请求，4 条不符合计数要求，325 条超出价表，主表保留 1,186,253 条。加入 35,617 条嵌套请求后，原价方向错判为 8 周。额外限制输入上限 990,000、输出上限 32,768 和合计上限 1,000,000，外层保留 1,186,065 条，方向错判仍为 9 周。
- 另取四组百炼公开样本，共 269,681 条，均在最低档。这里直接按平均长度估就能算对。16 周外层记录里，只重排回答长度，没有一周能改变新旧原价高低关系。
- 20% 命中是事后增加的压力测试。每周分别把输入总数乘 20% 并四舍五入，再用各档的 token 数作为容量上限。合计 41,773,159,626 个命中，至少 28,109,060,951 个要来自长输入，原价试算才不更贵。真实前缀、时序和过期会限制命中，不能假设能自由分配。
- [原方案](study/plan.md)比较两张历史价表。[增补方案](study/migration.md)在计算前加入官方推荐替代型号。两者只有本机校验值。[逐周结果](study/workloads.csv) · [缓存边界](study/cache.csv) · [复算命令及字段](README.md#reproduce-the-counts)。

## 出处

William Nixon、Muxin Tian、Yunjia Zheng、Haryadi S. Gunawi、Juncheng Yang（2026）。[FreeInference 固定版本](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1) · [研究](https://arxiv.org/abs/2612.11778) · [相关研究](https://arxiv.org/abs/2608.13573) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。只取长度，筛选、分档、汇总并按假设价格复算。对照样本来自 [Qwen-Bailian](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912)，Apache 2.0。独立项目，价格和推荐源自各自发布方。参见[来源与许可](../NOTICE)。

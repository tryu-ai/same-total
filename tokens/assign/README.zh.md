# 这笔 47.50 美元，谁付大头？

[动手分一次](https://tryu-ai.github.io/same-total/tokens/assign/zh/) · [用自己的两张表复算](https://tryu-ai.github.io/same-total/tokens/assign/zh/#checker) · [16 周对照](https://tryu-ai.github.io/same-total/tokens/assign/zh/#weeks) · [English](README.md)

[![甲用掉 1,500 万个 token，能分到 3 美元，也能分到 37.50 美元。](preview-zh.png)](https://tryu-ai.github.io/same-total/tokens/assign/zh/)

[FOCUS 1.5 的这张示例账单](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/blob/09d09ab07fbbb098eea09452222154c5d14eb407/specification/data/ai_model_billing/cached_tokens_via_csp_marketplace.csv)中，两行有相同的调用主体和凭据。读缓存 5,000 万个 token，费用 10 美元。写缓存 1,500 万个，费用 37.50 美元。我们设想网关后面有两个团队，甲用了 1,500 万，乙用了 5,000 万。下面三种分法都满足这些数字。

| 甲写入 | 甲读取 | 甲承担 | 乙承担 | 谁付得多 |
|---:|---:|---:|---:|:---|
| 0 | 1,500 万 | $3.00 | $44.50 | 乙 |
| 1,200 万 | 300 万 | $30.60 | $16.90 | 甲 |
| 1,500 万 | 0 | $37.50 | $10.00 | 甲 |

双方可以约定按总量分摊，甲承担 10.96 美元。要按读写用量逐项计费，每把 100 万个读取换成写入，甲就在 3 美元的基础上多承担 2.30 美元。只需补到甲写了多少，就能确定两队的费用。[发起请求的一方与最终受益者](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/blob/09d09ab07fbbb098eea09452222154c5d14eb407/specification/appendix/requester_attribution.md)有时并不相同。

## 一分钟试用

1. 打开[本地复核](https://tryu-ai.github.io/same-total/tokens/assign/zh/#checker)。也可以下载[中文单页](zh/index.html)后断网使用。无需注册或密钥。
2. 点「漏记用量」。只少一个 token 就会暂停计算。再点「只知总量」，在 A · write 下填 `12000000`，看看两张表，然后撤销。「三个团队」可以试试补齐第三方记录有何影响。
3. A 表[每个计量项一行](samples/bill.csv)，B 表[每个团队一行](samples/teams.csv)。B 表中已知的用量可以另加同名列，未知留空，确认没有用量才填 0。[补一格](samples/detail.csv)就能算准这个例子。
4. 点团队代号查看两种完整方案。CSV 包含各团队独立的范围，不能把最高值相加。JSON 包含所选团队的上下界方案和精确分数。下载结果保留代号和数字，请自行保管。公开反馈请使用虚构数据。

同一组要有相同的账期、币种、凭据范围、模型、费用口径和可用计量项。先分开不同的价格档次。每项费用在该项所有 token 中按相同单价摊开。席位、税费、抵扣、缓存存储和预购另算。核对重试、抽样、延迟出账和时区。总量相等仍可能有互相抵消的漏记与重复。输出是这些条件下可能的分配，实际收费需核对约定和真实明细。

## 直接从计数生成团队表

浏览器和 Node 共用[计算代码](src/ledger.js)。命令行用 Node.js 20 以上，两个预处理脚本只用 Python 3.10 以上的标准库。文件留在本机。

```sh
node check.cjs samples/bill.csv samples/teams.csv
node check.cjs samples/bill.csv samples/teams.csv May A
python3 usage.py samples/responses.ndjson samples/usage-bill.csv --schema responses --out from-a.csv
python3 usage.py samples/messages.ndjson samples/usage-bill.csv --schema messages --out from-b.csv
cmp from-a.csv from-b.csv
node check.cjs samples/usage-bill.csv from-a.csv
```

两份示例是同一组虚构用量，分别采用 [Responses](https://developers.openai.com/api/docs/guides/prompt-caching) 和 [Messages](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) 的字段。前者从输入总数扣掉缓存读取、写入，得到普通输入。后者的输入字段已经是普通输入。写入再按时长拆开后，小计之和应等于写入量。两份文件得到相同结果，甲用 17,000 个 token，承担 $0.2495，乙用 28,000 个，承担 $0.2225。费用只供演示。

如有符合示例字段的 FOCUS 1.5 CSV，可用 `python3 focus.py export.csv --basis effective --out local-result` 转为 A 表。用 `billed` 则看出账金额。请核对新目录的 `links.csv` 对应原始行号和 `apart.csv` 单列费用。不要混用两种口径。10 份官方示例的 33 行中，31 行按 token 计量，另有一行预购、一行按时长计费的缓存存储。[格式和使用边界](FILES.md)

## 如果只能多记一项

从 [FreeInference](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1) 的 1,186,582 次外层调用中，排除长度缺失或超出范围的 329 次、缓存计数不可用的 56,257 次，保留 1,129,996 次。把每个匿名标识当成项目，按周独立计算，共 928 个项目周。这里的缓存读取视为输入总数的一部分，暂不单计缓存写入费和存储费。与开头两行读写账单是两个独立例子。

多记的一项按用量逐项收费，其余按剩余 token 比例平摊。拿每个项目每周的估算与三项齐全的结果相比，取差额绝对值，加总后除以二以免重复计算同一笔转移，再除以全部模拟费用。下表是改用完整明细后，在项目间重新分配的费用占比。

| 模拟单价比，未命中输入 / 读取 / 输出 | 只留总量 | 多记未命中 | 多记读取 | 多记输出 |
|---|---:|---:|---:|---:|
| 10 / 1 / 50 | 5.82% | 2.33% | **2.07%** | 4.41% |
| 10 / 1 / 20 | 5.15% | 0.96% | **0.55%** | 4.69% |
| 10 / 5 / 50 | 1.01% | 0.55% | **0.53%** | 0.63% |
| 10 / 10 / 50 | 0.25% | 0.25% | 0.27% | **0.00%** |
| 10 / 10 / 10 | 0% | 0% | 0% | 0% |

第一组单价下，读取有 10 周最接近完整计费，去掉任意一周后合计结果仍最优。有两周多记输出反而让这种近似的偏差更大。读取和普通输入同价时，只补输出就足够。这个样本缓存占比很高，混合了不同模型、账户和提供方。单价和分组规则都是假设，没观测实际支付或节省金额。工具给某个团队推荐字段时，按最不利读数下剩余范围的上界来选，不依赖历史比例。

[预先写下的计算口径](study/plan.md) · [全部结果](study/trace.json) · [独立复核](tests/replay_audit.py) · [算法、推导与测试](METHOD.md)

## 署名和许可

示例账单及汇总数字改编自 FOCUS 1.5，© Joint Development Foundation Projects, LLC, FinOps Open Cost and Usage Specification (FOCUS) Series 及其贡献者。逐周汇总改算自 William Nixon、Muxin Tian、Yunjia Zheng、Haryadi S. Gunawi 和 Juncheng Yang（2026）。两项资料均采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目精简字段、增加模拟团队、筛选并重组计数、应用假设价格。详见 [NOTICE](../../NOTICE)。原始代码采用 [Apache 2.0](../../LICENSE)。

# 单次更贵，一周反而省钱？

[逐周看 15 次比较](https://tryu-ai.github.io/same-total/tokens/week/zh/) · [只看同一批账号](https://tryu-ai.github.io/same-total/tokens/week/zh/#both) · [导入自己的汇总](https://tryu-ai.github.io/same-total/tokens/week/zh/#check) · [English](README.md)

[![第一对反向周。单次费用上升，每个活跃账号的周费用下降](preview-zh.png)](https://tryu-ai.github.io/same-total/tokens/week/zh/)

每周复核 AI 费用时，先准备四行数字。前两行看全部账号，后两行只看**两周都出现的账号**。工具给出总量、单位消耗和每个账号的变化，还可以试算下周预算、打印一页复核单。[下载单个网页](https://raw.githubusercontent.com/tryu-ai/same-total/main/tokens/week/zh/index.html)后可以离线使用。直接填表无需安装软件或连接 API。

## 先做一个决定

取 2026 年 6 月 14 日和 21 日开始的两周。把两周的公开请求长度套进同一张北京价表。下表金额为人民币试算值。

| 统计范围 | 第一周账号数 | 第二周账号数 | 第一周每账号金额 | 第二周每账号金额 | 变化 |
|---|---:|---:|---:|---:|---:|
| 全部活跃账号 | 23 | 50 | 254.73 | 177.22 | −30.43% |
| 两周都有记录 | 19 | 19 | 305.84 | 324.63 | +6.14% |

要给老账号下调预算吗？19 个共同账号的请求从 35,177 次升至 40,854 次。组内单次费用下降 8.61%，每账号费用却涨了。11 对符合展示条件的相邻周里，**仅这 1 对**出现全体与共同组均值反向。这说明为什么值得多看一行，无法推断其他团队出现这种情况的概率。[Airbnb 与 AWS 的案例](https://aws.amazon.com/blogs/machine-learning/how-airbnb-uses-cost-per-task-to-operate-coding-agents-on-amazon-bedrock/)另有真实上线观察。本页数据没有真实切换。

## 在自己的设备上复核

只用获准处理的文件和可信设备。网页只读取很小的**汇总** CSV，无上传、分析脚本或自动保存。浏览器扩展、同步、打印服务和另存文件由设备环境决定。小组汇总也可能识别个人，请勿把数字发到公开仓库。

1. 取两个完整、范围可比的七天窗口，统一账号标识、币种或积分口径，保持重试计数方式一致。没有共同组数据就取消勾选，只填前两行。两周总数推不出交集。
2. 如果已有明细，在本机用 Python 3.11 以上版本的标准库运行 [prep.py](prep.py)。下面命令在当前目录执行，全部示例均为虚构。使用未占用的输出文件名。无需 API 或任何凭证。

```sh
python3 prep.py calls examples/first.csv examples/second.csv > my-calls.csv
cmp my-calls.csv examples/money.csv
python3 prep.py copilot 2026-09-14 examples/sample.ndjson > my-credits.csv
cmp my-credits.csv examples/credits.csv
```

3. 在网页导入生成的汇总 CSV。若总额上涨、每账号均值下降，先分开看账号构成与频率。判断是否划算还需要核对任务类型和[每件合格工作的成本](https://tryu-ai.github.io/same-total/tokens/zh/#pilot)。一周没出现不能据此认定流失。

**请求表**　每周一个 CSV，表头为 `tag,calls,amount`。每个有调用的账号一行，不加引号。用 1 至 64 位匿名编号，区分大小写，字母或数字开头，后面还可含短横线和下划线。调用数至少为 1，金额非负。

**GitHub Copilot**　用同一企业或组织逐人逐日的完整 NDJSON 导出。输入所选 14 天首日和所有分片，可以用一份 `*-users-28-day` 报表，或刚好覆盖这 14 天的 `*-users-1-day` 报表。任一天完全没有记录，即便确实无人使用，脚本也会停下。若每一天都有部分数据，程序无法发现所有漏片。请先核实文件清单、积分覆盖与时区。

脚本在同一 `enterprise_id` 和适用的 `organization_id` 下按数值型 `user_id` 和日期分组，只输出汇总。每个有记录的账号每天计一个账号日，`ai_credits_used` 为零的记录也算。两列含义分别是**报告中的账号日与消耗的 AI 积分**。无法从中推出请求数、购买席位、超额扣费、任务价值或应付金额。适配器仅用虚构记录测试。参考[字段定义](https://docs.github.com/en/copilot/reference/copilot-usage-metrics/metrics-api-fields)、[结构样例](https://docs.github.com/en/copilot/reference/copilot-usage-metrics/example-schema)和[报表接口](https://docs.github.com/en/rest/copilot/copilot-usage-metrics)。

**限制**　每个请求文件或所有 NDJSON 合计最多 512 MiB、200 万行含表头，单行不超过 8 MiB。记录多时内存用量也会增加。网页只接受不超过 2,048 字节的 UTF-8 汇总，表头必须是 `measure,group,accounts,units,amount`。按[金额](examples/money.csv)或[积分](examples/credits.csv)样例的行序填写。共同组两行可同时省略，确认没有交集则两行均填零。每项最多 10¹²，金额可有 12 位小数，不加符号、千分位、指数或前导零。每个有记录的账号每周贡献 1 至 7 个账号日。

## 看懂三种分解

- 每账号消耗等于每账号单位数乘以每单位消耗。比较两周时，两个比率相乘。只把变化百分比相加会漏掉交互项。
- 总额变化等于共同组的金额变化，加上仅第二周出现的账号金额，再减去仅第一周出现的账号金额。
- 另一种分解依次替换账号数、每账号单位数和每单位消耗。替换顺序会改变交互部分的分配。程序用定点整数和交叉乘积，展示时再舍入。
- 下周维持第二周每单位消耗与每账号频率时，可算同样强度的预计总额。预算除以单位消耗向下取整给出用量上限。积分模式还受每账号最多七天限制。若第二周单位消耗为零，不反推上限。阶梯价、权益和固定费用要另算，实际使用强度也可能变化。

## 有多少次反向？

[FreeInference 公开记录](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1)共 12,002 个外层会话行、267 个账号标识，保留 1,186,253 次合格外层调用。每周至少一次合格请求计为活跃。比较 16 周内全部 15 对相邻周，每对两边始终用**同一张价表**。R 为 `qwen3.7-plus`，A 为 `qwen-plus-2025-12-01`。采用 2026 年 12 月 14 日核读的[北京实时非思考价格](https://help.aliyun.com/zh/model-studio/model-pricing)，不计折扣和缓存。[计价和筛选规则](../README.zh.md)与前篇一致。

| 与每次请求费用方向相反的指标 | R | A |
|---|---:|---:|
| 每个活跃账号的周费用 | 5 / 15 | 6 / 15 |
| 每周各去掉费用最高的账号后，再算上项 | 3 / 15 | 4 / 15 |
| 每会话费用 | 2 / 15 | 1 / 15 |
| 当周总额 | 5 / 15 | 4 / 15 |
| 只取共同账号数达标的周对，仍看各周全体活跃账号 | 2 / 11 | 3 / 11 |
| 在同样 11 对中，两项指标都只看共同账号 | 1 / 11 | 0 / 11 |

R 的 5 次反向中有 3 次单次变便宜、每账号变贵。最早一对是 5 月 24 日到 5 月 31 日，情况相反。该对共同账号少于 10 个，未展示交集结果。若要求两项都至少变化 1% 或 5%，R 在原来 15 对里分别剩 3 对或 1 对。这两个门槛是在看到结果后加的。按前篇更严格的长度上限复算，表内次数保持不变。[分析计划](../study/week-plan.md)在前篇定价分析后、本次账号比较前于本机写定。校验值没有独立时间戳。

原网关 1,130,000 次调用有缓存字段，其中 1,129,996 次的数值落在有效范围内。这个字段不能证明换价表后仍能命中。一个账号可能多人共用，周界也可能拆开会话。相邻比较共享周次。真实换型会影响长度、重试、分词和行为。本次没有测量质量、实付或因果效应。

## 复现

在当前目录运行。构建使用 Python 3.12 以上，算术测试使用 Node 20 以上。可选浏览器测试使用 Playwright 和 Chromium，安装了 Chrome 可加 `--channel chrome`。第二组命令使用[固定版本依赖](../study/requirements.txt)，选择仓库外的全新数据目录。

```sh
python3 build.py --check
python3 tests/check_prep.py
node tests/arithmetic.cjs
python3 tests/browser.py
```

```sh
python3 -m pip install -r ../study/requirements.txt
python3 ../study/fetch.py ../../../public-traces
python3 ../study/weeks.py ../../../public-traces --out ../../../weekly-replay
python3 ../study/audit_weeks.py ../../../public-traces --study ../../../weekly-replay
cmp ../study/weeks.csv ../../../weekly-replay/weeks.csv
cmp ../study/weeks.json ../../../weekly-replay/weeks.json
```

[逐周表](../study/weeks.csv)单位为元。[配对结果](../study/weeks.json)的 `e7` 为千万分之一元。独立 DuckDB 查询从公开源文件重新统计，不输出账号标识。

原创代码采用 [Apache 2.0](../../LICENSE)。汇总表和回放图根据 William Nixon、Muxin Tian、Yunjia Zheng、Haryadi S. Gunawi 与 Juncheng Yang 在 2026 年发布的 FreeInference 数据重新计算，适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[NOTICE](../../NOTICE)列出来源和改动。独立研究，未获作者、GitHub 或云服务方背书。

# 五次都答对，几次赶得上？

[拖动交付线](https://tryu-ai.github.io/same-total/tokens/switch/zh/) · [换成服务端时间](https://tryu-ai.github.io/same-total/tokens/switch/zh/#update-400) · [六个配对任务](https://tryu-ai.github.io/same-total/tokens/switch/zh/#demo-10000) · [导入 CSV](https://tryu-ai.github.io/same-total/tokens/switch/zh/#check) · [English](README.md)

[![同样十份答案，两种时钟](preview-zh.png)](https://tryu-ai.github.io/same-total/tokens/switch/zh/)

同一道数独，两款模型各做五次，最后都答对了。以 400 秒为限，按服务端更新时间算，Argon 赶上 1 次，Carbon 赶上 3 次。按程序第一次查到结果的时间算，各 1 次。移到 420 秒，两种计时又都变成 2 比 3。

[Google 公告](https://ai.google.dev/gemini-api/docs/changelog)称，2026 年 12 月 15 日起，`gemini-4-argon` 请求将自动路由至 `gemini-4-carbon`。保留此前的旧记录。切换后同时请求这两个名字，不能还原旧模型的表现。另存实际响应版本、运行时间、思考档位、输出上限、超时与重试策略。参见[迁移说明](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-carbon#migrate-from-gemini-4-argon)。

## 先试六个虚构任务

打开[独立网页](zh/index.html)，可断网使用。没有统计代码，也不用密钥。换语言和打开链接会跳转。下载汇总和打印前自行核对页眉、页脚及金额是否适合外发。

1. [这批虚构记录](examples/attempts.csv)切换后总费用降了 5.46%。要求 10 秒内交付，每次按时合格的成本反而多 26.06%。把期限放到 12 秒，双方都交付 4 个。展开「在本机查看任务序号」，会发现丢了 2、6，补回 4、5。
2. 对自己的任务，先定好期限和合格标准，给同一批任务编一套数字序号。正确但迟到的仍填 `ok=1`，失败填 0。拖动交付线只重算合格数，费用保持不变。若真正改了超时、取消或重试策略，需要另测。
3. 屏幕可查看每类最多 50 个变动序号。JSON 汇总和打印页不含这些序号、原始记录及上传文件名，仍含业务统计和费用。

```text
run,task,attempt,elapsed_ms,input,cached,output,thinking,ok
before,1,1,5600,8192,4096,650,600,1
after,1,1,4500,8192,4096,530,500,1
```

- 一个 UTF-8 CSV 放两轮，固定九列，不含引号、空格、空行、前导零、千位分隔符。上限 4,000,000 字节、10 万条尝试。第一列用 `before` 或 `after`，两边的任务集合必须相同。序号 1 至 99,999,999。每个任务的尝试从 1 连续递增，上限 1,000。
- `elapsed_ms` 为任务首次发出起的累计毫秒，含等待和重试，范围 0 至 86,400,000，不能倒退。恰好踩线算通过。按时间顺序记录每次计费尝试，第一次合格后停止。并行重试需另算。
- 每次输入 1 至 2,000,000 个 token，包含命中数。另三项 0 至 2,000,000。输出不含思考，合格时输出必须大于零。限制用于保护计算，未校验模型实际上下文长度。不要把未知的费用记为零。系统无法发现两轮共同漏掉的任务、未记录的重试、验收差异或版本变动。
- 只放数字和分组名。勿放密钥、原始回答、真实身份标识、完整响应。另有[144 道推理题](https://github.com/tryu-ai/one-more-number/blob/main/bench/requests.jsonl)，可用 1 起的行号作两轮的任务序号。[题组判分](https://tryu-ai.github.io/one-more-number/zh/lab/#score)需要单独进行。

## 本地处理元数据

Python 3.11 以上，无第三方依赖。按[虚构样例](examples/attempts.ndjson)每行只保留 `run, task, attempt, elapsed_ms, ok` 及一组六个用量字段。示例演示两种转换方式，实际对比时请固定服务层和接口。字段对照见[英文表](README.md#prepare-numeric-records-locally)、[Interactions](https://ai.google.dev/api/interactions) 和 [GenerateContent](https://ai.google.dev/api/generate-content)。

```sh
python3 prep.py examples/attempts.ndjson > paired.csv
python3 prep.py examples/attempts.ndjson --deadline-ms 10000
```

先确认输入包括命中，且总数等于输入、可见输出与思考之和。只计算普通文本，工具用量必须为零。缺字段请回源核实。多轮滚动累计、流式重复上报、混合服务层、批量、折扣、税费及赠送额度都在本次计算之外。

## 计价与复算

两款模型的优惠期均在 11 月 30 日结束。按 12 月 14 日[Standard 价格](https://ai.google.dev/gemini-api/docs/pricing)试算，每百万 token 的美元原价分别为普通输入 4、命中读取 0.20、含思考输出 20。未计入计划于 2027 年 1 月 12 日生效的[写入加价](https://ai.google.dev/gemini-api/docs/caching)。JSON 内 `total_units` 和 `thinking_units` 各除以一千万得美元。保留所有调用费用，除以按时合格任务数。分母为零时单位成本无定义。若第一轮有按时合格，第二轮要追平单位成本，至少要交付「第二轮总费 × 第一轮按时合格数 ÷ 第一轮总费」向上取整。费用固定，不保证补得回来。

[原始实验](https://github.com/gnana70/gemini-4-carbon-sudoku-test/tree/2bcf78f8a0d7dab5d4dc1fffb2ca9487533e0492)由 gnana70 在 11 月 10 日用高思考档后台调用完成。[MIT 许可](LICENSE-source) · [原始文件校验表](source.json) · [十条数值与完整区间](observed.json)。本项目独立求解 24 个提示数的唯一解，核验行、列、宫、题面和十份回答，交叉检查各项 token 与原试算金额，再按 12 月原价折算。未重新发出模型请求，未附完整回答或交互 ID。

| 五次合计 | 输入 | 可见输出 | 思考 | 更新与查到的中位秒数 | 复算美元 |
|---|---:|---:|---:|---:|---:|
| Argon | 223,373 | 470 | 239,801 | 492.6 / 503.1 | 5.698912 |
| Carbon | 222,599 | 470 | 234,283 | 394.2 / 414.8 | 5.585456 |

400 秒是**事后挑的例子**。在 1 到 900 秒的全部整秒交付线里，换个计时口径有 110 个整秒会改变至少一边的次数。所有交付线重复使用同一组记录。服务端更新时间跨两台时钟且只有秒级精度，查到结果还取决于轮询。这些时间不能单独还原推理耗时。这是同一道题反复作答，不能当五组独立任务来算增减。[Plotly 的数据分析题](https://plotly.com/blog/gemini-4-carbon-plotly-data-analytics-bench/)测得 Carbon 中位耗时反而更长。两种工作量都不能外推到你的任务。

在 `tokens/switch` 目录下运行[复算命令](README.md#reproduce-the-public-example)，可指定原文件目录，只有明确带 `--fetch` 才会下载公开源文件。独立项目，见[项目声明](../../NOTICE)。

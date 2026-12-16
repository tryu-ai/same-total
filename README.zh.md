# Same Total · 两份结算单，总额一样

**两边都是 3 笔，净额都是 92.50 美元。付款明细也相同吗？**

[四道找不同](https://tryu-ai.github.io/same-total/#zh) · [核对两份表](https://tryu-ai.github.io/same-total/#check-zh) · [一亿笔合成实验](https://tryu-ai.github.io/same-total/#study-zh) · [English](README.md)

**[这笔 47.50 美元，谁付大头？](https://tryu-ai.github.io/same-total/tokens/assign/zh/)** 甲用了 1,500 万个 token，可能承担 3 美元，也可能是 37.50 美元。用[两张汇总表](https://tryu-ai.github.io/same-total/tokens/assign/zh/#checker)找出补哪一格能缩小范围。[16 周公开请求复算](https://tryu-ai.github.io/same-total/tokens/assign/zh/#weeks)

**[Gemini 4 · 五次都答对，几次赶得上？](https://tryu-ai.github.io/same-total/tokens/switch/zh/)**　同一题重复十次，400 秒时按更新时间算是 1 比 3，按程序查到的时间算是 1 比 1。[看六个配对任务](https://tryu-ai.github.io/same-total/tokens/switch/zh/#demo-10000) · [本地验收](https://tryu-ai.github.io/same-total/tokens/switch/zh/#check) · [样本与局限](tokens/switch/README.zh.md)

**[Gemini 4 · 同样命中 25%，都该写缓存吗？](https://tryu-ai.github.io/same-total/tokens/cache/zh/)**　用两组公开请求回放。编程样本改一个共享假设，等待策略相对默认从省 6.91% 变为贵 3.99%。[自己试](https://tryu-ai.github.io/same-total/tokens/cache/zh/#check) · [研究与局限](tokens/cache/README.zh.md)

**[单次更贵，一周反而省钱？](https://tryu-ai.github.io/same-total/tokens/week/zh/)**　16 周公开请求中，单次费用与每个活跃账号周费用有 5 次反向变化。[固定同一批账号](https://tryu-ai.github.io/same-total/tokens/week/zh/#both) · [四行复核](https://tryu-ai.github.io/same-total/tokens/week/zh/#check) · [本地处理 Copilot AI 积分](tokens/week/README.zh.md)

**[同样 20% 缓存命中，换型贵还是省？](https://tryu-ai.github.io/same-total/tokens/zh/)**　用 16 周公开请求长度试算两套千问价格。保持每周命中总量不变，费用变化可以从上涨 12.78% 变为下降 5.46%。[三行用量复算](https://tryu-ai.github.io/same-total/tokens/zh/#check) · [方法和局限](tokens/README.zh.md)

**[续费前，先对账](https://tryu-ai.github.io/same-total/renew/zh/)**　实收分成合计都是 350，为什么有两笔不同？换成退款后计费，再算需要多少新增销售额。可在本地打印复核单。[方法与边界](renew/README.zh.md)

## 先试虚构样本

把 [index.html](https://raw.githubusercontent.com/tryu-ai/same-total/main/index.html) 另存到本机，用现代浏览器打开，可断网运行。无需注册和上传。比较[样本 A](example-a.csv) 与[样本 B](example-b.csv)，六个批次与币种组合里，四组的合计和笔数都相同，逐笔看却不同。有两笔同额交易交换了结算批次，即使按流水号跨批汇总也会漏掉。

只适合**同一账户、同一时段、同一口径**的两份自动打款明细。例如报表转换前后，两份表都保留余额流水编号，每次余额变动占一行。银行入账、手动或即时打款、订单表、拆成多条会计分录的凭证不适用。两份表都可能有同一个错误。

## 运行

```sh
node same-total.cjs example-a.csv example-a.csv
node same-total.cjs example-a.csv example-b.csv
node same-total.cjs example-a.csv example-b.csv --rows
```

命令只读文件。退出码 0 表示所有编号唯一且四列相等，1 表示有待复核项，2 表示读取失败或格式不符。后两个示例预期返回 1。默认输出 JSON 汇总。`--rows` 输出所有待核分组、差异代码和所在行号，表头算第 1 行，不含输入文件名、金额和原始编号。

| 列名 | 填什么 |
|---|---|
| `automatic_payout_id` | 自动打款批次编号 |
| `balance_transaction_id` | 每次余额变动的唯一编号。不能用订单号代替 |
| `currency` | 三个英文字母，比较时转为大写，分币种核算 |
| `net` | 净额，使用币种主单位。支持 12.50、0、-4 这类写法 |

列名取自 [Stripe 逐笔对账报表第 7 版](https://docs.stripe.com/reports/payout-reconciliation)。只留这四列，顺序不限，每份最多 10 万笔、12 MiB，UTF-8，英文逗号分隔，每行一条。编号区分大小写，以英文字母或数字开头，最长 96 位，后续可含连字符和下划线。金额按精确整数比较，最多 18 位整数、8 位小数，不加千分位、正号、空格或科学计数法。任一行格式有误则整份退回。格式通过不能证明币种、金额或业务归属正确。

若有额外列，可在可信设备上用 Python 先把两份有权处理的原始导出表投影为四列，用共同的代号替换两边的编号。每份输入不超过 128 MiB，保留表头，每个所需列名只能出现一次。每次使用一个新目录。

```sh
python3 project.py before.csv after.csv new-folder
node same-total.cjs new-folder/A.csv new-folder/B.csv --rows
```

代号、金额和行序都可能透露信息。只用有权处理的脱敏副本，建议离线运行，工具没有上传、遥测或本地存储功能。行号对应处理后的四列表。不要在公开讨论中附上真实账单。若有反例，提供手写的虚构复现即可。

## 怎么处理结果

1. 任一边重复出现的流水编号都进入复核清单。不会替你选第一条或自动去重。
2. 唯一项按批次、币种、精确金额逐一比较，区分单边缺失和多个字段变更。
3. 给每个批次和币种单独计算明细集合，保留每条明细的出现次数。合计和笔数相同、明细有变化时，标记为隐蔽差异。两边若有完全相同的重复项，仍需复核，不能说其中一份发生了变化。
4. 返回源系统查证。此工具不做记账、转款、删账或结算授权。

## 单独研究了编号缺失和重复时的匹配风险

研究使用 End Close 的 RecBench v0.1.0 合成数据，字段比上面的工具多，匹配逻辑也不同。最大一档有 100,053,243 笔账本记录。

| 账本规则 | 整组正确 | 含无依据链接的组 | 未提出匹配 |
|---|---:|---:|---:|
| 接受所有归一化候选 | 98,235,393 | 282,185 | 1,535,665 |
| 重复先留待核 | 98,235,393 | 0 | 1,817,850 |
| 额外核对批次 | 98,517,094 | 0 | 1,536,149 |
| 再补严格的金额规则 | 99,217,971 | 0 | 835,272 |

主要比较中，批次核对多恢复了 281,701 组，约占全部记录的 0.282%，占原待核量的 15.50%。另造的错误批次反例能让规则选错。初版在小样本上没有一条错链却少连了 934 条明细。银行实验里有一笔恰好选中隐藏答案，证据仍然不足。未测真实账本、节约工时或客户收益。

[复现步骤与限制](STUDY.md) · [全部汇总](counts.csv) · [原始数据版本](https://huggingface.co/datasets/end-close/recbench/tree/8cf65de21434a480cb3a499e3c39246c9e8b744a)

```sh
node --test tests/check.cjs
python3 build.py --check
python3 study.py
```

原创代码和说明使用 [Apache 2.0](LICENSE)。研究汇总数据注明 End Close 及 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，详见[来源与改动](NOTICE)。独立开发，AI 辅助完成。

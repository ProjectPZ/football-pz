---
name: football-pz
description: >
  足球数据查询技能。当用户问到足球、英超、西甲、德甲、意甲、法甲、欧冠相关的赛程、比分、积分榜、
  射手榜、球队战绩时激活。也包括用户提到球队名（如阿森纳、皇马、拜仁、巴萨）并想了解比赛情况时触发。
  支持查询今日比赛、近期赛程、比赛结果、联赛积分榜、射手榜、指定球队近况。
  数据来源: football-data.org API (免费版, 覆盖五大联赛+欧冠等12项赛事)。
---

# 足球数据技能

## 数据来源

football-data.org API v4 (免费版)
限制: 10次请求/分钟, 12项赛事

## 可用联赛

| 代码 | 联赛 | 中文别名 |
|------|------|----------|
| PL | Premier League | 英超 |
| PD | La Liga | 西甲 |
| BL1 | Bundesliga | 德甲 |
| SA | Serie A | 意甲 |
| FL1 | Ligue 1 | 法甲 |
| CL | Champions League | 欧冠 |
| ELC | Championship | 英冠 |
| DED | Eredivisie | 荷甲 |
| BSA | Brasileirão | 巴甲 |
| PPL | Primeira Liga | 葡超 |
| EC | European Championship | 欧洲杯 |
| WC | World Cup | 世界杯 |

脚本支持中文别名, 传入"英超"和"PL"效果一样。

## 使用方法

所有命令通过 `scripts/football.py` 执行。API key 通过环境变量 `FOOTBALL_API_KEY` 读取。

### 今日比赛
```bash
python scripts/football.py today
```
返回今天所有订阅联赛的比赛(含进行中、未开始、已结束)。

### 近期赛程(未来)
```bash
python scripts/football.py matches PL              # 英超未来 7 天赛程
python scripts/football.py matches 欧冠 --days 14   # 欧冠未来 14 天
```

### 最近结果
```bash
python scripts/football.py results PL              # 英超最近 7 天结果
python scripts/football.py results 西甲 --days 3    # 西甲最近 3 天结果
```

### 积分榜
```bash
python scripts/football.py standings PL            # 英超积分榜
python scripts/football.py standings 德甲           # 德甲积分榜
```
返回: 排名、球队、场次、胜平负、进球、失球、净胜球、积分。
欧冠等杯赛会按小组返回。

### 射手榜
```bash
python scripts/football.py scorers PL              # 英超射手榜 (前20)
```
返回: 球员、球队、进球、助攻、点球数。

### 球队查询
```bash
python scripts/football.py team "Arsenal"          # 阿森纳近期 10 场比赛
python scripts/football.py team "皇马"              # 也支持中文 (需球队名在API数据中可匹配)
```
在五大联赛+欧冠中搜索球队, 返回近 10 场比赛。
注意: 球队搜索会消耗多次 API 请求(每搜索一个联赛一次), 注意 rate limit。

## 工作流程

### 用户问"今天有什么比赛"
1. 执行 `python scripts/football.py today`
2. 按联赛分组, 用自然语言总结

### 用户问"英超积分榜"
1. 执行 `python scripts/football.py standings PL`
2. 总结前几名和关键排名变化

### 用户问"阿森纳最近怎么样"
1. 执行 `python scripts/football.py team "Arsenal"`
2. 总结最近几场的胜负和表现

### 用户问"这周末英超有什么比赛"
1. 执行 `python scripts/football.py matches PL --days 7`
2. 筛选周末日期的比赛, 用自然语言总结

### 用户想看新闻/转会/深度分析
football-data.org 只提供比赛数据, 没有新闻。
结合 web-search 技能搜索相关新闻:
1. 先用本技能获取数据(比分、排名等)
2. 再用 web-search 搜索相关新闻报道
3. 综合回复

## 回复规范

- 时间默认是 UTC, 回复时转换为北京时间 (UTC+8)
- 球队名使用用户熟悉的称呼(如"利物浦"而非"Liverpool FC")
- 比分和排名用简洁格式, 不需要列出所有字段
- 积分榜如果很长, 默认只展示前 6 和后 3, 除非用户要求看全部
- 如果 API 返回错误或数据为空, 诚实告知

## 代理说明

脚本采用自动回退策略:
1. 先直连 api.football-data.org (超时 8 秒)
2. 直连失败自动走本地 HTTP 代理重试 (超时 15 秒)

football-data.org 从国内通常可以直连, 但不稳定时会自动走代理。

## 依赖

```bash
pip install requests
```

## API Key 配置

在服务器上设置环境变量:
```bash
# 加到 ~/.bashrc 或 OpenClaw 的启动环境中
export FOOTBALL_API_KEY="你的API key"
```

或在 OpenClaw 启动脚本中设置。

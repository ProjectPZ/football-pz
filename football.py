#!/usr/bin/env python3
"""
Football data from football-data.org API (v4).
依赖: pip install requests

用法:
  python football.py today                          # 今日所有比赛
  python football.py matches PL                     # 英超近期赛程 (默认未来7天)
  python football.py matches CL --days 14           # 欧冠未来14天赛程
  python football.py results PL                     # 英超最近比赛结果 (默认过去7天)
  python football.py results PL --days 3            # 英超最近3天结果
  python football.py standings PL                   # 英超积分榜
  python football.py scorers PL                     # 英超射手榜
  python football.py team "Arsenal"                 # 阿森纳近期赛程和结果

API key 通过环境变量 FOOTBALL_API_KEY 或 --api-key 参数传入。
如果直连 API 失败, 自动走代理重试。
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta

API_BASE = "https://api.football-data.org/v4"
PROXY_DEFAULT = "http://127.0.0.1:8118"
DIRECT_TIMEOUT = 8
PROXY_TIMEOUT = 15

# 免费版可用联赛
COMPETITIONS = {
    "PL":  "英超",
    "PD":  "西甲",
    "BL1": "德甲",
    "SA":  "意甲",
    "FL1": "法甲",
    "CL":  "欧冠",
    "ELC": "英冠",
    "DED": "荷甲",
    "BSA": "巴甲",
    "PPL": "葡超",
    "EC":  "欧洲杯",
    "WC":  "世界杯",
}

# 中文别名 -> 联赛代码
ALIASES = {
    "英超": "PL", "premier league": "PL", "epl": "PL",
    "西甲": "PD", "la liga": "PD", "laliga": "PD",
    "德甲": "BL1", "bundesliga": "BL1",
    "意甲": "SA", "serie a": "SA",
    "法甲": "FL1", "ligue 1": "FL1",
    "欧冠": "CL", "champions league": "CL", "ucl": "CL",
    "英冠": "ELC", "championship": "ELC",
    "荷甲": "DED", "eredivisie": "DED",
    "巴甲": "BSA", "brasileirao": "BSA",
    "葡超": "PPL", "primeira liga": "PPL",
    "欧洲杯": "EC",
    "世界杯": "WC", "world cup": "WC",
}


def resolve_competition(code_or_name: str) -> str:
    """将联赛名称/别名解析为联赛代码."""
    upper = code_or_name.upper()
    if upper in COMPETITIONS:
        return upper
    lower = code_or_name.lower()
    if lower in ALIASES:
        return ALIASES[lower]
    return code_or_name.upper()


def api_request(endpoint: str, api_key: str, params: dict = None,
                proxy: str = PROXY_DEFAULT) -> dict:
    """发送 API 请求, 先直连, 失败走代理."""
    import requests

    url = f"{API_BASE}{endpoint}"
    headers = {"X-Auth-Token": api_key}

    # 尝试直连
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=DIRECT_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        pass

    # 直连失败, 走代理
    proxies = {"http": proxy, "https": proxy}
    resp = requests.get(url, headers=headers, params=params,
                        proxies=proxies, timeout=PROXY_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def format_match(m: dict) -> dict:
    """格式化单场比赛."""
    home = m.get("homeTeam", {}).get("shortName") or m.get("homeTeam", {}).get("name", "?")
    away = m.get("awayTeam", {}).get("shortName") or m.get("awayTeam", {}).get("name", "?")
    status = m.get("status", "")
    utc_date = m.get("utcDate", "")
    score = m.get("score", {})
    ft = score.get("fullTime", {})
    competition = m.get("competition", {}).get("name", "")

    result = {
        "competition": competition,
        "home": home,
        "away": away,
        "status": status,
        "date": utc_date[:16].replace("T", " ") if utc_date else "",
    }

    if status == "FINISHED":
        result["score"] = f"{ft.get('home', '?')}-{ft.get('away', '?')}"
    elif status == "IN_PLAY" or status == "PAUSED":
        result["score"] = f"{ft.get('home', 0)}-{ft.get('away', 0)} (进行中)"
    elif status == "TIMED" or status == "SCHEDULED":
        result["score"] = "未开始"

    return result


def cmd_today(api_key: str, proxy: str) -> list:
    """今日比赛."""
    data = api_request("/matches", api_key, proxy=proxy)
    matches = data.get("matches", [])
    return [format_match(m) for m in matches]


def cmd_matches(api_key: str, competition: str, days: int, proxy: str) -> list:
    """未来赛程."""
    code = resolve_competition(competition)
    date_from = datetime.utcnow().strftime("%Y-%m-%d")
    date_to = (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d")
    data = api_request(f"/competitions/{code}/matches", api_key,
                       params={"dateFrom": date_from, "dateTo": date_to}, proxy=proxy)
    matches = data.get("matches", [])
    return [format_match(m) for m in matches]


def cmd_results(api_key: str, competition: str, days: int, proxy: str) -> list:
    """最近结果."""
    code = resolve_competition(competition)
    date_from = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    data = api_request(f"/competitions/{code}/matches", api_key,
                       params={"dateFrom": date_from, "dateTo": date_to,
                               "status": "FINISHED"}, proxy=proxy)
    matches = data.get("matches", [])
    return [format_match(m) for m in matches]


def cmd_standings(api_key: str, competition: str, proxy: str) -> list:
    """积分榜."""
    code = resolve_competition(competition)
    data = api_request(f"/competitions/{code}/standings", api_key, proxy=proxy)
    standings = data.get("standings", [])

    result = []
    for s in standings:
        if s.get("type") != "TOTAL":
            continue
        group = s.get("group")
        table = s.get("table", [])
        for row in table:
            team = row.get("team", {})
            entry = {
                "position": row.get("position"),
                "team": team.get("shortName") or team.get("name", "?"),
                "played": row.get("playedGames"),
                "won": row.get("won"),
                "draw": row.get("draw"),
                "lost": row.get("lost"),
                "gf": row.get("goalsFor"),
                "ga": row.get("goalsAgainst"),
                "gd": row.get("goalDifference"),
                "points": row.get("points"),
            }
            if group:
                entry["group"] = group
            result.append(entry)
    return result


def cmd_scorers(api_key: str, competition: str, proxy: str) -> list:
    """射手榜."""
    code = resolve_competition(competition)
    data = api_request(f"/competitions/{code}/scorers", api_key, proxy=proxy)
    scorers = data.get("scorers", [])

    result = []
    for s in scorers[:20]:
        player = s.get("player", {})
        team = s.get("team", {})
        result.append({
            "player": player.get("name", "?"),
            "team": team.get("shortName") or team.get("name", "?"),
            "goals": s.get("goals", 0),
            "assists": s.get("assists", 0),
            "penalties": s.get("penalties", 0),
        })
    return result


def cmd_team(api_key: str, team_name: str, proxy: str) -> dict:
    """搜索球队并返回近期赛程."""
    # 先搜索球队
    # football-data.org 没有直接的球队搜索, 遍历主要联赛查找
    for code in ["PL", "PD", "BL1", "SA", "FL1", "CL"]:
        try:
            data = api_request(f"/competitions/{code}/teams", api_key, proxy=proxy)
            teams = data.get("teams", [])
            for t in teams:
                name_lower = team_name.lower()
                if (name_lower in t.get("name", "").lower() or
                    name_lower in t.get("shortName", "").lower() or
                    name_lower in t.get("tla", "").lower()):
                    # 找到球队, 获取比赛
                    team_id = t["id"]
                    matches_data = api_request(f"/teams/{team_id}/matches", api_key,
                                               params={"limit": 10}, proxy=proxy)
                    matches = matches_data.get("matches", [])
                    return {
                        "team": t.get("name"),
                        "league": COMPETITIONS.get(code, code),
                        "matches": [format_match(m) for m in matches],
                    }
        except Exception:
            continue
    return {"error": f"未找到球队: {team_name}"}


def cmd_list_competitions() -> list:
    """列出免费版可用联赛."""
    return [{"code": k, "name": v} for k, v in COMPETITIONS.items()]


def main():
    parser = argparse.ArgumentParser(description="Football data from football-data.org")
    parser.add_argument("command", choices=["today", "matches", "results", "standings",
                                             "scorers", "team", "competitions"],
                        help="Command to run")
    parser.add_argument("arg", nargs="?", help="Competition code/name or team name")
    parser.add_argument("--days", type=int, default=7, help="Days range (default: 7)")
    parser.add_argument("--api-key", type=str,
                        default=os.environ.get("FOOTBALL_API_KEY", ""),
                        help="football-data.org API key")
    parser.add_argument("--proxy", type=str,
                        default=os.environ.get("SEARCH_PROXY", PROXY_DEFAULT),
                        help=f"HTTP proxy (default: {PROXY_DEFAULT})")

    args = parser.parse_args()

    if args.command == "competitions":
        print(json.dumps(cmd_list_competitions(), ensure_ascii=False, indent=2))
        return

    if not args.api_key:
        print(json.dumps({"error": "需要 API key, 通过 --api-key 或 FOOTBALL_API_KEY 环境变量设置"},
                          ensure_ascii=False), file=sys.stderr)
        sys.exit(1)

    try:
        if args.command == "today":
            result = cmd_today(args.api_key, args.proxy)
        elif args.command == "matches":
            if not args.arg:
                parser.error("matches 需要指定联赛, 如: matches PL")
            result = cmd_matches(args.api_key, args.arg, args.days, args.proxy)
        elif args.command == "results":
            if not args.arg:
                parser.error("results 需要指定联赛, 如: results PL")
            result = cmd_results(args.api_key, args.arg, args.days, args.proxy)
        elif args.command == "standings":
            if not args.arg:
                parser.error("standings 需要指定联赛, 如: standings PL")
            result = cmd_standings(args.api_key, args.arg, args.proxy)
        elif args.command == "scorers":
            if not args.arg:
                parser.error("scorers 需要指定联赛, 如: scorers PL")
            result = cmd_scorers(args.api_key, args.arg, args.proxy)
        elif args.command == "team":
            if not args.arg:
                parser.error("team 需要指定球队名, 如: team Arsenal")
            result = cmd_team(args.api_key, args.arg, args.proxy)
        else:
            result = {"error": f"未知命令: {args.command}"}

        print(json.dumps(result, ensure_ascii=False, indent=2))

    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

#!/bin/bash
# 部署 football 技能到 OpenClaw workspace
# 用法: bash setup.sh YOUR_API_KEY

set -e

SKILL_DIR="/home/admin/.openclaw/workspace/skills/football"
API_KEY="${1:-}"

echo "=== 安装 Python 依赖 ==="
pip3 install requests --quiet

echo "=== 部署 Skill 文件 ==="
mkdir -p "$SKILL_DIR/scripts"
cp SKILL.md "$SKILL_DIR/"
cp scripts/football.py "$SKILL_DIR/scripts/"
chmod +x "$SKILL_DIR/scripts/football.py"

# 设置 API key 到环境变量
if [ -n "$API_KEY" ]; then
    # 检查 .bashrc 里是否已有
    if grep -q "FOOTBALL_API_KEY" ~/.bashrc 2>/dev/null; then
        sed -i "s|export FOOTBALL_API_KEY=.*|export FOOTBALL_API_KEY=\"$API_KEY\"|" ~/.bashrc
        echo "已更新 ~/.bashrc 中的 FOOTBALL_API_KEY"
    else
        echo "" >> ~/.bashrc
        echo "export FOOTBALL_API_KEY=\"$API_KEY\"" >> ~/.bashrc
        echo "已添加 FOOTBALL_API_KEY 到 ~/.bashrc"
    fi
    export FOOTBALL_API_KEY="$API_KEY"
else
    echo "⚠ 未提供 API key, 请手动设置:"
    echo "  export FOOTBALL_API_KEY=\"你的key\""
    echo "  或重新执行: bash setup.sh YOUR_API_KEY"
fi

echo ""

# 测试
if [ -n "$FOOTBALL_API_KEY" ]; then
    echo "=== 测试 API 连接 ==="
    cd "$SKILL_DIR"
    python3 scripts/football.py competitions && echo "联赛列表 OK"
    echo ""
    python3 scripts/football.py today && echo "今日比赛 OK" || echo "今日比赛查询失败(可能需要代理)"
fi

echo ""
echo "=== 完成 ==="
echo "Skill 已部署到: $SKILL_DIR"

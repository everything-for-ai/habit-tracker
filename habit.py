#!/usr/bin/env python3
"""
Habit Tracker - 习惯养成追踪
支持：习惯添加、完成打卡、连续天数、飞书发送
"""

import os
import json
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

# 配置
CONFIG_PATH = Path.home() / ".openclaw" / "openclaw.json"
SECRET_PATH = Path.home() / ".openclaw" / "secrets" / "feishu_app_secret"
RECEIVER_ID = "ou_a44cdd1c2064d3c9c22242b61ff8b926"


def load_config():
    default = {"db_file": "habits.json"}
    if Path("config.json").exists():
        with open("config.json") as f:
            default.update(json.load(f))
    return default


def load_openclaw_config():
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            return json.load(f)
    return {}


def load_secret():
    if SECRET_PATH.exists():
        with open(SECRET_PATH) as f:
            return f.read().strip()
    return None


class HabitTracker:
    """习惯追踪机器人"""
    
    def __init__(self, db_file: str = "habits.json"):
        self.config = load_config()
        self.db_file = self.config.get("db_file", "habits.json")
        self.habits = self.load_habits()
    
    def load_habits(self) -> Dict:
        """加载习惯"""
        if os.path.exists(self.db_file):
            with open(self.db_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def save_habits(self):
        """保存习惯"""
        with open(self.db_file, 'w', encoding='utf-8') as f:
            json.dump(self.habits, f, ensure_ascii=False, indent=2)
    
    def add_habit(self, name: str, goal: str = "daily", category: str = "健康") -> Dict:
        """添加习惯"""
        hid = len(self.habits) + 1
        
        self.habits[str(hid)] = {
            "name": name,
            "goal": goal,
            "category": category,
            "streak": 0,
            "best_streak": 0,
            "total_completed": 0,
            "last_completed": None,
            "created_at": datetime.now().isoformat(),
            "completed_dates": []
        }
        self.save_habits()
        
        return {"id": hid, "name": name}
    
    def complete(self, habit_id: str) -> bool:
        """完成打卡"""
        if habit_id not in self.habits:
            return False
        
        habit = self.habits[habit_id]
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 检查今天是否已完成
        if habit.get("last_completed") == today:
            return False  # 今天已完成
        
        # 更新连续天数
        habit["streak"] = habit.get("streak", 0) + 1
        habit["total_completed"] = habit.get("total_completed", 0) + 1
        habit["last_completed"] = today
        
        # 更新最佳记录
        if habit["streak"] > habit.get("best_streak", 0):
            habit["best_streak"] = habit["streak"]
        
        # 记录完成日期
        if "completed_dates" not in habit:
            habit["completed_dates"] = []
        habit["completed_dates"].append(today)
        
        # 只保留最近 30 天记录
        habit["completed_dates"] = habit["completed_dates"][-30:]
        
        self.save_habits()
        return True
    
    def miss(self, habit_id: str) -> bool:
        """标记未完成（连续天数重置）"""
        if habit_id not in self.habits:
            return False
        
        habit = self.habits[habit_id]
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 只有今天还没打卡才重置
        if habit.get("last_completed") != today:
            habit["streak"] = 0
            self.save_habits()
            return True
        return False
    
    def get_status(self) -> Dict:
        """获取状态"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 检查未打卡的
        missed = []
        completed_today = []
        
        for hid, habit in self.habits.items():
            if habit.get("last_completed") == today:
                completed_today.append(hid)
            else:
                missed.append(hid)
        
        return {
            "total": len(self.habits),
            "completed_today": len(completed_today),
            "missed": len(missed),
            "completed_ids": completed_today,
            "missed_ids": missed
        }
    
    def get_all(self) -> Dict:
        """获取所有习惯"""
        return self.habits
    
    def get_streak_leaderboard(self) -> List[Dict]:
        """排行榜"""
        sorted_habits = sorted(
            self.habits.items(),
            key=lambda x: x[1].get("streak", 0),
            reverse=True
        )
        return [{"id": k, "name": v["name"], "streak": v.get("streak", 0)} for k, v in sorted_habits[:5]]
    
    def format_message(self) -> str:
        """格式化消息"""
        status = self.get_status()
        habits = self.get_all()
        today = datetime.now().strftime("%Y-%m-%d")
        weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][datetime.now().weekday()]
        
        message = [f"🌱 **习惯养成追踪** - {today} ({weekday})\n"]
        
        # 统计
        total = status["total"]
        completed = status["completed_today"]
        missed = status["missed"]
        completion_rate = (completed / total * 100) if total > 0 else 0
        
        message.append(f"📊 **今日统计:** {completed}/{total} 完成 ({completion_rate:.0f}%)")
        
        if missed > 0:
            message.append(f"⚠️ 待打卡: {missed} 项")
        else:
            message.append("✅ 今日全部完成！")
        
        message.append("")
        
        # 按类别分组
        by_category = {}
        for hid, habit in habits.items():
            cat = habit.get("category", "其他")
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append({"id": hid, **habit})
        
        for cat, cat_habits in by_category.items():
            emoji = {
                "健康": "💪", "学习": "📚", "工作": "💼", "生活": "🏠", "运动": "🏃", 
                "冥想": "🧘", "阅读": "📖", "写作": "✍️", "其他": "📌"
            }.get(cat, "📌")
            
            message.append(f"{emoji} **{cat}** ({len(cat_habits)} 项):")
            
            for h in cat_habits:
                h_status = "✅" if h["id"] in status["completed_ids"] else "⏳"
                emoji = "🔴" if h.get("priority") == "high" else ""
                
                streak = h.get("streak", 0)
                best = h.get("best_streak", 0)
                
                message.append(f"   {h_status} {h['name']} {emoji}")
                message.append(f"      🔥 {streak}天 | 🏆 最佳{best}天")
            
            message.append("")
        
        # 排行榜
        leaderboard = self.get_streak_leaderboard()
        if leaderboard:
            message.append("🏆 **连续打卡排行榜 (Top 5):**")
            for i, item in enumerate(leaderboard, 1):
                medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, "  ")
                message.append(f"   {medal} {i}. {item['name']} - 🔥 {item['streak']} 天")
            message.append("")
        
        # 成就徽章
        message.append("🎖️ **成就徽章:**")
        
        for hid, h in habits.items():
            badges = []
            
            # 连续 7 天
            if h.get("streak", 0) >= 7:
                badges.append("7️⃣")
            # 连续 30 天
            if h.get("streak", 0) >= 30:
                badges.append("3️⃣0️⃣")
            # 总计 100 次
            if h.get("total_completed", 0) >= 100:
                badges.append("💯")
            # 最佳记录 30 天
            if h.get("best_streak", 0) >= 30:
                badges.append("🏅")
            
            if badges:
                message.append(f"   {h['name']}: {' '.join(badges)}")
        
        if not any(h.get("streak", 0) >= 7 for h in habits.values()):
            message.append("   暂无徽章，继续加油！")
        
        message.append("")
        message.append("💡 **操作:**")
        message.append("   打卡: python3 habit.py complete [ID]")
        message.append("   添加: python3 habit.py add \"习惯名称\" [类别]")
        message.append("")
        message.append("#习惯 #打卡 #自律")
        
        return "\n".join(message)
    
    def run(self):
        print(self.format_message())
        return self.format_message()


def get_tenant_access_token(app_id, app_secret):
    url = "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal"
    resp = requests.post(url, json={"app_id": app_id, "app_secret": app_secret})
    result = resp.json()
    return result.get("tenant_access_token") if result.get("code") == 0 else None


def send_to_feishu(token, receiver_id, content):
    url = "https://open.larksuite.com/open-apis/im/v1/messages"
    params = {"receive_id_type": "open_id"}
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "receive_id": receiver_id,
        "msg_type": "text",
        "content": json.dumps({"text": content})
    }
    resp = requests.post(url, params=params, headers=headers, json=data)
    return resp.json().get("code") == 0


def main():
    import sys
    
    tracker = HabitTracker()
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == "add" and len(sys.argv) > 2:
            name = sys.argv[2]
            category = sys.argv[3] if len(sys.argv) > 3 else "健康"
            result = tracker.add_habit(name, category=category)
            print(f"✅ 已添加习惯: {name} ({category})")
        
        elif cmd == "complete" and len(sys.argv) > 2:
            hid = sys.argv[2]
            if tracker.complete(hid):
                print(f"✅ 打卡成功！连续 {tracker.habits[hid].get('streak', 0)} 天")
            else:
                print("❌ 今天已打卡或习惯不存在")
        
        elif cmd == "send":
            app_config = load_openclaw_config()
            app_id = app_config.get("channels", {}).get("feishu", {}).get("appId")
            app_secret = load_secret()
            
            if app_id and app_secret:
                token = get_tenant_access_token(app_id, app_secret)
                if token:
                    message = tracker.format_message()
                    if send_to_feishu(token, RECEIVER_ID, message):
                        print("\n✅ 已发送至飞书！")
            return
    
    print(f"\n{'='*50}")
    print(f"🌱 习惯追踪 - {datetime.now().strftime('%Y-%m-%d')}")
    print(f"{'='*50}\n")
    
    tracker.run()


if __name__ == "__main__":
    main()

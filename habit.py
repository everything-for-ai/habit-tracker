#!/usr/bin/env python3
"""
Habit Tracker - Track habits and streaks
"""

import os
import json
from datetime import datetime, timedelta


class HabitTracker:
    def __init__(self, db_file: str = "habits.json"):
        self.db_file = db_file
        self.habits = self.load_habits()
    
    def load_habits(self) -> Dict:
        if os.path.exists(self.db_file):
            with open(self.db_file) as f:
                return json.load(f)
        return {}
    
    def save_habits(self):
        with open(self.db_file, 'w') as f:
            json.dump(self.habits, f, ensure_ascii=False, indent=2)
    
    def add_habit(self, name: str, goal: str = "daily"):
        hid = len(self.habits) + 1
        self.habits[hid] = {
            "name": name,
            "goal": goal,
            "streak": 0,
            "last_completed": None,
            "created_at": datetime.now().isoformat()
        }
        self.save_habits()
        return hid
    
    def complete(self, habit_id: int):
        if habit_id not in self.habits:
            return False
        
        habit = self.habits[habit_id]
        last = habit.get("last_completed")
        today = datetime.now().strftime("%Y-%m-%d")
        
        if last != today:
            if last == (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"):
                habit["streak"] += 1
            else:
                habit["streak"] = 1
            habit["last_completed"] = today
            self.save_habits()
        
        return True
    
    def get_status(self) -> str:
        if not self.habits:
            return "还没有习惯要追踪"
        
        lines = ["📊 习惯追踪"]
        for hid, h in self.habits.items():
            emoji = "🔥" if h["streak"] > 0 else "💤"
            last = h.get("last_completed", "未开始")
            lines.append(f"\n{emoji} {h['name']}")
            lines.append(f"   🔢 连续: {h['streak']} 天")
            lines.append(f"   📅 上次: {last}")
        
        return "\n".join(lines)
    
    def run(self):
        print(self.get_status())
        return self.get_status()


if __name__ == "__main__":
    tracker = HabitTracker()
    tracker.run()

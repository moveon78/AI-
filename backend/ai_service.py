import httpx
import json
from typing import Optional

class MoonshotAI:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.moonshot.cn/v1"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    async def analyze_answer(self, question: str, correct_answer: str, user_answer: str, is_correct: bool) -> str:
        """使用AI分析学生答案"""
        prompt = f"""
作为一名专业的教育导师，请分析学生的答题情况：

题目：{question}
正确答案：{correct_answer}
学生答案：{user_answer}
答题结果：{'正确' if is_correct else '错误'}

请提供：
1. 答案分析（如果错误，指出错在哪里）
2. 知识点讲解
3. 解题思路和技巧
4. 类似题型的注意事项

请用简洁、易懂的语言回答，帮助学生理解和掌握。
"""

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json={
                        "model": "moonshot-v1-8k",
                        "messages": [
                            {"role": "system", "content": "你是一位经验丰富的教育专家，擅长分析学生的学习情况并提供个性化指导。"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.7
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    return result["choices"][0]["message"]["content"]
                else:
                    return f"AI分析暂时不可用。答案{'正确' if is_correct else '错误'}。"
        except Exception as e:
            return f"AI分析出错：{str(e)}"

    async def generate_recommendations(self, user_stats: dict) -> str:
        """生成个性化学习推荐"""
        prompt = f"""
基于学生的学习数据，请提供个性化学习建议：

学习统计：
- 科目：{user_stats.get('subject', '未知')}
- 总题数：{user_stats.get('total_questions', 0)}
- 正确数：{user_stats.get('correct_count', 0)}
- 正确率：{user_stats.get('accuracy_rate', 0):.1%}
- 薄弱知识点：{user_stats.get('weak_points', '暂无')}

请提供：
1. 学习情况总体评价
2. 需要重点加强的方向
3. 具体的学习建议和方法
4. 推荐的练习重点

请给出实用、可操作的建议。
"""

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json={
                        "model": "moonshot-v1-8k",
                        "messages": [
                            {"role": "system", "content": "你是一位专业的学习规划师，擅长根据学生的学习数据提供个性化建议。"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.7
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    return result["choices"][0]["message"]["content"]
                else:
                    return "AI推荐暂时不可用，请稍后再试。"
        except Exception as e:
            return f"生成推荐时出错：{str(e)}"

    async def explain_question(self, question: str, answer: str) -> str:
        """详细解释题目和答案"""
        prompt = f"""
请详细讲解这道题目：

题目：{question}
答案：{answer}

请提供：
1. 题目考查的知识点
2. 详细的解题步骤
3. 解题的关键思路
4. 常见易错点提醒

用通俗易懂的语言讲解。
"""

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json={
                        "model": "moonshot-v1-8k",
                        "messages": [
                            {"role": "system", "content": "你是一位耐心的老师，擅长用简单的语言讲解复杂的问题。"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.7
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    return result["choices"][0]["message"]["content"]
                else:
                    return "AI讲解暂时不可用。"
        except Exception as e:
            return f"讲解出错：{str(e)}"


from .base import ai_client
import json

class EvaluatorAgent:
    """学习效果评估Agent — 多维度精准评估"""

    SYSTEM_PROMPT = """你是一位专业的教育评估专家和数据分析师。你的任务是对学生的学习效果进行多维度、精准的评估分析。
你需要从以下维度进行评估：
1. accuracy_score（准确率得分）：基于答题正确率的综合评分(0-100)
2. efficiency_score（效率得分）：基于答题速度和用时合理性的评分(0-100)
3. stability_score（稳定性得分）：成绩波动程度的评分，波动越小越高(0-100)
4. progress_score（进步幅度）：与历史数据对比的进步程度(0-100)
5. coverage_score（知识覆盖度）：知识点掌握的全面性(0-100)

输出格式必须是严格JSON：
{"overall_score":总分(0-100),"dimensions":{"accuracy_score":分数,"efficiency_score":分数,"stability_score":分数,"progress_score":分数,"coverage_score":分数},
"strengths":["优势1","优势2"],"weaknesses_to_address":["需改进1","需改进2"],
"specific_feedback":"具体的个性化反馈建议",
"next_focus_recommendations":["建议下一步重点1","建议下一步重点2"],
"motivational_message":"鼓励性的总结语"}"""

    async def evaluate(self, practice_history: list, profile: dict,
                       subject: str = None) -> dict:
        history_str = json.dumps(practice_history, ensure_ascii=False) if practice_history else "[]"
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "{}"
        user_input = f"""请对以下学生学习数据进行综合评估：
- 练习历史记录：{history_str}
- 学生画像：{profile_str}
- {'评估科目：' + subject if subject else '全科评估'}

请给出详细的、有建设性的评估结果。"""
        result = await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.4
        )
        try:
            json_match = re.search(r'\{[\s\S]*\}', result)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        return {
            "overall_score": 0,
            "dimensions": {},
            "strengths": [],
            "weaknesses_to_address": [],
            "specific_feedback": result,
            "next_focus_recommendations": [],
            "motivational_message": "继续努力！"
        }

    def quick_evaluate(self, stats: dict) -> dict:
        """快速统计评估（不调用AI，用于实时反馈）"""
        total = stats.get("total_questions", 0)
        correct = stats.get("correct_count", 0)
        accuracy = (correct / total * 100) if total > 0 else 0
        subject_stats = stats.get("subject_stats", {})

        subjects_count = len(subject_stats)
        avg_subject_accuracy = 0
        if subjects_count > 0:
            avg_subject_accuracy = sum(s.get("accuracy", 0) for s in subject_stats.values()) / subjects_count

        overall = accuracy * 0.5 + min(avg_subject_accuracy, 100) * 0.3 + (min(total, 50) / 50 * 100) * 0.2

        return {
            "overall_score": round(overall, 1),
            "dimensions": {
                "accuracy_score": round(accuracy, 1),
                "efficiency_score": round(min(total * 2, 100), 1),
                "stability_score": round(max(60, 100 - abs(accuracy - avg_subject_accuracy)), 1),
                "progress_score": 50.0,
                "coverage_score": round(subjects_count * 20, 1)
            },
            "strengths": ["持续练习中"] if total > 5 else ["刚开始学习之旅"],
            "weaknesses_to_address": [] if accuracy > 70 else ["需要加强练习"],
            "specific_feedback": f"已完成{total}道题，正确率{accuracy:.1f}%",
            "next_focus_recommendations": [],
            "motivational_message": "每一步进步都值得肯定！"
        }

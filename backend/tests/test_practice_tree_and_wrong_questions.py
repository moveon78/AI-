import json

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, Question, QuestionBank, User, WrongQuestion
from practice_service import build_question_bank_tree, submit_practice_attempt


def make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_practice_submission_grades_all_supported_types_and_archives_once():
    db = make_session()
    user = User(username="practice-user", email="practice@example.com", hashed_password="x")
    db.add(user)
    db.flush()
    questions = [
        Question(title="单选", content="单选", question_type="single_choice", difficulty="easy", subject="Python", category="基础", correct_answer="B", explanation="", options="[]"),
        Question(title="多选", content="多选", question_type="multiple_choice", difficulty="easy", subject="Python", category="基础", correct_answer="AC", explanation="", options="[]"),
        Question(title="判断", content="判断", question_type="true_false", difficulty="easy", subject="Python", category="基础", correct_answer="正确", explanation="", options="[]"),
        Question(title="填空", content="填空", question_type="fill_blank", difficulty="easy", subject="Python", category="基础", correct_answer="", explanation="", options="[]", answer_config=json.dumps({"blanks": [{"answers": ["42"]}, {"answers": ["Python"], "ignore_spaces": True}]})),
        Question(title="简答", content="简答", question_type="short_answer", difficulty="easy", subject="Python", category="基础", correct_answer="解释函数参数和返回值", explanation="", options="[]", answer_config=json.dumps({"total_score": 2, "rubric": [{"point": "函数参数", "score": 1}, {"point": "返回值", "score": 1}]})),
    ]
    db.add_all(questions)
    db.commit()

    assert submit_practice_attempt(db, user.id, questions[0], {"selected": "B"})["is_correct"] is True
    assert submit_practice_attempt(db, user.id, questions[1], {"selected": ["C", "A"]})["is_correct"] is True
    assert submit_practice_attempt(db, user.id, questions[2], {"value": True})["is_correct"] is True
    assert submit_practice_attempt(db, user.id, questions[3], {"blanks": ["42", "Py thon"]})["is_correct"] is True

    failed = submit_practice_attempt(db, user.id, questions[4], {"text": "只写了函数参数"})
    assert failed["is_correct"] is False
    archived = db.query(WrongQuestion).filter_by(user_id=user.id, question_id=questions[4].id).one()
    assert archived.error_count == 1
    assert archived.mastery_status == "needs_reinforcement"

    submit_practice_attempt(db, user.id, questions[4], {"text": "函数参数和返回值"})
    db.refresh(archived)
    assert archived.error_count == 1
    assert archived.mastery_status == "pending_consolidation"

    submit_practice_attempt(db, user.id, questions[4], {"text": "函数参数和返回值"})
    db.refresh(archived)
    assert archived.mastery_status == "mastered"
    db.close()


def test_question_bank_tree_groups_directories_before_banks():
    db = make_session()
    user = User(username="tree-user", email="tree@example.com", hashed_password="x")
    db.add(user)
    db.flush()
    root_bank = QuestionBank(user_id=user.id, name="B 题库", subject="Python", node_type="bank")
    root_dir = QuestionBank(user_id=user.id, name="A 目录", subject="Python", node_type="directory")
    db.add_all([root_bank, root_dir])
    db.flush()
    child = QuestionBank(user_id=user.id, name="子题库", subject="Python", node_type="bank", parent_id=root_dir.id)
    db.add(child)
    db.commit()

    tree = build_question_bank_tree([root_bank, root_dir, child], {child.id: 2})
    assert [node["name"] for node in tree] == ["A 目录", "B 题库"]
    assert tree[0]["children"][0]["question_count"] == 2
    db.close()

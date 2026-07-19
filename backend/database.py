from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean, JSON, inspect, text, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///./learning_platform.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    practice_records = relationship("PracticeRecord", back_populates="user")
    learning_progress = relationship("LearningProgress", back_populates="user")

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    content = Column(Text)
    question_type = Column(String, default="single_choice")  # single_choice, multiple_choice, true_false, fill_blank, short_answer
    difficulty = Column(String)  # easy, medium, hard
    subject = Column(String)  # math, physics, chemistry, etc.
    category = Column(String, index=True)  # 专业方向/专题题库
    question_bank_id = Column(Integer, ForeignKey("question_banks.id"), nullable=True, index=True)
    ai_generated = Column(Boolean, default=False, index=True)
    source_topic = Column(String, nullable=True)
    options = Column(Text)  # JSON string for options
    type_config = Column(Text, nullable=True)  # JSON: rendering and normalization options
    answer_config = Column(Text, nullable=True)  # JSON: blank answers or short-answer rubric
    correct_answer = Column(Text)
    explanation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

    practice_records = relationship("PracticeRecord", back_populates="question")


class QuestionBank(Base):
    __tablename__ = "question_banks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    parent_id = Column(Integer, ForeignKey("question_banks.id"), nullable=True, index=True)
    node_type = Column(String, default="bank")  # directory / bank
    topic = Column(String, nullable=True)
    difficulty = Column(String, default="medium")
    question_type = Column(String, default="single_choice")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class PracticeRecord(Base):
    __tablename__ = "practice_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    question_id = Column(Integer, ForeignKey("questions.id"))
    user_answer = Column(Text)
    answer_data = Column(Text, nullable=True)  # canonical JSON answer payload
    is_correct = Column(Boolean)
    score = Column(Float, nullable=True)
    grading_detail = Column(Text, nullable=True)  # JSON deterministic grading result
    ai_feedback = Column(Text, nullable=True)  # Spark assisted feedback, never used to decide score
    time_spent = Column(Integer)  # seconds
    ai_analysis = Column(Text)  # AI-generated analysis
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="practice_records")
    question = relationship("Question", back_populates="practice_records")


class WrongQuestion(Base):
    __tablename__ = "wrong_questions"
    __table_args__ = (UniqueConstraint("user_id", "question_id", name="uq_wrong_question_user_question"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), index=True, nullable=False)
    user_answer = Column(Text, default="")
    correct_answer = Column(Text, default="")
    error_time = Column(DateTime, default=datetime.utcnow, index=True)
    question_type = Column(String, nullable=False)
    subject = Column(String, index=True, nullable=True)
    question_bank_path = Column(String, index=True, nullable=True)
    knowledge_point = Column(String, index=True, nullable=True)
    error_count = Column(Integer, default=1)
    latest_error_reason = Column(Text, default="")
    mastery_status = Column(String, default="needs_reinforcement", index=True)
    correct_streak = Column(Integer, default=0)
    last_correct_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="wrong_questions")
    question = relationship("Question", backref="wrong_question_entries")


class ReviewTask(Base):
    __tablename__ = "review_tasks"
    __table_args__ = (UniqueConstraint("user_id", "source_type", "source_id", name="uq_review_task_user_source"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), index=True, nullable=True)
    source_type = Column(String, index=True, nullable=False)  # question / knowledge_detail / knowledge_card
    source_id = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    source_content = Column(Text, default="")
    correct_answer = Column(Text, nullable=True)
    explanation = Column(Text, default="")
    options = Column(Text, nullable=True)
    question_type = Column(String, nullable=True)
    type_config = Column(Text, nullable=True)
    answer_config = Column(Text, nullable=True)
    review_stage = Column(Integer, default=0)
    current_interval = Column(Integer, default=10)  # minutes
    last_review_at = Column(DateTime, nullable=True)
    next_review_at = Column(DateTime, index=True, nullable=False, default=datetime.utcnow)
    lapse_count = Column(Integer, default=0)
    status = Column(String, index=True, default="active")  # active / completed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="review_tasks")
    question = relationship("Question", backref="review_tasks")
    histories = relationship("ReviewHistory", back_populates="task", cascade="all, delete-orphan")


class ReviewHistory(Base):
    __tablename__ = "review_histories"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("review_tasks.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    user_answer = Column(Text, default="")
    answer_data = Column(Text, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    score = Column(Float, nullable=True)
    grading_detail = Column(Text, nullable=True)
    rating = Column(String, nullable=False)  # forgot / difficult / mastered / easy
    time_spent = Column(Integer, default=0)
    reviewed_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("ReviewTask", back_populates="histories")
    user = relationship("User", backref="review_histories")

class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    subject = Column(String)
    total_questions = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    accuracy_rate = Column(Float, default=0.0)
    weak_points = Column(Text)  # JSON string
    recommendations = Column(Text)  # AI recommendations
    updated_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="learning_progress")


class LearningDiagnosis(Base):
    __tablename__ = "learning_diagnoses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    dimension = Column(String, nullable=False)  # subject / bank_path
    range_key = Column(String, nullable=False)  # 7d / 30d / all
    data_snapshot = Column(Text, nullable=False)
    diagnosis = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", backref="learning_diagnoses")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
    _run_lightweight_migrations()
    _repair_initial_review_schedule()


def _run_lightweight_migrations():
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    if "questions" in table_names:
        columns = {column["name"] for column in inspector.get_columns("questions")}
        with engine.begin() as connection:
            if "category" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN category VARCHAR"))
            if "ai_generated" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN ai_generated BOOLEAN DEFAULT 0"))
            if "source_topic" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN source_topic VARCHAR"))
            if "type_config" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN type_config TEXT"))
            if "answer_config" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN answer_config TEXT"))
            if "question_bank_id" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN question_bank_id INTEGER"))
            if "deleted_at" not in columns:
                connection.execute(text("ALTER TABLE questions ADD COLUMN deleted_at DATETIME"))
            connection.execute(text("UPDATE questions SET question_type = 'short_answer' WHERE lower(trim(question_type)) = 'essay'"))

    if "question_banks" in table_names:
        bank_columns = {column["name"] for column in inspector.get_columns("question_banks")}
        with engine.begin() as connection:
            if "parent_id" not in bank_columns:
                connection.execute(text("ALTER TABLE question_banks ADD COLUMN parent_id INTEGER"))
            if "node_type" not in bank_columns:
                connection.execute(text("ALTER TABLE question_banks ADD COLUMN node_type VARCHAR DEFAULT 'bank'"))
            if "updated_at" not in bank_columns:
                connection.execute(text("ALTER TABLE question_banks ADD COLUMN updated_at DATETIME"))
            if "deleted_at" not in bank_columns:
                connection.execute(text("ALTER TABLE question_banks ADD COLUMN deleted_at DATETIME"))

    if "practice_records" in table_names:
        record_columns = {column["name"] for column in inspector.get_columns("practice_records")}
        with engine.begin() as connection:
            if "answer_data" not in record_columns:
                connection.execute(text("ALTER TABLE practice_records ADD COLUMN answer_data TEXT"))
            if "score" not in record_columns:
                connection.execute(text("ALTER TABLE practice_records ADD COLUMN score FLOAT"))
            if "grading_detail" not in record_columns:
                connection.execute(text("ALTER TABLE practice_records ADD COLUMN grading_detail TEXT"))
            if "ai_feedback" not in record_columns:
                connection.execute(text("ALTER TABLE practice_records ADD COLUMN ai_feedback TEXT"))

    if "review_tasks" in table_names:
        task_columns = {column["name"] for column in inspector.get_columns("review_tasks")}
        with engine.begin() as connection:
            if "question_type" not in task_columns:
                connection.execute(text("ALTER TABLE review_tasks ADD COLUMN question_type VARCHAR"))
            if "type_config" not in task_columns:
                connection.execute(text("ALTER TABLE review_tasks ADD COLUMN type_config TEXT"))
            if "answer_config" not in task_columns:
                connection.execute(text("ALTER TABLE review_tasks ADD COLUMN answer_config TEXT"))

    if "review_histories" in table_names:
        history_columns = {column["name"] for column in inspector.get_columns("review_histories")}
        with engine.begin() as connection:
            if "answer_data" not in history_columns:
                connection.execute(text("ALTER TABLE review_histories ADD COLUMN answer_data TEXT"))
            if "score" not in history_columns:
                connection.execute(text("ALTER TABLE review_histories ADD COLUMN score FLOAT"))
            if "grading_detail" not in history_columns:
                connection.execute(text("ALTER TABLE review_histories ADD COLUMN grading_detail TEXT"))

    if "generated_resources" in table_names:
        resource_columns = {column["name"] for column in inspector.get_columns("generated_resources")}
        with engine.begin() as connection:
            if "citations" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN citations JSON"))
            if "workflow_id" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN workflow_id VARCHAR"))
            if "learning_status" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN learning_status VARCHAR DEFAULT 'active'"))
            if "progress_percent" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN progress_percent INTEGER DEFAULT 0"))
            if "last_studied_at" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN last_studied_at DATETIME"))
            if "completed_at" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN completed_at DATETIME"))
            if "generation_params" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN generation_params JSON"))
            if "related_knowledge_points" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN related_knowledge_points JSON"))
            if "generation_reason" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN generation_reason TEXT DEFAULT ''"))
            if "source_path" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN source_path VARCHAR"))
            if "is_favorited" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN is_favorited BOOLEAN DEFAULT 0"))
            if "interaction_state" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN interaction_state JSON"))
            if "deleted_at" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN deleted_at DATETIME"))

    if "course_materials" in table_names:
        material_columns = {column["name"] for column in inspector.get_columns("course_materials")}
        with engine.begin() as connection:
            if "chatdoc_file_id" not in material_columns:
                connection.execute(text("ALTER TABLE course_materials ADD COLUMN chatdoc_file_id VARCHAR"))
            if "chatdoc_status" not in material_columns:
                connection.execute(text("ALTER TABLE course_materials ADD COLUMN chatdoc_status VARCHAR"))

    if "learning_paths" in table_names:
        path_columns = {column["name"] for column in inspector.get_columns("learning_paths")}
        with engine.begin() as connection:
            if "question_bank_id" not in path_columns:
                connection.execute(text("ALTER TABLE learning_paths ADD COLUMN question_bank_id INTEGER"))
            connection.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_learning_paths_question_bank_id "
                "ON learning_paths (question_bank_id)"
            ))

    if "student_profiles" in table_names:
        profile_columns = {column["name"] for column in inspector.get_columns("student_profiles")}
        with engine.begin() as connection:
            if "portrait_dimensions" not in profile_columns:
                connection.execute(text("ALTER TABLE student_profiles ADD COLUMN portrait_dimensions JSON"))
            if "portrait_history" not in profile_columns:
                connection.execute(text("ALTER TABLE student_profiles ADD COLUMN portrait_history JSON"))
            if "portrait_settings" not in profile_columns:
                connection.execute(text("ALTER TABLE student_profiles ADD COLUMN portrait_settings JSON"))


def _repair_initial_review_schedule():
    """Repair tasks created by the initial release that were due at creation time."""
    inspector = inspect(engine)
    if "review_tasks" not in inspector.get_table_names():
        return
    with engine.begin() as connection:
        connection.execute(text("""
            UPDATE review_tasks
            SET next_review_at = datetime('now', '+10 minutes')
            WHERE status = 'active'
              AND last_review_at IS NULL
              AND review_stage = 0
              AND current_interval = 10
              AND next_review_at <= created_at
        """))


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True)
    knowledge_base = Column(JSON, default=dict)
    cognitive_style = Column(String, nullable=True)
    learning_pace = Column(String, nullable=True)
    weak_points = Column(JSON, default=list)
    goal_orientation = Column(String, nullable=True)
    subject_interests = Column(JSON, default=list)
    chat_history = Column(JSON, default=list)
    # 画像维度中保存值、依据、可信程度和用户确认状态；历史可追溯自动更新来源。
    portrait_dimensions = Column(JSON, default=dict)
    portrait_history = Column(JSON, default=list)
    portrait_settings = Column(JSON, default=dict)
    profile_completeness = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="profile")


class KnowledgeGraphAnnotation(Base):
    """由 AI 或人工补充的图谱节点、关系；保留可审核的生成元数据。"""
    __tablename__ = "knowledge_graph_annotations"
    __table_args__ = (UniqueConstraint("user_id", "course_key", "entry_key", name="uq_graph_annotation_entry"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    course_key = Column(String, index=True, nullable=False)
    entry_key = Column(String, nullable=False)
    entry_type = Column(String, default="node", nullable=False)  # node / relation
    payload = Column(JSON, default=dict)
    source = Column(String, default="AI 生成", nullable=False)
    confidence = Column(Float, default=0.5)
    review_status = Column(String, default="pending_review", index=True)  # pending_review / approved / rejected
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="knowledge_graph_annotations")


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    scenario = Column(String, index=True)  # tutor / practice_followup
    conversation_key = Column(String, index=True, nullable=True)
    subject = Column(String, index=True, nullable=True)
    title = Column(String, nullable=True)
    context_summary = Column(Text, nullable=True)
    messages = Column(JSON, default=list)
    extra = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="chat_conversations")


class TutorKnowledgeCard(Base):
    __tablename__ = "tutor_knowledge_cards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    conversation_key = Column(String, index=True, nullable=True)
    subject = Column(String, nullable=True)
    title = Column(String, default="本轮知识概括", nullable=False)
    summary = Column(Text, default="", nullable=False)
    keywords = Column(JSON, default=list)
    source_messages = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="tutor_knowledge_cards")


class KnowledgeTree(Base):
    __tablename__ = "knowledge_trees"
    __table_args__ = (UniqueConstraint("user_id", "question_id", name="uq_knowledge_tree_user_question"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), index=True, nullable=False)
    root_node_id = Column(Integer, nullable=True)
    last_viewed_card_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="knowledge_trees")
    question = relationship("Question", backref="knowledge_trees")
    cards = relationship("KnowledgeCard", back_populates="tree", cascade="all, delete-orphan")


class KnowledgeCard(Base):
    __tablename__ = "knowledge_cards"

    id = Column(Integer, primary_key=True, index=True)
    tree_id = Column(Integer, ForeignKey("knowledge_trees.id"), index=True, nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    parent_id = Column(Integer, ForeignKey("knowledge_cards.id"), index=True, nullable=True)
    title = Column(String, default="知识探索")
    summary = Column(Text, default="")
    keywords = Column(JSON, default=list)
    source_content = Column(Text, default="")
    source_message_id = Column(Integer, nullable=True)
    depth = Column(Integer, default=0)
    child_count = Column(Integer, default=0)
    sort_order = Column(Integer, default=0)
    status = Column(String, default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)

    tree = relationship("KnowledgeTree", back_populates="cards")
    user = relationship("User", backref="knowledge_cards")
    question = relationship("Question", backref="knowledge_cards")
    parent = relationship("KnowledgeCard", remote_side=[id], backref="children")
    messages = relationship("KnowledgeCardMessage", back_populates="card", cascade="all, delete-orphan")


class KnowledgeCardMessage(Base):
    __tablename__ = "knowledge_card_messages"

    id = Column(Integer, primary_key=True, index=True)
    card_id = Column(Integer, ForeignKey("knowledge_cards.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    role = Column(String, nullable=False)  # user / assistant
    content = Column(Text, default="")
    sequence = Column(Integer, default=1)
    context_snapshot = Column(Text, default="")
    citations = Column(JSON, default=list)
    status = Column(String, default="completed")  # completed / failed
    created_at = Column(DateTime, default=datetime.utcnow)

    card = relationship("KnowledgeCard", back_populates="messages")
    user = relationship("User", backref="knowledge_card_messages")


class LearningPath(Base):
    __tablename__ = "learning_paths"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    question_bank_id = Column(Integer, ForeignKey("question_banks.id"), nullable=True, index=True)
    subject = Column(String, nullable=True)
    title = Column(String)
    description = Column(Text)
    stages = Column(JSON, default=list)
    total_estimated_hours = Column(Float, default=0.0)
    current_stage = Column(Integer, default=1)
    status = Column(String, default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="learning_paths")


class GeneratedResource(Base):
    __tablename__ = "generated_resources"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    resource_type = Column(String, index=True)
    title = Column(String)
    content = Column(Text)
    tags = Column(JSON, default=list)
    difficulty = Column(String, default="medium")
    subject = Column(String, nullable=True)
    topic = Column(String, nullable=True)
    estimated_minutes = Column(Integer, default=5)
    safety_status = Column(String, default="passed")
    source_agent = Column(String)
    citations = Column(JSON, default=list)
    workflow_id = Column(String, nullable=True, index=True)
    generation_params = Column(JSON, default=dict)
    related_knowledge_points = Column(JSON, default=list)
    generation_reason = Column(Text, default="")
    source_path = Column(String, nullable=True)
    is_favorited = Column(Boolean, default=False, index=True)
    interaction_state = Column(JSON, default=dict)
    learning_status = Column(String, default="active", index=True)  # active / in_progress / completed
    progress_percent = Column(Integer, default=0)
    last_studied_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="generated_resources")


class ImportRecord(Base):
    __tablename__ = "import_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    import_type = Column(String, default="questions")  # questions / materials
    file_name = Column(String, nullable=True)
    source = Column(String, default="manual")  # manual / json_file / csv_file
    total_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    subjects_covered = Column(JSON, default=list)
    status = Column(String, default="completed")  # pending / processing / completed / failed
    error_log = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="import_records")


class CourseMaterial(Base):
    __tablename__ = "course_materials"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    title = Column(String, index=True)
    subject = Column(String, index=True)
    source_type = Column(String, default="text")  # markdown / txt / pdf / manual
    source_name = Column(String, nullable=True)
    source_url = Column(String, nullable=True)
    chapters = Column(JSON, default=list)
    knowledge_points = Column(JSON, default=list)
    content = Column(Text)
    chunk_count = Column(Integer, default=0)
    chatdoc_file_id = Column(String, nullable=True, index=True)
    chatdoc_status = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="course_materials")


class TutorAttachment(Base):
    __tablename__ = "tutor_attachments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    file_name = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    size_bytes = Column(Integer, default=0)
    storage_path = Column(String, nullable=True)
    status = Column(String, default="processing", index=True)  # processing / ready / uploaded / failed / ocr_unavailable
    error_message = Column(Text, nullable=True)
    extracted_text = Column(Text, default="")
    material_id = Column(Integer, ForeignKey("course_materials.id"), nullable=True, index=True)
    chatdoc_file_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="tutor_attachments")
    material = relationship("CourseMaterial", backref="tutor_attachments")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    material_id = Column(Integer, ForeignKey("course_materials.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    subject = Column(String, index=True)
    chapter_title = Column(String, nullable=True)
    chunk_index = Column(Integer, default=0)
    content = Column(Text)
    keywords = Column(JSON, default=list)
    source_title = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    material = relationship("CourseMaterial", backref="chunks")
    user = relationship("User", backref="knowledge_chunks")


class AgentWorkflowLog(Base):
    __tablename__ = "agent_workflow_logs"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)
    scenario = Column(String, index=True)  # profile / resource / tutor / path / evaluate
    step_name = Column(String)
    agent_name = Column(String)
    status = Column(String, default="completed")
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    citations = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="agent_workflow_logs")


class LearningEvaluation(Base):
    __tablename__ = "learning_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    subject = Column(String, index=True, nullable=True)
    overall_score = Column(Float, default=0.0)
    dimensions = Column(JSON, default=dict)
    strengths = Column(JSON, default=list)
    weaknesses_to_address = Column(JSON, default=list)
    specific_feedback = Column(Text)
    next_focus_recommendations = Column(JSON, default=list)
    motivational_message = Column(Text)
    quick_stats = Column(JSON, default=dict)
    report = Column(Text)
    adjusted_path_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="learning_evaluations")

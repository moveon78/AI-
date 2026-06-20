from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean, JSON, inspect, text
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
    question_type = Column(String)  # single_choice, multiple_choice, fill_blank, essay
    difficulty = Column(String)  # easy, medium, hard
    subject = Column(String)  # math, physics, chemistry, etc.
    category = Column(String, index=True)  # 专业方向/专题题库
    ai_generated = Column(Boolean, default=False, index=True)
    source_topic = Column(String, nullable=True)
    options = Column(Text)  # JSON string for options
    correct_answer = Column(Text)
    explanation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    practice_records = relationship("PracticeRecord", back_populates="question")

class PracticeRecord(Base):
    __tablename__ = "practice_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    question_id = Column(Integer, ForeignKey("questions.id"))
    user_answer = Column(Text)
    is_correct = Column(Boolean)
    time_spent = Column(Integer)  # seconds
    ai_analysis = Column(Text)  # AI-generated analysis
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="practice_records")
    question = relationship("Question", back_populates="practice_records")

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

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
    _run_lightweight_migrations()


def _run_lightweight_migrations():
    inspector = inspect(engine)
    if "questions" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("questions")}
    with engine.begin() as connection:
        if "category" not in columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN category VARCHAR"))
        if "ai_generated" not in columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN ai_generated BOOLEAN DEFAULT 0"))
        if "source_topic" not in columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN source_topic VARCHAR"))

    if "generated_resources" in inspector.get_table_names():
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
            if "path_id" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN path_id INTEGER"))
            if "stage_index" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN stage_index INTEGER"))
            if "stage_name" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN stage_name VARCHAR"))
            if "plan_source" not in resource_columns:
                connection.execute(text("ALTER TABLE generated_resources ADD COLUMN plan_source VARCHAR"))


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
    profile_completeness = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="profile")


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


class LearningPath(Base):
    __tablename__ = "learning_paths"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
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
    learning_status = Column(String, default="active", index=True)  # active / in_progress / completed
    progress_percent = Column(Integer, default=0)
    last_studied_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    path_id = Column(Integer, ForeignKey("learning_paths.id"), nullable=True, index=True)
    stage_index = Column(Integer, nullable=True, index=True)
    stage_name = Column(String, nullable=True)
    plan_source = Column(String, nullable=True)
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
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="course_materials")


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

# utils/database/init_db.py
from utils.database.models import Base
from sqlalchemy import create_engine
from data.config import load_config

config = load_config()
engine = create_engine(
    f"postgresql://{config.db.user}:{config.db.password}@{config.db.host}:{config.db.port}/{config.db.database}"
)

# Faqat mavjud bo‘lmagan table larni yaratadi
Base.metadata.create_all(engine)
print("Tables checked/created successfully!")
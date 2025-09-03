# utils/database/db.py
import logging
import psycopg2
from psycopg2.extras import DictCursor
from data.config import load_config
import random

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class DataBase:
    def __init__(self):
        self.config = load_config()
        self.conn = None

    async def get_connection(self):
        """PostgreSQL bazasiga ulanish (connection reuse)"""
        if self.conn and not self.conn.closed:
            return self.conn
        try:
            self.conn = psycopg2.connect(
                dbname=self.config.db.database,
                user=self.config.db.user,
                password=self.config.db.password,
                host=self.config.db.host,
                port=self.config.db.port,
            )
            logger.debug("Database connection established successfully")
            return self.conn
        except Exception as e:
            logger.error(f"Error connecting to database: {e}")
            raise



    async def execute(self, query, params=None, fetch=False, fetchone=False):
        """Query execution helper"""
        conn = await self.get_connection()
        try:
            with conn.cursor(cursor_factory=DictCursor) as cur:
                cur.execute(query, params or ())
                if fetchone:
                    result = cur.fetchone()
                elif fetch:
                    result = cur.fetchall()
                else:
                    result = None
                conn.commit()
                return result
        except Exception as e:
            logger.error(f"DB query error: {e} | Query: {query} | Params: {params}")
            conn.rollback()
            raise

    # -------------------- Subscription --------------------
    async def get_all_subscriptions(self):
        return await self.execute("SELECT * FROM subscription;", fetch=True)

    async def add_subscription(self, name, link, channel_id):
        check = await self.execute(
            "SELECT id FROM subscription WHERE name=%s OR link=%s OR channel_id=%s;",
            (name, link, channel_id),
            fetchone=True,
        )
        if check:
            return f"❌ Kanal allaqachon qo'shilgan: {name}"
        result = await self.execute(
            "INSERT INTO subscription (name, link, channel_id) VALUES (%s,%s,%s) RETURNING name;",
            (name, link, channel_id),
            fetchone=True,
        )
        return f"✅ Kanal muvaffaqiyatli qo'shildi: {result['name']}"

    async def update_subscription(self, subscription_id, name=None, link=None, channel_id=None):
        if not any([name, link, channel_id]):
            return "❗ Yangilash uchun ma'lumot kiritilmadi."
        parts = []
        params = []
        if name:
            parts.append("name=%s")
            params.append(name)
        if link:
            parts.append("link=%s")
            params.append(link)
        if channel_id:
            parts.append("channel_id=%s")
            params.append(channel_id)
        params.append(subscription_id)
        query = f"UPDATE subscription SET {', '.join(parts)} WHERE id=%s;"
        await self.execute(query, params)
        return f"✅ Subscription ID {subscription_id} yangilandi!"

    async def delete_subscription(self, subscription_id):
        await self.execute("DELETE FROM subscription WHERE id=%s;", (subscription_id,))

    # -------------------- Users --------------------
    async def add_user(self, user_id, username=None, full_name=None, phone_number=None, is_premium=False):
        cleaned_phone = "".join(filter(str.isdigit, phone_number)) if phone_number else None
        if cleaned_phone and len(cleaned_phone) < 9:
            cleaned_phone = None
        query = """
            INSERT INTO users (user_id, username, full_name, phone_number, is_premium)
            VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT (user_id)
            DO UPDATE SET
                username=EXCLUDED.username,
                full_name=EXCLUDED.full_name,
                phone_number=COALESCE(EXCLUDED.phone_number, users.phone_number),
                is_premium=EXCLUDED.is_premium,
                last_active_at=CURRENT_TIMESTAMP
            RETURNING id;
        """
        result = await self.execute(query, (user_id, username, full_name, cleaned_phone, is_premium), fetchone=True)
        return result['id']

    async def get_all_users(self):
        return await self.execute("SELECT * FROM users WHERE is_active=TRUE ORDER BY created_at DESC;", fetch=True)

    async def update_user_activity(self, user_id):
        await self.execute(
            "UPDATE users SET last_active_at=CURRENT_TIMESTAMP, is_active=TRUE WHERE user_id=%s;",
            (user_id,)
        )

    async def count_users(self):
        result = await self.execute("SELECT COUNT(*) AS count FROM users WHERE is_active=TRUE;", fetchone=True)
        return result['count']

    # -------------------- Premium --------------------
    async def update_premium_status(self, user_id, is_premium=True, expire_date=None):
        # Yangilash + history
        await self.execute(
            "UPDATE users SET is_premium=%s, premium_expire_date=%s, premium_updated_at=CURRENT_TIMESTAMP, last_active_at=CURRENT_TIMESTAMP WHERE user_id=%s;",
            (is_premium, expire_date, user_id)
        )
        action_type = "activate" if is_premium else "deactivate"
        await self.execute(
            "INSERT INTO premium_history (user_id, action_type, expire_date) VALUES (%s,%s,%s);",
            (user_id, action_type, expire_date)
        )

    async def get_premium_users(self):
        return await self.execute(
            """
            SELECT *, 
                CASE WHEN premium_expire_date IS NULL OR premium_expire_date>CURRENT_TIMESTAMP THEN TRUE ELSE FALSE END AS is_premium_active
            FROM users
            WHERE is_premium=TRUE AND is_active=TRUE
            ORDER BY created_at DESC;
            """,
            fetch=True
        )

    async def get_premium_status(self, user_id):
        result = await self.execute(
            """
            SELECT is_premium, premium_expire_date, premium_updated_at,
                CASE WHEN premium_expire_date IS NULL OR premium_expire_date>CURRENT_TIMESTAMP THEN TRUE ELSE FALSE END AS is_active
            FROM users WHERE user_id=%s;
            """,
            (user_id,),
            fetchone=True
        )
        if not result:
            return {"is_premium": False, "is_active": False, "premium_expire_date": None, "premium_updated_at": None}
        return dict(result)

    async def count_premium_users(self):
        result = await self.execute(
            "SELECT COUNT(*) AS count FROM users WHERE is_premium=TRUE AND is_active=TRUE;",
            fetchone=True
        )
        return result['count']

    async def add_quiz(self, title, description=None):
        query = "INSERT INTO quizzes (title, description) VALUES (%s,%s) RETURNING id;"
        result = await self.execute(query, (title, description), fetchone=True)
        return result['id']

    async def add_question(self, quiz_id, text):
        query = "INSERT INTO questions (quiz_id, text) VALUES (%s,%s) RETURNING id;"
        result = await self.execute(query, (quiz_id, text), fetchone=True)
        return result['id']

    async def add_answer(self, question_id, text, is_correct=False):
        query = "INSERT INTO answers (question_id, text, is_correct) VALUES (%s,%s,%s) RETURNING id;"
        result = await self.execute(query, (question_id, text, is_correct), fetchone=True)
        return result['id']

    async def save_user_answer(self, user_id, question_id, answer_id):
        query = "INSERT INTO user_answers (user_id, question_id, answer_id) VALUES (%s,%s,%s) RETURNING id;"
        result = await self.execute(query, (user_id, question_id, answer_id), fetchone=True)
        return result['id']


    async def get_random_questions(self, quiz_name: str, level: str, limit: int = 15):
        """
        Berilgan fan (quiz_name) va level bo‘yicha random savollarni qaytaradi
        """
        query = """
                SELECT q.id, q.text
                FROM questions q
                         JOIN quizzes z ON q.quiz_id = z.id
                WHERE z.title = %s \
                  AND q.level = %s \
                """
        rows = await self.execute(query, (quiz_name, level), fetch=True)

        if not rows:
            return []

        # Randomdan tanlaymiz
        return random.sample(rows, min(limit, len(rows)))
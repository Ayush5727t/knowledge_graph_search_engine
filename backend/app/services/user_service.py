import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.orm import Bookmark, KnowledgeScore, KnowledgeStatus, SearchHistory, User
from app.models.user_schemas import KnowledgeScoreUpsert


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # --- users ---

    async def create_user(self, name: str, email: str, password: str) -> User:
        user = User(name=name, email=email, hashed_password=hash_password(password))
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def get_user(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def authenticate(self, email: str, password: str) -> User | None:
        user = await self.get_user_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            return None
        return user

    # --- search history ---

    async def log_search(self, user_id: uuid.UUID, query: str) -> SearchHistory:
        entry = SearchHistory(user_id=user_id, search_query=query)
        self.session.add(entry)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def get_history(self, user_id: uuid.UUID, limit: int = 50) -> list[SearchHistory]:
        stmt = (
            select(SearchHistory)
            .where(SearchHistory.user_id == user_id)
            .order_by(SearchHistory.timestamp.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # --- knowledge scores ---

    async def upsert_knowledge_score(self, user_id: uuid.UUID, payload: KnowledgeScoreUpsert) -> KnowledgeScore:
        stmt = select(KnowledgeScore).where(
            KnowledgeScore.user_id == user_id, KnowledgeScore.topic_id == payload.topic_id
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        status = payload.status or _derive_status(payload.score)

        if existing:
            existing.score = payload.score
            existing.status = status
        else:
            existing = KnowledgeScore(
                user_id=user_id, topic_id=payload.topic_id, score=payload.score, status=status
            )
            self.session.add(existing)

        await self.session.commit()
        await self.session.refresh(existing)
        return existing

    async def get_progress(self, user_id: uuid.UUID, limit: int = 200) -> list[KnowledgeScore]:
        stmt = select(KnowledgeScore).where(KnowledgeScore.user_id == user_id).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # --- bookmarks ---

    async def add_bookmark(self, user_id: uuid.UUID, topic_id: str) -> Bookmark:
        stmt = select(Bookmark).where(Bookmark.user_id == user_id, Bookmark.topic_id == topic_id)
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            return existing

        bookmark = Bookmark(user_id=user_id, topic_id=topic_id)
        self.session.add(bookmark)
        await self.session.commit()
        await self.session.refresh(bookmark)
        return bookmark

    async def list_bookmarks(self, user_id: uuid.UUID, limit: int = 200) -> list[Bookmark]:
        stmt = select(Bookmark).where(Bookmark.user_id == user_id).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def remove_bookmark(self, user_id: uuid.UUID, topic_id: str) -> bool:
        stmt = select(Bookmark).where(Bookmark.user_id == user_id, Bookmark.topic_id == topic_id)
        result = await self.session.execute(stmt)
        bookmark = result.scalar_one_or_none()
        if not bookmark:
            return False
        await self.session.delete(bookmark)
        await self.session.commit()
        return True


def _derive_status(score: float) -> KnowledgeStatus:
    """Simple default thresholding — replace with your own scoring logic."""
    if score >= 80:
        return KnowledgeStatus.completed
    if score > 0:
        return KnowledgeStatus.in_progress
    return KnowledgeStatus.not_started

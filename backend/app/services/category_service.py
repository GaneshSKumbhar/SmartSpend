from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import Category
from app.repositories.category_repo import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate


class CategoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CategoryRepository(db)

    def list_categories(
        self, user_id: str, category_type: str | None = None
    ) -> list[CategoryResponse]:
        categories = self.repo.list_accessible(user_id, category_type)
        counts = self.repo.transaction_counts_by_category(user_id)
        return [
            CategoryResponse(
                id=c.id,
                user_id=c.user_id,
                name=c.name,
                type=c.type,  # type: ignore[arg-type]
                color=c.color,
                icon=c.icon,
                is_system_default=c.is_system_default,
                transaction_count=counts.get(c.id, 0),
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in categories
        ]

    def create_category(self, user_id: str, payload: CategoryCreate) -> CategoryResponse:
        existing = self.repo.get_by_name_and_type(user_id, payload.name, payload.type)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Category '{payload.name}' already exists for {payload.type}.",
            )
        cat = Category(
            user_id=user_id,
            name=payload.name,
            type=payload.type,
            color=payload.color,
            icon=payload.icon,
            is_system_default=False,
        )
        self.repo.create(cat)
        self.db.commit()
        self.db.refresh(cat)
        return CategoryResponse(
            id=cat.id,
            user_id=cat.user_id,
            name=cat.name,
            type=cat.type,  # type: ignore[arg-type]
            color=cat.color,
            icon=cat.icon,
            is_system_default=cat.is_system_default,
            transaction_count=0,
            created_at=cat.created_at,
            updated_at=cat.updated_at,
        )

    def update_category(
        self, user_id: str, category_id: str, payload: CategoryUpdate
    ) -> CategoryResponse:
        cat = self.repo.get_owned_by_id(user_id, category_id)
        if not cat:
            accessible = self.repo.get_accessible_by_id(user_id, category_id)
            if accessible and accessible.is_system_default:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="System default categories cannot be modified.",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )
        if payload.name is not None and payload.name.lower() != cat.name.lower():
            dup = self.repo.get_by_name_and_type(user_id, payload.name, cat.type)
            if dup and dup.id != cat.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Category '{payload.name}' already exists.",
                )
            cat.name = payload.name
        if payload.color is not None:
            cat.color = payload.color
        if payload.icon is not None:
            cat.icon = payload.icon
        self.db.commit()
        self.db.refresh(cat)
        counts = self.repo.transaction_counts_by_category(user_id)
        return CategoryResponse(
            id=cat.id,
            user_id=cat.user_id,
            name=cat.name,
            type=cat.type,  # type: ignore[arg-type]
            color=cat.color,
            icon=cat.icon,
            is_system_default=cat.is_system_default,
            transaction_count=counts.get(cat.id, 0),
            created_at=cat.created_at,
            updated_at=cat.updated_at,
        )

    def delete_category(
        self,
        user_id: str,
        category_id: str,
        reassign_to_category_id: str | None = None,
    ) -> None:
        cat = self.repo.get_owned_by_id(user_id, category_id)
        if not cat:
            accessible = self.repo.get_accessible_by_id(user_id, category_id)
            if accessible and accessible.is_system_default:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="System default categories cannot be deleted.",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )

        usage = self.repo.count_usage(user_id, category_id)
        in_use_total = usage["transactions"] + usage["recurring"] + usage["budgets"]
        if in_use_total > 0:
            if not reassign_to_category_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Category is in use by {usage['transactions']} transaction(s), "
                        f"{usage['recurring']} recurring rule(s), and {usage['budgets']} budget(s). "
                        "Provide reassign_to_category_id to safely reassign records before deleting."
                    ),
                )
            if reassign_to_category_id == category_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Reassignment target category must be different from the deleted category.",
                )
            target = self.repo.get_accessible_by_id(user_id, reassign_to_category_id)
            if not target:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reassignment target category not found.",
                )
            if target.type != cat.type:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Reassignment target category must have the same type (income/expense).",
                )
            self.repo.reassign_references(user_id, category_id, target.id)

        self.repo.delete(cat)
        self.db.commit()

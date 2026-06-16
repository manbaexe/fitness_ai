"""Summary routes — daily and range-based nutrition summaries."""

from fastapi import APIRouter, HTTPException
from services.meal_service import get_daily_summary, get_meals_in_range

router = APIRouter(prefix="/summary", tags=["summary"])


@router.get("/daily")
def daily_summary_route(user_id: str, date: str = None):
    """Get a day's meals with totals and remaining macro budget.
    `date` is YYYY-MM-DD; defaults to today."""
    result = get_daily_summary(user_id, target_date=date)
    if result is None:
        raise HTTPException(status_code=404, detail="User not found")
    return result


@router.get("/range")
def range_summary_route(user_id: str, start: str, end: str):
    """Get meals between two dates (YYYY-MM-DD, inclusive)."""
    return get_meals_in_range(user_id, start_date=start, end_date=end)

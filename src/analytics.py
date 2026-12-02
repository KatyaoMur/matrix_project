"""Статистика и прогноз по истории расчётов матриц."""

import json
import os

import pandas as pd
from pymongo import MongoClient

from src.mongo_storage import COLLECTION_NAME, DATABASE_NAME, MONGO_URI

FIELDS = ["rows", "columns", "positive_count", "created_at"]
FORECAST_DAYS = 3


def summarize(records):
    """Рассчитать сводные показатели и прогноз по календарным дням UTC."""
    frame = pd.DataFrame.from_records(records, columns=FIELDS)
    total = len(frame)
    elements = int((frame["rows"] * frame["columns"]).sum())
    positive = int(frame["positive_count"].sum())

    days = pd.to_datetime(frame["created_at"], utc=True).dt.normalize()
    counts = days.value_counts().sort_index()
    forecast = None

    if not counts.empty:
        first_day, last_day = counts.index[[0, -1]]
        if (last_day - first_day).days + 1 >= FORECAST_DAYS:
            window = pd.date_range(end=last_day, periods=FORECAST_DAYS, freq="D")
            recent_counts = counts.reindex(window, fill_value=0)
            next_day = last_day + pd.Timedelta(days=1)
            forecast = {
                "date": next_day.date().isoformat(),
                "calculations": round(float(recent_counts.mean()), 2),
            }

    return {
        "total_calculations": total,
        "total_elements": elements,
        "total_positive": positive,
        "positive_share_percent": round(100 * positive / elements, 2)
        if elements else None,
        "average_positive_per_calculation": round(positive / total, 2)
        if total else None,
        "calculations_by_day": {
            day.date().isoformat(): int(count) for day, count in counts.items()
        },
        "forecast_next_day": forecast,
    }


def main():
    """Вывести статистику по сохранённым расчётам."""
    uri = os.getenv("MONGODB_URI", MONGO_URI)
    projection = {field: 1 for field in FIELDS}
    projection["_id"] = 0

    with MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True) as client:
        collection = client[DATABASE_NAME][COLLECTION_NAME]
        report = summarize(collection.find({}, projection))

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

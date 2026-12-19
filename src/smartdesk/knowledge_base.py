import json

from smartdesk.config import DATA_DIR
from smartdesk.schemas import KnowledgeArticle


def load_knowledge_base() -> list[KnowledgeArticle]:
    articles = []
    seen_ids = set()

    for file_path in sorted(DATA_DIR.glob("*.json")):

        with open(file_path, "r", encoding="utf-8") as file:
            records = json.load(file)

        for record in records:
            article = KnowledgeArticle.model_validate(record)

            if article.id in seen_ids:
                raise ValueError(
                    f"Duplicate article ID: {article.id}"
                )

            seen_ids.add(article.id)
            articles.append(article)

    if not articles:
        raise ValueError("Knowledge base is empty")

    return articles
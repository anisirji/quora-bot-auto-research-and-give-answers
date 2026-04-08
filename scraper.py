from serpapi import GoogleSearch
from config import SERP_API_KEY, SEARCH_QUERIES


def search_quora(query, num_results=10):
    """Run a single SerpAPI search and return Quora question results."""
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERP_API_KEY,
        "num": num_results,
    }
    results = GoogleSearch(params).get_dict()
    questions = []
    for r in results.get("organic_results", []):
        link = r.get("link", "")
        if "quora.com" not in link:
            continue
        title = r.get("title", "").replace(" - Quora", "").strip()
        questions.append({"title": title, "url": link})
    return questions


def extract_all(num_per_query=10):
    """Run all optimized queries (3-4 API calls total) and deduplicate."""
    all_questions = []
    seen_urls = set()

    for i, query in enumerate(SEARCH_QUERIES):
        print(f"  [{i+1}/{len(SEARCH_QUERIES)}] {query[:60]}...")
        try:
            results = search_quora(query, num_results=num_per_query)
            for q in results:
                if q["url"] not in seen_urls:
                    seen_urls.add(q["url"])
                    all_questions.append(q)
        except Exception as e:
            print(f"    Error: {e}")

    return all_questions

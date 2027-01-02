# Current Affairs content format

Create one JSON file per publication date, named `YYYY-MM-DD.json`.

Minimum structure:

```json
{
  "date": "2027-01-02",
  "language": "gu",
  "status": "draft",
  "title": "દૈનિક વર્તમાન પ્રવાહ",
  "sections": [
    {
      "category": "Gujarat",
      "priority": "HIGH",
      "title": "વિષયનું શીર્ષક",
      "summary": "સરળ ગુજરાતી સારાંશ.",
      "why_it_matters": "GSSSB CCE માટે તેનું મહત્વ.",
      "key_facts": ["તથ્ય 1", "તથ્ય 2"],
      "image_url": null,
      "sources": [
        {"title": "મૂળ સરકારી સ્રોત", "url": "https://example.gov.in", "published_at": "2027-01-02"}
      ]
    }
  ],
  "mcqs": [
    {
      "question": "પ્રશ્ન લખો",
      "options": {"A": "વિકલ્પ A", "B": "વિકલ્પ B", "C": "વિકલ્પ C", "D": "વિકલ્પ D"},
      "answer": "A",
      "explanation": "સમજૂતી",
      "source_url": "https://example.gov.in"
    }
  ]
}
```

The PDF builder only publishes files with `"status": "approved"`. This is deliberate: the scheduled job must not publish unreviewed facts or automatically invented MCQs. Every factual item should have a source URL. Prefer official Gujarat Government, PIB, ministry, RBI, ISRO, Election Commission and other primary sources.


Date handling:
- `date` is the issue/review date.
- Each section's `event_date` records when the event happened or took effect. Use null or an explicit unknown note when the source does not specify it.
- Each source's `published_at` records when that source was published. Never treat a report's publication date as the event date.

import asyncio


def test_integrity_endpoint_is_registered():
    from api.main import app, embedding_integrity

    class Empty:
        async def execute(self, query):
            class Result:
                def all(self):
                    return []

            return Result()

    assert "/analysis/embedding-integrity" in [r.path for r in app.routes]
    assert asyncio.run(embedding_integrity(Empty())) == {"checked": 0, "skipped_other_model": 0, "tampered": []}

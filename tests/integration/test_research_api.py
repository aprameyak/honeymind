import asyncio


def test_research_metrics_on_an_empty_database():
    from api.main import research

    class Empty:
        async def execute(self, query):
            class Result:
                def all(self):
                    return []

                def scalars(self):
                    return self

            return Result()

    out = asyncio.run(research(Empty()))
    assert out["responses"] == {} and out["quarantined"] == {} and out["mean_command_latency_ms"] == 0.0

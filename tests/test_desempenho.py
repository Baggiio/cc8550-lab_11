import statistics

from main import ECommerceSystem


def test_tempo_resposta_p95_menor_que_meta():
    system = ECommerceSystem()
    metrics = system.simulate_response_times(
        num_requests=2000,
        concurrent_users=900,
        seed=2024,
    )

    print(
        f"[Desempenho] media={metrics.average_ms:.2f}ms "
        f"p95={metrics.p95_ms:.2f}ms max={metrics.max_ms:.2f}ms",
    )

    assert metrics.p95_ms < 500
    assert metrics.average_ms < 350
    assert statistics.median(metrics.response_times_ms) < 300

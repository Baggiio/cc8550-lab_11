from main import ECommerceSystem


def test_throughput_black_friday_superior_meta():
    system = ECommerceSystem()
    metrics = system.simulate_load(
        concurrent_users=10_000,
        duration_seconds=60,
        seed=17,
    )

    print(
        f"[Carga] throughput={metrics.throughput_req_s:.2f} req/s "
        f"eficiencia={metrics.efficiency*100:.2f}% "
        f"total_processado={metrics.total_requests}",
    )

    assert metrics.throughput_req_s > 2000
    assert metrics.efficiency >= 0.9

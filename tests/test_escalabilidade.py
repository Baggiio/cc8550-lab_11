from main import ECommerceSystem


def test_eficiencia_horizontal_acima_80_por_cento():
    system = ECommerceSystem()
    metrics = system.simulate_scaling(
        base_instances=4,
        scaled_instances=8,
        base_users=8_000,
        seed=42,
    )

    print(
        f"[Escalabilidade] base={metrics.base_throughput:.2f} req/s "
        f"escalado={metrics.scaled_throughput:.2f} req/s "
        f"eficiencia={metrics.horizontal_efficiency:.2f}%",
    )

    assert metrics.horizontal_efficiency > 80
    assert metrics.scaled_users == 16_000

from main import ECommerceSystem


def test_rate_limiting_bloqueia_ips_acima_limite():
    system = ECommerceSystem()
    requests = {
        "198.51.100.10": 80,
        "203.0.113.7": 120,
        "192.0.2.55": 220,
    }

    metrics = system.enforce_rate_limiting(requests)

    print(
        f"[Seguranca] bloqueados={metrics.total_blocked} "
        f"detalhes={metrics.blocked_by_ip}",
    )

    assert metrics.blocked_by_ip["198.51.100.10"] == 0
    assert metrics.blocked_by_ip["203.0.113.7"] == 20
    assert metrics.blocked_by_ip["192.0.2.55"] == 120
    assert metrics.total_blocked == 140

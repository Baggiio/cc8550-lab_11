from main import ECommerceSystem


def test_ponto_quebra_acima_da_meta():
    system = ECommerceSystem()
    break_point, history = system.find_break_point(start_users=12_000, step=1000)

    ultimo_snapshot = history[-1]
    print(
        f"[Estresse] ponto_quebra={break_point} usuarios "
        f"ultima_eficiencia={ultimo_snapshot[1]*100:.2f}%",
    )

    assert break_point > 15_000
    assert all(efficiency > 0.6 for _, efficiency in history[:-1])

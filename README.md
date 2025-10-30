# Atividade 11 - Testes não funcionais: desempenho, carga, estresse, escalabilidade e segurança

- Cauan Sousa - 24.124.084-5
- Enzo Bozzani - 24.122.020-1
- Gustavo Bagio - 24.122.012-8
- Paulo Vinicius - 24.122.042-5

## Plano de teste

**Cenario Black Friday**
- Plataforma de e-commerce com 10.000 usuarios simultaneos estimados.
- Requisitos nao funcionais: P95 < 500 ms, throughput sustentado > 2000 req/s, ponto de quebra > 15.000 usuarios, eficiencia horizontal > 80%, rate limiting de 100 req/min/IP.
- Janela de observacao de 60 segundos por ensaio.

**Tipos de teste e metricas**
- Desempenho (tempo de resposta): valida se 95% das respostas ficam abaixo de 500 ms.
- Carga (throughput sustentado): garante > 2000 requisicoes por segundo com 10.000 usuarios.
- Estresse (ponto de quebra): identifica quando a eficiencia do cluster cai abaixo de 60%.
- Escalabilidade (eficiencia horizontal): compara throughput por instancia ao dobrar a frota.
- Seguranca (rate limiting): verifica bloqueio acima de 100 requisicoes por minuto por IP.

## Implementacao

**Simulador principal**
- `main.py` define `ECommerceSystem`, responsavel por gerar latencia sintetica, throughput e efeitos de sobrecarga.
- Metodos principais:
  - `simulate_response_times` retorna distribuicao de latencias.
  - `simulate_load` calcula throughput e eficiencia observada.
  - `find_break_point` retorna o primeiro volume de usuarios com eficiencia < 60%.
  - `simulate_scaling` estima ganho de throughput por instancia apos scale-out.
  - `enforce_rate_limiting` aplica a politica de 100 req/min/IP.
- Funcoes auxiliares: `percentile` e dataclasses para consolidar metricas.

**Testes automatizados (pytest)**

`tests/test_desempenho.py`
```python
def test_tempo_resposta_p95_menor_que_meta():
    system = ECommerceSystem()
    metrics = system.simulate_response_times(
        num_requests=2000,
        concurrent_users=900,
        seed=2024,
    )
    assert metrics.p95_ms < 500
    assert metrics.average_ms < 350
    assert statistics.median(metrics.response_times_ms) < 300
```

`tests/test_carga.py`
```python
def test_throughput_black_friday_superior_meta():
    system = ECommerceSystem()
    metrics = system.simulate_load(
        concurrent_users=10_000,
        duration_seconds=60,
        seed=17,
    )
    assert metrics.throughput_req_s > 2000
    assert metrics.efficiency >= 0.9
```

`tests/test_estresse.py`
```python
def test_ponto_quebra_acima_da_meta():
    system = ECommerceSystem()
    break_point, history = system.find_break_point(start_users=12_000, step=1000)
    assert break_point > 15_000
    assert all(efficiency > 0.6 for _, efficiency in history[:-1])
```

`tests/test_escalabilidade.py`
```python
def test_eficiencia_horizontal_acima_80_por_cento():
    system = ECommerceSystem()
    metrics = system.simulate_scaling(
        base_instances=4,
        scaled_instances=8,
        base_users=8_000,
        seed=42,
    )
    assert metrics.horizontal_efficiency > 80
    assert metrics.scaled_users == 16_000
```

`tests/test_seguranca.py`
```python
def test_rate_limiting_bloqueia_ips_acima_limite():
    system = ECommerceSystem()
    requests = {
        "198.51.100.10": 80,
        "203.0.113.7": 120,
        "192.0.2.55": 220,
    }
    metrics = system.enforce_rate_limiting(requests)
    assert metrics.blocked_by_ip["198.51.100.10"] == 0
    assert metrics.blocked_by_ip["203.0.113.7"] == 20
    assert metrics.blocked_by_ip["192.0.2.55"] == 120
```

## Execucao dos testes
1. Criar ambiente virtual: `python -m venv .venv`
2. Ativar: `source .venv/bin/activate`
3. Instalar dependencias: `pip install -r requirements.txt`
4. Executar test suite com metricas impressas: `pytest -s`

## Saida dos testes (`pytest -s`)
```
tests/test_carga.py [Carga] throughput=2499.68 req/s eficiencia=99.64% total_processado=150528
tests/test_desempenho.py [Desempenho] media=181.59ms p95=279.52ms max=399.27ms
tests/test_escalabilidade.py [Escalabilidade] base=2037.18 req/s escalado=3691.20 req/s eficiencia=90.60%
tests/test_estresse.py [Estresse] ponto_quebra=16000 usuarios ultima_eficiencia=57.27%
tests/test_seguranca.py [Seguranca] bloqueados=140 detalhes={'198.51.100.10': 0, '203.0.113.7': 20, '192.0.2.55': 120}
```

## Resultados das metricas

| Tipo           | Metricas coletadas                                        | Meta                         | Resultado                      | Status   |
| -------------- | --------------------------------------------------------- | ---------------------------- | ------------------------------ | -------- |
| Desempenho     | P95=279.52 ms, media=181.59 ms, max=399.27 ms             | P95 < 500 ms                 | Dentro do limite               | Aprovado |
| Carga          | Throughput=2499.68 req/s, eficiencia=99.64%               | > 2000 req/s                 | Acima da meta                  | Aprovado |
| Estresse       | Ponto de quebra=16.000 usuarios                           | > 15.000 usuarios            | Acima do alvo                  | Aprovado |
| Escalabilidade | Eficiencia horizontal=90.60%, usuarios escalados=16.000   | > 80%                        | Desempenho linear preservado   | Aprovado |
| Seguranca      | Bloqueados=140 (20 + 120), limite=100 req/min/IP          | Bloquear acima de 100 req/IP | Politica aplicada corretamente | Aprovado |

## Analise de aprovacao
- `Desempenho`: margem confortavel (P95 ~ 280 ms) com piores casos abaixo do limite de 500 ms.
- `Carga`: throughput sustentado aproximado de 2.5k req/s garante folga para o objetivo de 2k.
- `Estresse`: degradacao marcada a partir de 16k usuarios, respeitando o requisito de > 15k.
- `Escalabilidade`: duplicar instancias quase dobra o throughput por instancia (90.6% de eficiencia).
- `Seguranca`: requests excedentes sao bloqueadas, mantendo o rate limit em 100 req/min/IP.

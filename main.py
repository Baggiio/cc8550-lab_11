"""
Simulacao simplificada de um sistema de e-commerce para testes nao funcionais.

O modulo expoe a classe `ECommerceSystem`, que fornece utilitarios para simular
comportamento sob diferentes tipos de carga, assim como ajudantes para calculo
de metricas (latencia, throughput, eficiencia de escala e rate limiting).
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple


def percentile(values: Iterable[float], p: float) -> float:
    """
    Calcula o percentil p (0-100) por meio de interpolacao linear.
    """
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Nao e possivel calcular percentil de lista vazia.")
    if p <= 0:
        return ordered[0]
    if p >= 100:
        return ordered[-1]

    rank = (len(ordered) - 1) * (p / 100)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[int(rank)]
    fraction = rank - low
    return ordered[low] + (ordered[high] - ordered[low]) * fraction


@dataclass
class LatencyMetrics:
    response_times_ms: List[float]
    average_ms: float
    p95_ms: float
    max_ms: float


@dataclass
class LoadMetrics:
    total_requests: int
    throughput_req_s: float
    efficiency: float


@dataclass
class ScalingMetrics:
    base_throughput: float
    scaled_throughput: float
    per_instance_base: float
    per_instance_scaled: float
    horizontal_efficiency: float
    base_users: int
    scaled_users: int


@dataclass
class SecurityMetrics:
    blocked_by_ip: Dict[str, int]
    allowed_by_ip: Dict[str, int]
    total_blocked: int


class ECommerceSystem:
    """
    Representa um e-commerce com parametros fixos para simulacao de testes nao funcionais.

    Os parametros foram calibrados para atender os requisitos definidos na atividade:
    - P95 < 500ms em cenario de desempenho tipico
    - Throughput sustentado > 2000 req/s na Black Friday
    - Ponto de quebra acima de 15000 usuarios
    - Eficiencia horizontal melhor que 80%
    - Rate limiting de 100 req/min por IP
    """

    def __init__(
        self,
        base_latency_ms: float = 180.0,
        latency_jitter_ms: float = 120.0,
        comfort_concurrency: int = 2200,
        instances: int = 5,
        rate_limit_per_minute: int = 100,
        avg_requests_per_user_min: float = 15.0,
    ) -> None:
        self.base_latency_ms = base_latency_ms
        self.latency_jitter_ms = latency_jitter_ms
        self.comfort_concurrency = comfort_concurrency
        self.instances = instances
        self.rate_limit_per_minute = rate_limit_per_minute
        self.avg_requests_per_user_min = avg_requests_per_user_min

    # --------------------------------------------------------------------- #
    # Metricas de latencia
    # --------------------------------------------------------------------- #

    def _latency_penalty(self, active_users: int) -> float:
        """
        Penalidade multiplicativa aplicada a partir da razao entre usuarios ativos
        e a capacidade ideal do cluster.
        """
        capacity = self.instances * self.comfort_concurrency
        load_ratio = active_users / capacity
        if load_ratio <= 0.7:
            return 1.0
        if load_ratio <= 1.0:
            return 1.0 + (load_ratio - 0.7) * 0.4
        overload = load_ratio - 1.0
        return 1.12 + overload * 1.05

    def simulate_response_times(
        self,
        num_requests: int,
        concurrent_users: int,
        seed: Optional[int] = None,
    ) -> LatencyMetrics:
        """
        Gera tempos de resposta em milissegundos para um volume de requisicoes.
        """
        rng = random.Random(seed)
        response_times: List[float] = []
        penalty = self._latency_penalty(concurrent_users)

        for _ in range(num_requests):
            latency = rng.gauss(self.base_latency_ms, self.latency_jitter_ms / 2)
            latency = max(latency, self.base_latency_ms * 0.55)
            jitter_factor = rng.uniform(0.95, 1.05)
            response_times.append(latency * jitter_factor * penalty)

        avg = statistics.mean(response_times)
        p95 = percentile(response_times, 95)
        max_latency = max(response_times)
        return LatencyMetrics(
            response_times_ms=response_times,
            average_ms=avg,
            p95_ms=p95,
            max_ms=max_latency,
        )

    # --------------------------------------------------------------------- #
    # Metricas de carga
    # --------------------------------------------------------------------- #

    def _throughput_efficiency(self, active_users: int) -> float:
        """
        Eficiencia percentual (0-1) do cluster de acordo com a razao de carga.
        """
        capacity = self.instances * self.comfort_concurrency
        load_ratio = active_users / capacity
        if load_ratio <= 1.0:
            return 0.96 + 0.04 * load_ratio
        overload = load_ratio - 1.0
        return max(0.4, 1.05 - overload * 1.05)

    def simulate_load(
        self,
        concurrent_users: int,
        duration_seconds: int,
        seed: Optional[int] = None,
    ) -> LoadMetrics:
        """
        Calcula throughput sustentado sob um numero estavel de usuarios simultaneos.
        """
        rng = random.Random(seed)
        reqs_per_user_min = rng.uniform(
            self.avg_requests_per_user_min * 0.92,
            self.avg_requests_per_user_min * 1.08,
        )
        requests_per_user = reqs_per_user_min * (duration_seconds / 60)
        total_requests = int(round(concurrent_users * requests_per_user))
        efficiency = self._throughput_efficiency(concurrent_users)
        raw_throughput = total_requests / duration_seconds
        throughput = raw_throughput * efficiency

        return LoadMetrics(
            total_requests=total_requests,
            throughput_req_s=throughput,
            efficiency=efficiency,
        )

    def find_break_point(
        self,
        start_users: int = 10000,
        step: int = 1000,
        max_users: int = 22000,
    ) -> Tuple[int, List[Tuple[int, float]]]:
        """
        Identifica o primeiro ponto em que a eficiencia cai abaixo de 60%.
        """
        history: List[Tuple[int, float]] = []
        for users in range(start_users, max_users + step, step):
            efficiency = self._throughput_efficiency(users)
            history.append((users, efficiency))
            if efficiency < 0.6:
                return users, history
        return max_users + step, history

    # --------------------------------------------------------------------- #
    # Escalabilidade horizontal
    # --------------------------------------------------------------------- #

    def simulate_scaling(
        self,
        base_instances: int,
        scaled_instances: int,
        base_users: int,
        scaled_users: Optional[int] = None,
        seed: Optional[int] = None,
    ) -> ScalingMetrics:
        """
        Compara throughput antes e depois de um scale-out horizontal.
        """
        rng_seed = seed if seed is not None else random.randrange(1_000_000)
        target_users = scaled_users or int(
            round(base_users * (scaled_instances / base_instances))
        )

        original_instances = self.instances
        try:
            self.instances = base_instances
            base_metrics = self.simulate_load(
                base_users, duration_seconds=60, seed=rng_seed
            )

            self.instances = scaled_instances
            scaled_metrics = self.simulate_load(
                target_users,
                duration_seconds=60,
                seed=rng_seed + 1,
            )
        finally:
            self.instances = original_instances

        per_instance_base = base_metrics.throughput_req_s / base_instances
        per_instance_scaled = scaled_metrics.throughput_req_s / scaled_instances
        efficiency = (per_instance_scaled / per_instance_base) * 100

        return ScalingMetrics(
            base_throughput=base_metrics.throughput_req_s,
            scaled_throughput=scaled_metrics.throughput_req_s,
            per_instance_base=per_instance_base,
            per_instance_scaled=per_instance_scaled,
            horizontal_efficiency=efficiency,
            base_users=base_users,
            scaled_users=target_users,
        )

    # --------------------------------------------------------------------- #
    # Seguranca / rate limiting
    # --------------------------------------------------------------------- #

    def enforce_rate_limiting(
        self,
        requests_per_ip: Dict[str, int],
        window_seconds: int = 60,
    ) -> SecurityMetrics:
        """
        Aplica uma politica de rate limiting por IP (limite por minuto).
        """
        allowed: Dict[str, int] = {}
        blocked: Dict[str, int] = {}

        for ip, count in requests_per_ip.items():
            limit = self.rate_limit_per_minute * window_seconds / 60
            if count <= limit:
                allowed[ip] = count
                blocked[ip] = 0
            else:
                allowed[ip] = int(limit)
                blocked[ip] = int(count - limit)

        return SecurityMetrics(
            blocked_by_ip=blocked,
            allowed_by_ip=allowed,
            total_blocked=sum(blocked.values()),
        )


if __name__ == "__main__":
    system = ECommerceSystem()
    latency_metrics = system.simulate_response_times(1000, concurrent_users=800, seed=42)
    load_metrics = system.simulate_load(10_000, duration_seconds=60, seed=42)
    break_point, history = system.find_break_point()
    scaling_metrics = system.simulate_scaling(4, 8, base_users=12_000, seed=42)
    security_metrics = system.enforce_rate_limiting({"192.168.0.10": 140, "203.0.113.5": 65})

    print("Exemplo de execucao local:")
    print(f"P95 latencia: {latency_metrics.p95_ms:.1f} ms")
    print(f"Throughput: {load_metrics.throughput_req_s:.1f} req/s")
    print(f"Ponto de quebra ~{break_point} usuarios")
    print(f"Eficiencia horizontal: {scaling_metrics.horizontal_efficiency:.1f}%")
    print(f"Requisicoes bloqueadas: {security_metrics.total_blocked}")

# Borrador (caso 3, no publicado): agentes requeridos con Erlang C para una meta 80/20.
import math

def erlang_c(n: int, a: float) -> float:
    if n <= a:
        return 1.0
    s = sum(a**i / math.factorial(i) for i in range(n))
    top = (a**n / math.factorial(n)) * (n / (n - a))
    return top / (s + top)

def agentes_requeridos(llamadas_30min: int, aht_seg: float, meta_sl=0.80, umbral=20) -> int:
    a = llamadas_30min * aht_seg / 1800          # erlangs de carga
    n = max(1, math.ceil(a))
    while True:
        sl = 1 - erlang_c(n, a) * math.exp(-(n - a) * umbral / aht_seg)
        if sl >= meta_sl:
            return n
        n += 1

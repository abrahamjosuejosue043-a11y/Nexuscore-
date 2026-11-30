"""Safe declarative simulation engine for Nexuscore Product Factory.

Only bounded numeric state transitions are supported. No Python/JavaScript source,
eval, imports, network access, filesystem access, or external side effects are allowed.
"""
from __future__ import annotations

import math
import re
from typing import Any

SIMULATION_SCHEMA_VERSION = "1.0"
MAX_STATE_VARIABLES = 20
MAX_PARAMETERS = 12
MAX_RULES = 24
MAX_METRICS = 12
MAX_STEPS = 1000
MAX_ABSOLUTE_VALUE = 1_000_000_000_000
_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_OPERATIONS = {
    "somar", "subtrair", "multiplicar", "dividir", "definir",
    "minimo", "maximo", "variacao_percentual",
}
_COMPARATORS = {"lt", "lte", "gt", "gte", "eq", "neq"}


class SimulationError(ValueError):
    """Raised when a simulation model or state violates the safe execution contract."""


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SimulationError(f"Valor numérico inválido: {field}.")
    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise SimulationError(f"Valor fora do limite permitido: {field}.") from exc
    if not math.isfinite(result) or abs(result) > MAX_ABSOLUTE_VALUE:
        raise SimulationError(f"Valor fora do limite permitido: {field}.")
    return result


def _key(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _KEY_PATTERN.fullmatch(value.strip()):
        raise SimulationError(f"Identificador inválido: {field}.")
    return value.strip()


def _label(value: Any, field: str, maximum: int = 160) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SimulationError(f"Texto obrigatório ausente: {field}.")
    return value.strip()[:maximum]


def normalize_simulation_model(payload: Any) -> dict[str, Any]:
    """Validates a declarative numeric model; never accepts executable source code."""
    if not isinstance(payload, dict):
        raise SimulationError("O modelo de simulação precisa ser um objeto JSON.")

    title = _label(payload.get("titulo"), "titulo")
    description = _label(payload.get("descricao"), "descricao", 1000)
    time_unit = _label(payload.get("unidade_tempo"), "unidade_tempo", 40)

    raw_state = payload.get("estado_inicial")
    if not isinstance(raw_state, dict) or not 1 <= len(raw_state) <= MAX_STATE_VARIABLES:
        raise SimulationError("O estado inicial deve conter de 1 a 20 variáveis numéricas.")
    initial_state: dict[str, float] = {}
    for raw_key, raw_value in raw_state.items():
        key = _key(raw_key, "estado_inicial")
        if key in initial_state:
            raise SimulationError("Variáveis de estado duplicadas.")
        initial_state[key] = _number(raw_value, f"estado_inicial.{key}")

    raw_parameters = payload.get("parametros", [])
    if not isinstance(raw_parameters, list) or len(raw_parameters) > MAX_PARAMETERS:
        raise SimulationError("O modelo pode conter no máximo 12 parâmetros.")
    parameters = []
    parameter_keys: set[str] = set()
    for item in raw_parameters:
        if not isinstance(item, dict):
            raise SimulationError("Parâmetro inválido.")
        key = _key(item.get("chave"), "parametros.chave")
        if key in parameter_keys or key in initial_state:
            raise SimulationError("Chave de parâmetro duplicada ou conflitante.")
        minimum = _number(item.get("minimo"), f"parametros.{key}.minimo")
        maximum = _number(item.get("maximo"), f"parametros.{key}.maximo")
        default = _number(item.get("valor_inicial"), f"parametros.{key}.valor_inicial")
        increment = _number(item.get("passo"), f"parametros.{key}.passo")
        if minimum > maximum or not minimum <= default <= maximum or increment <= 0:
            raise SimulationError(f"Limites ou passo inválidos para o parâmetro {key}.")
        parameter_keys.add(key)
        parameters.append({
            "chave": key,
            "nome": _label(item.get("nome"), f"parametros.{key}.nome"),
            "valor_inicial": default,
            "minimo": minimum,
            "maximo": maximum,
            "passo": increment,
        })

    available_keys = set(initial_state) | parameter_keys
    raw_rules = payload.get("regras")
    if not isinstance(raw_rules, list) or not 1 <= len(raw_rules) <= MAX_RULES:
        raise SimulationError("O modelo deve conter de 1 a 24 regras.")
    rules = []
    for index, item in enumerate(raw_rules):
        if not isinstance(item, dict):
            raise SimulationError("Regra de simulação inválida.")
        target = _key(item.get("alvo"), f"regras[{index}].alvo")
        operation = item.get("operacao")
        if target not in initial_state or not isinstance(operation, str) or operation not in _OPERATIONS:
            raise SimulationError(f"Alvo ou operação não permitida na regra {index + 1}.")
        source = item.get("origem")
        literal = item.get("valor")
        if (source is None) == (literal is None):
            raise SimulationError("Cada regra deve definir exatamente uma origem ou um valor.")
        normalized_rule: dict[str, Any] = {"alvo": target, "operacao": operation}
        if source is not None:
            source = _key(source, f"regras[{index}].origem")
            if source not in available_keys:
                raise SimulationError(f"Origem desconhecida na regra {index + 1}.")
            normalized_rule["origem"] = source
        else:
            normalized_rule["valor"] = _number(literal, f"regras[{index}].valor")

        raw_conditions = item.get("condicoes", [])
        if not isinstance(raw_conditions, list) or len(raw_conditions) > 4:
            raise SimulationError("Cada regra aceita no máximo quatro condições.")
        conditions = list(raw_conditions)
        if item.get("condicao") is not None:
            if conditions:
                raise SimulationError("Use condicao ou condicoes, não ambos.")
            conditions = [item["condicao"]]
        normalized_conditions = []
        for condition_index, condition in enumerate(conditions):
            if not isinstance(condition, dict):
                raise SimulationError("Condição de regra inválida.")
            variable = _key(
                condition.get("variavel"),
                f"regras[{index}].condicoes[{condition_index}].variavel",
            )
            comparator = condition.get("operador")
            if variable not in available_keys or not isinstance(comparator, str) or comparator not in _COMPARATORS:
                raise SimulationError(f"Condição não permitida na regra {index + 1}.")
            has_literal = condition.get("valor") is not None
            has_source = condition.get("origem") is not None
            if has_literal == has_source:
                raise SimulationError("Cada condição deve comparar com um valor ou outra variável.")
            normalized_condition = {"variavel": variable, "operador": comparator}
            if has_source:
                source_key = _key(condition.get("origem"), f"regras[{index}].condicoes.origem")
                if source_key not in available_keys:
                    raise SimulationError(f"Origem desconhecida na condição da regra {index + 1}.")
                normalized_condition["origem"] = source_key
            else:
                normalized_condition["valor"] = _number(
                    condition.get("valor"), f"regras[{index}].condicoes.valor"
                )
            normalized_conditions.append(normalized_condition)
        if len(normalized_conditions) == 1:
            normalized_rule["condicao"] = normalized_conditions[0]
        elif normalized_conditions:
            normalized_rule["condicoes"] = normalized_conditions
        rules.append(normalized_rule)

    raw_metrics = payload.get("metricas")
    if not isinstance(raw_metrics, list) or not 1 <= len(raw_metrics) <= MAX_METRICS:
        raise SimulationError("O modelo deve conter de 1 a 12 métricas.")
    metrics = []
    metric_keys: set[str] = set()
    for item in raw_metrics:
        if not isinstance(item, dict):
            raise SimulationError("Métrica inválida.")
        key = _key(item.get("chave"), "metricas.chave")
        variable = _key(item.get("variavel"), f"metricas.{key}.variavel")
        if key in metric_keys or variable not in initial_state:
            raise SimulationError("Métrica duplicada ou variável desconhecida.")
        metric_keys.add(key)
        metrics.append({
            "chave": key,
            "nome": _label(item.get("nome"), f"metricas.{key}.nome"),
            "variavel": variable,
            "unidade": str(item.get("unidade") or "")[:40],
        })

    return {
        "schema_version": SIMULATION_SCHEMA_VERSION,
        "titulo": title,
        "descricao": description,
        "unidade_tempo": time_unit,
        "estado_inicial": initial_state,
        "parametros": parameters,
        "regras": rules,
        "metricas": metrics,
    }


def _condition_matches(condition: dict[str, Any], values: dict[str, float]) -> bool:
    left = values[condition["variavel"]]
    right = values[condition["origem"]] if "origem" in condition else condition["valor"]
    return {
        "lt": left < right,
        "lte": left <= right,
        "gt": left > right,
        "gte": left >= right,
        "eq": left == right,
        "neq": left != right,
    }[condition["operador"]]


def step_simulation(
    model: Any,
    state: dict[str, Any] | None = None,
    parameters: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Applies exactly one bounded simulation tick and returns the new state."""
    spec = normalize_simulation_model(model)
    current = dict(spec["estado_inicial"])
    if state is not None:
        if not isinstance(state, dict) or set(state) != set(current):
            raise SimulationError("O estado recebido não corresponde ao modelo.")
        current = {key: _number(value, f"estado.{key}") for key, value in state.items()}

    parameter_values = {item["chave"]: item["valor_inicial"] for item in spec["parametros"]}
    if parameters is not None:
        if not isinstance(parameters, dict) or set(parameters) - set(parameter_values):
            raise SimulationError("Parâmetro desconhecido.")
        for key, value in parameters.items():
            number = _number(value, f"parametros.{key}")
            definition = next(item for item in spec["parametros"] if item["chave"] == key)
            if not definition["minimo"] <= number <= definition["maximo"]:
                raise SimulationError(f"Parâmetro fora dos limites: {key}.")
            parameter_values[key] = number

    values = {**current, **parameter_values}
    next_state = dict(current)
    for rule in spec["regras"]:
        condition = rule.get("condicao")
        conditions = rule.get("condicoes", [])
        if condition and not _condition_matches(condition, values):
            continue
        if conditions and not all(_condition_matches(item, values) for item in conditions):
            continue
        operand = values[rule["origem"]] if "origem" in rule else rule["valor"]
        target = next_state[rule["alvo"]]
        operation = rule["operacao"]
        if operation == "somar":
            result = target + operand
        elif operation == "subtrair":
            result = target - operand
        elif operation == "multiplicar":
            result = target * operand
        elif operation == "dividir":
            if operand == 0:
                raise SimulationError("Divisão por zero bloqueada durante a simulação.")
            result = target / operand
        elif operation == "definir":
            result = operand
        elif operation == "minimo":
            result = min(target, operand)
        elif operation == "maximo":
            result = max(target, operand)
        else:
            result = target + (target * operand / 100.0)
        next_state[rule["alvo"]] = _number(result, f"resultado.{rule['alvo']}")
        values[rule["alvo"]] = next_state[rule["alvo"]]
    return next_state


def run_simulation(
    model: Any,
    steps: int = 10,
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Runs a deterministic, bounded simulation and returns its full numeric history."""
    spec = normalize_simulation_model(model)
    if isinstance(steps, bool) or not isinstance(steps, int) or not 0 <= steps <= MAX_STEPS:
        raise SimulationError(f"A simulação aceita de 0 a {MAX_STEPS} passos por execução.")
    state = dict(spec["estado_inicial"])
    history = [dict(state)]
    for _ in range(steps):
        state = step_simulation(spec, state, parameters)
        history.append(dict(state))
    combined = {**state}
    if parameters:
        combined.update(parameters)
    metrics = [
        {
            "chave": item["chave"],
            "nome": item["nome"],
            "valor": combined[item["variavel"]],
            "unidade": item["unidade"],
        }
        for item in spec["metricas"]
    ]
    return {
        "status": "simulacao_concluida",
        "passos": steps,
        "estado_final": state,
        "historico": history,
        "metricas": metrics,
        "execucao_real": False,
        "efeitos_externos": False,
    }

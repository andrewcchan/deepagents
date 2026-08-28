"""Physical phenomenon prediction and observation accuracy agent example.

This example demonstrates using Deep Agents to predict physical phenomena (AC house
precooling thermal dynamics and gas price timing optimization), execute actions based
on predictions, observe real-world outcomes, and measure prediction accuracy.
"""

from __future__ import annotations

import argparse
import asyncio
import math
from pathlib import Path
import random
import sys
from typing import Any, Dict, List

# Ensure deepagents and repo root are accessible
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR / "libs" / "deepagents") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "libs" / "deepagents"))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from deepagents import create_deep_agent  # noqa: E402
from langchain_core.tools import tool  # noqa: E402

# ============================================================================
# Physical Simulation Models
# ============================================================================

def simulate_ac_precooling_physics(
    initial_temp: float = 75.0,
    target_precool_temp: float = 68.0,
    precool_hours: float = 3.0,
    peak_start_hour: float = 14.0,
    peak_duration_hours: float = 5.0,
    outdoor_peak_temp: float = 95.0,
    thermal_mass: float = 5.0,  # deg F resistance per hour
    ac_cooling_rate: float = 3.5,  # deg F drop per hour when AC is ON
) -> Dict[str, Any]:
    """Simulates thermal dynamics of precooling a house prior to peak AC tariff.

    Precooling lowers house temperature when electricity rates are low (e.g. 11am-2pm).
    During peak hours (2pm-7pm), AC is set higher (e.g. 75F).
    """
    off_peak_rate = 0.12  # $ / kWh
    peak_rate = 0.38      # $ / kWh
    kw_per_hour = 3.5     # AC power draw in kW

    # Scenario A: Standard (no precooling, AC maintains 72F)
    temp_standard = initial_temp
    cost_standard = 0.0
    timeline_standard: List[Dict[str, float]] = []

    # Scenario B: Precooled (AC cools aggressively before peak)
    temp_precool = initial_temp
    cost_precool = 0.0
    timeline_precool: List[Dict[str, float]] = []

    for hour in range(8, 20):
        # Solar gain / outdoor ambient temp curve (peaks around 3-4 PM)
        solar_factor = math.sin((hour - 8) / 12.0 * math.pi)
        outdoor_temp = 72.0 + (outdoor_peak_temp - 72.0) * solar_factor
        is_peak = peak_start_hour <= hour < (peak_start_hour + peak_duration_hours)
        is_precool_period = (peak_start_hour - precool_hours) <= hour < peak_start_hour
        rate = peak_rate if is_peak else off_peak_rate

        # Standard operation: maintain ~72F
        ambient_heat_gain = max(0.0, (outdoor_temp - temp_standard) / thermal_mass)
        if temp_standard > 72.0 or ambient_heat_gain > 0:
            ac_on_fraction = min(1.0, (temp_standard - 72.0 + ambient_heat_gain) / ac_cooling_rate)
            ac_on_fraction = max(0.1, ac_on_fraction) if temp_standard >= 72.0 else 0.0
        else:
            ac_on_fraction = 0.0

        temp_standard += ambient_heat_gain - (ac_on_fraction * ac_cooling_rate)
        cost_standard += ac_on_fraction * kw_per_hour * rate
        timeline_standard.append({
            "hour": hour,
            "outdoor_temp": round(outdoor_temp, 1),
            "indoor_temp": round(temp_standard, 2),
            "cost": round(cost_standard, 2),
        })

        # Precool operation: set low target during precool period, float during peak
        ambient_heat_gain_p = max(0.0, (outdoor_temp - temp_precool) / thermal_mass)
        if is_precool_period:
            ac_on_fraction_p = 1.0
        elif is_peak:
            if temp_precool > 75.0:
                ac_on_fraction_p = min(1.0, (temp_precool - 75.0 + ambient_heat_gain_p) / ac_cooling_rate)
            else:
                ac_on_fraction_p = 0.0
        else:
            if temp_precool > 72.0:
                ac_on_fraction_p = min(1.0, (temp_precool - 72.0 + ambient_heat_gain_p) / ac_cooling_rate)
            else:
                ac_on_fraction_p = 0.0

        temp_precool += ambient_heat_gain_p - (ac_on_fraction_p * ac_cooling_rate)
        cost_precool += ac_on_fraction_p * kw_per_hour * rate
        timeline_precool.append({
            "hour": hour,
            "outdoor_temp": round(outdoor_temp, 1),
            "indoor_temp": round(temp_precool, 2),
            "cost": round(cost_precool, 2),
        })

    savings = cost_standard - cost_precool
    return {
        "standard_final_cost": round(cost_standard, 2),
        "precool_final_cost": round(cost_precool, 2),
        "total_savings_dollars": round(savings, 2),
        "precool_final_indoor_temp": round(temp_precool, 1),
        "standard_final_indoor_temp": round(temp_standard, 1),
        "timeline_precool": timeline_precool,
        "timeline_standard": timeline_standard,
    }


def simulate_gas_price_physics(
    current_day: int = 1,  # 0=Mon, 1=Tue, ..., 6=Sun
    current_fuel_pct: float = 25.0,
    tank_capacity_gallons: float = 15.0,
    daily_commute_gallons: float = 1.2,
    base_price: float = 3.45,
) -> Dict[str, Any]:
    """Simulates gas price fluctuations over a week and tank consumption.

    Gas prices typically follow weekly cycles (cheapest Tue/Wed, highest Fri/Sat).
    Predicts optimal day to refuel to minimize total cost.
    """
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    price_cycle = [1.02, 0.96, 0.95, 0.99, 1.05, 1.08, 1.04]

    weekly_forecast: List[Dict[str, Any]] = []
    gallons_needed = tank_capacity_gallons * (1.0 - current_fuel_pct / 100.0)

    for i in range(7):
        day_idx = (current_day + i) % 7
        day_name = days[day_idx]
        price = round(base_price * price_cycle[day_idx], 2)
        remaining_fuel_pct = max(0.0, current_fuel_pct - (i * daily_commute_gallons / tank_capacity_gallons * 100))
        refill_cost = round(gallons_needed * price, 2)

        weekly_forecast.append({
            "day_index": day_idx,
            "day_name": day_name,
            "price_per_gallon": price,
            "estimated_tank_level_pct": round(remaining_fuel_pct, 1),
            "cost_to_fill": refill_cost,
        })

    valid_days = [d for d in weekly_forecast if d["estimated_tank_level_pct"] > 5.0]
    best_day = min(valid_days, key=lambda d: d["price_per_gallon"])

    return {
        "current_fuel_pct": current_fuel_pct,
        "gallons_needed": round(gallons_needed, 2),
        "recommended_fill_day": best_day["day_name"],
        "recommended_price": best_day["price_per_gallon"],
        "recommended_fill_cost": best_day["cost_to_fill"],
        "weekly_forecast": weekly_forecast,
    }


# ============================================================================
# LangChain Tools for Agent
# ============================================================================

@tool
def predict_physical_phenomenon(
    domain: str,
    target_precool_temp: float = 68.0,
    outdoor_peak_temp: float = 95.0,
    current_fuel_pct: float = 25.0,
) -> Dict[str, Any]:
    """Predicts physical phenomenon outcomes based on domain models.

    Args:
        domain: 'ac_precool' or 'gas_price'.
        target_precool_temp: Target AC temperature during precooling (for ac_precool domain).
        outdoor_peak_temp: Predicted outdoor max temp in degrees F (for ac_precool domain).
        current_fuel_pct: Current gas tank level percentage (for gas_price domain).
    """
    if domain == "ac_precool":
        res = simulate_ac_precooling_physics(
            target_precool_temp=target_precool_temp,
            outdoor_peak_temp=outdoor_peak_temp,
        )
        return {
            "domain": "ac_precool",
            "predicted_precool_cost": res["precool_final_cost"],
            "predicted_standard_cost": res["standard_final_cost"],
            "predicted_savings": res["total_savings_dollars"],
            "predicted_final_indoor_temp": res["precool_final_indoor_temp"],
        }
    elif domain == "gas_price":
        res = simulate_gas_price_physics(current_fuel_pct=current_fuel_pct)
        return {
            "domain": "gas_price",
            "predicted_fill_day": res["recommended_fill_day"],
            "predicted_price_per_gallon": res["recommended_price"],
            "predicted_total_fill_cost": res["recommended_fill_cost"],
        }
    else:
        return {"error": f"Unknown domain: {domain}"}


@tool
def simulate_action_and_observe(
    domain: str,
    action: str = "precool_ac",
    noise_seed: int = 42,
) -> Dict[str, Any]:
    """Executes the action and measures observed real-world physical values.

    Adds stochastic physical noise (humidity/heat spikes or gas station regional variance)
    to reflect real-world observation.

    Args:
        domain: 'ac_precool' or 'gas_price'.
        action: Specific action executed (e.g. 'precool_ac' or 'wait_for_tuesday').
        noise_seed: Random seed for reproducible observation noise.
    """
    rng = random.Random(noise_seed)

    if domain == "ac_precool":
        sim = simulate_ac_precooling_physics()
        # Add thermal noise: real house has slightly different insulation (+/- 5%)
        thermal_noise_factor = 1.0 + rng.uniform(-0.04, 0.05)
        observed_cost = round(sim["precool_final_cost"] * thermal_noise_factor, 2)
        observed_standard = round(sim["standard_final_cost"] * (1.0 + rng.uniform(-0.02, 0.03)), 2)
        observed_temp = round(sim["precool_final_indoor_temp"] + rng.uniform(-0.8, 0.9), 1)
        observed_savings = round(observed_standard - observed_cost, 2)

        return {
            "domain": "ac_precool",
            "action_executed": action,
            "observed_precool_cost": observed_cost,
            "observed_standard_cost": observed_standard,
            "observed_savings": observed_savings,
            "observed_final_indoor_temp": observed_temp,
        }
    elif domain == "gas_price":
        sim = simulate_gas_price_physics()
        # Add gas price station-level variance (+/- $0.06/gal)
        price_noise = round(rng.uniform(-0.05, 0.07), 2)
        observed_price = round(sim["recommended_price"] + price_noise, 2)
        observed_fill_cost = round(sim["gallons_needed"] * observed_price, 2)

        return {
            "domain": "gas_price",
            "action_executed": action,
            "observed_fill_day": sim["recommended_fill_day"],
            "observed_price_per_gallon": observed_price,
            "observed_total_fill_cost": observed_fill_cost,
        }
    else:
        return {"error": f"Unknown domain: {domain}"}


@tool
def calculate_prediction_accuracy(
    predictions: Dict[str, float],
    observations: Dict[str, float],
) -> Dict[str, Any]:
    """Calculates evaluation error metrics comparing predicted vs observed values.

    Computes Mean Absolute Error (MAE), Root Mean Squared Error (RMSE), and Accuracy %.

    Args:
        predictions: Key-value map of predicted physical metrics.
        observations: Key-value map of observed physical metrics.
    """
    common_keys = [k for k in predictions if k in observations and isinstance(predictions[k], (int, float))]
    if not common_keys:
        return {"error": "No matching numerical metric keys between predictions and observations."}

    errors: Dict[str, float] = {}
    abs_errors: List[float] = []
    sq_errors: List[float] = []
    pct_accuracies: List[float] = []

    for key in common_keys:
        pred = float(predictions[key])
        obs = float(observations[key])
        diff = pred - obs
        abs_err = abs(diff)
        errors[key] = round(diff, 4)
        abs_errors.append(abs_err)
        sq_errors.append(diff ** 2)
        if obs != 0:
            accuracy = max(0.0, 100.0 - (abs_err / abs(obs) * 100.0))
            pct_accuracies.append(accuracy)

    mae = sum(abs_errors) / len(abs_errors)
    rmse = math.sqrt(sum(sq_errors) / len(sq_errors))
    avg_accuracy_pct = sum(pct_accuracies) / len(pct_accuracies) if pct_accuracies else 0.0

    return {
        "metrics_evaluated": common_keys,
        "detailed_errors": errors,
        "mean_absolute_error_mae": round(mae, 4),
        "root_mean_squared_error_rmse": round(rmse, 4),
        "overall_accuracy_percentage": round(avg_accuracy_pct, 2),
    }


# ============================================================================
# Deep Agent Construction & Execution
# ============================================================================

SYSTEM_PROMPT = """You are a physical phenomenon prediction and optimization agent.

Your mission is to:
1. Predict physical phenomena outcomes using model simulation tools (e.g. AC thermal precooling dynamics or gas price cycles).
2. Recommend and simulate executing optimal actions.
3. Observe real-world physical outcomes (with real-world noise/variance).
4. Measure prediction accuracy by computing evaluation metrics (MAE, RMSE, Accuracy %).

Provide a structured final summary reporting the predicted values, observed values, cost savings, and final prediction accuracy.
"""


def run_eval_only(domain: str) -> None:
    """Runs a direct non-LLM evaluation of the prediction and observation engine."""
    print(f"=== Direct Evaluation for Domain: {domain} ===")

    if domain == "ac_precool":
        pred = predict_physical_phenomenon.invoke({"domain": "ac_precool"})
        obs = simulate_action_and_observe.invoke({"domain": "ac_precool", "action": "precool_ac"})
        metrics_pred = {
            "cost": pred["predicted_precool_cost"],
            "savings": pred["predicted_savings"],
            "temp": pred["predicted_final_indoor_temp"],
        }
        metrics_obs = {
            "cost": obs["observed_precool_cost"],
            "savings": obs["observed_savings"],
            "temp": obs["observed_final_indoor_temp"],
        }
    else:
        pred = predict_physical_phenomenon.invoke({"domain": "gas_price"})
        obs = simulate_action_and_observe.invoke({"domain": "gas_price", "action": "wait_for_tuesday"})
        metrics_pred = {
            "price_per_gallon": pred["predicted_price_per_gallon"],
            "total_fill_cost": pred["predicted_total_fill_cost"],
        }
        metrics_obs = {
            "price_per_gallon": obs["observed_price_per_gallon"],
            "total_fill_cost": obs["observed_total_fill_cost"],
        }

    accuracy = calculate_prediction_accuracy.invoke({
        "predictions": metrics_pred,
        "observations": metrics_obs,
    })

    print("Prediction:", pred)
    print("Observation:", obs)
    print("Accuracy Evaluation:", accuracy)


async def main_async() -> None:
    parser = argparse.ArgumentParser(description="Physical Phenomenon Prediction & Accuracy Agent")
    parser.add_argument("--domain", choices=["ac_precool", "gas_price"], default="ac_precool", help="Domain to run")
    parser.add_argument("--model", default="anthropic:claude-sonnet-4-6", help="Model specification")
    parser.add_argument("--eval-only", action="store_true", help="Run direct evaluation without LLM calls")
    args = parser.parse_args()

    if args.eval_only:
        run_eval_only(args.domain)
        return

    agent = create_deep_agent(
        model=args.model,
        tools=[
            predict_physical_phenomenon,
            simulate_action_and_observe,
            calculate_prediction_accuracy,
        ],
        system_prompt=SYSTEM_PROMPT,
    )

    prompt_map = {
        "ac_precool": (
            "Predict the physical thermal outcome and energy savings of precooling my house AC "
            "before peak tariff hours. Then simulate taking the precooling action, observe the actual "
            "temperature and cost, and calculate your prediction accuracy."
        ),
        "gas_price": (
            "Predict weekly gas price fluctuations and recommend the optimal day to fill up my car. "
            "Then observe actual gas station pump prices, calculate the fill-up cost, and evaluate "
            "your prediction accuracy."
        ),
    }

    user_prompt = prompt_map[args.domain]
    print(f"Running Predictive Physical Agent ({args.domain})...\nTask: {user_prompt}\n")

    res = await agent.ainvoke({"messages": [{"role": "user", "content": user_prompt}]})
    for msg in res["messages"]:
        print(f"--- {type(msg).__name__} ---")
        print(msg.content)


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()

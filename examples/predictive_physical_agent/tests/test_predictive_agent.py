import sys
from pathlib import Path

# Ensure workspace root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from examples.predictive_physical_agent.predictive_physical_agent import (  # noqa: E402
    calculate_prediction_accuracy,
    predict_physical_phenomenon,
    simulate_ac_precooling_physics,
    simulate_action_and_observe,
    simulate_gas_price_physics,
)


def test_simulate_ac_precooling_physics():
    res = simulate_ac_precooling_physics()
    assert "standard_final_cost" in res
    assert "precool_final_cost" in res
    assert "total_savings_dollars" in res
    assert res["precool_final_cost"] < res["standard_final_cost"]
    assert res["total_savings_dollars"] > 0


def test_simulate_gas_price_physics():
    res = simulate_gas_price_physics()
    assert "recommended_fill_day" in res
    assert "recommended_price" in res
    assert len(res["weekly_forecast"]) == 7
    # Wednesday or Tuesday should be cheapest in the default price cycle
    assert res["recommended_fill_day"] in ["Tuesday", "Wednesday"]


def test_predict_physical_phenomenon_tool():
    ac_res = predict_physical_phenomenon.invoke({"domain": "ac_precool"})
    assert ac_res["domain"] == "ac_precool"
    assert "predicted_savings" in ac_res

    gas_res = predict_physical_phenomenon.invoke({"domain": "gas_price"})
    assert gas_res["domain"] == "gas_price"
    assert "predicted_fill_day" in gas_res

    err_res = predict_physical_phenomenon.invoke({"domain": "unknown"})
    assert "error" in err_res


def test_simulate_action_and_observe_tool():
    ac_obs = simulate_action_and_observe.invoke({"domain": "ac_precool", "noise_seed": 42})
    assert ac_obs["domain"] == "ac_precool"
    assert "observed_precool_cost" in ac_obs

    gas_obs = simulate_action_and_observe.invoke({"domain": "gas_price", "noise_seed": 42})
    assert gas_obs["domain"] == "gas_price"
    assert "observed_price_per_gallon" in gas_obs


def test_calculate_prediction_accuracy_tool():
    preds = {"cost": 10.0, "temp": 70.0}
    obs = {"cost": 10.5, "temp": 69.5}

    acc = calculate_prediction_accuracy.invoke({
        "predictions": preds,
        "observations": obs,
    })

    assert "mean_absolute_error_mae" in acc
    assert "root_mean_squared_error_rmse" in acc
    assert "overall_accuracy_percentage" in acc
    assert acc["mean_absolute_error_mae"] == 0.5
    assert acc["overall_accuracy_percentage"] > 90.0

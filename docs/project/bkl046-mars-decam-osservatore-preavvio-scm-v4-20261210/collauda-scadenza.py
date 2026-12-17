from pathlib import Path
import runpy

budget = runpy.run_path(str(Path(__file__).with_name("relay.py")))["verification_budget"]
assert budget(5016, 0, 32) == 5
assert budget(5000, 61, 32) == 4.939
for end in (5033, 0, -1):
    try:
        budget(end, 0, 32)
    except ValueError as error:
        assert str(error) == "DECAM_OBSERVER_RELAY_DEADLINE"
    else:
        raise AssertionError(end)

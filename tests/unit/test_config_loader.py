from validation_engine.config_loader import load_test_cases


def test_load_customer_360_config():
    cases = load_test_cases(["configs/pipelines/customer_360.json"])

    assert len(cases) == 1
    assert cases[0].pipeline_name == "pl_ingest_customer_profile"
    assert len(cases[0].validations) == 5


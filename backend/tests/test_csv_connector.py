import pytest

from backend.connectors import CSVConnector, ConnectorValidationError
from backend.services.categorise import rule_categorise


def test_csv_connector_parses_valid_rows():
    csv_text = (
        "date,description,amount,direction,balance\n"
        "2026-12-01T09:00:00,EcoCash CashIn from Chipo 0773222333 - shop sales,18.50,in,438.50\n"
        "2026-12-01T11:30:00,Payment to Mbare Wholesale Depot 0771900100 stock,60.00,out,378.50\n"
    )
    txs = CSVConnector(csv_text).fetch_transactions()
    assert len(txs) == 2
    assert txs[0].direction == "in"
    assert txs[0].amount == 18.50
    assert txs[0].counterparty_raw == "0773222333"
    assert txs[1].direction == "out"
    assert txs[1].balance_after == 378.50


def test_csv_connector_handles_one_day_of_data():
    csv_text = (
        "date,description,amount,direction,balance\n"
        "2026-12-05,ZESA Prepaid Electricity Token,12.00,out,100.00\n"
    )
    txs = CSVConnector(csv_text).fetch_transactions()
    assert len(txs) == 1
    assert txs[0].ts == "2026-12-05T00:00:00"


@pytest.mark.parametrize(
    "bad_csv",
    [
        "",
        "date,description,amount\n2026-12-01,Test,10.0,out,100.0\n",
        "date,description,amount,direction,balance\n",
        "date,description,amount,direction,balance\n2026-12-01,Test,-5.0,out,100.0\n",
        "date,description,amount,direction,balance\n2026-12-01,Test,5.0,sideways,100.0\n",
        "date,description,amount,direction,balance\nnot-a-date,Test,5.0,in,100.0\n",
    ],
)
def test_csv_connector_rejects_invalid_inputs(bad_csv):
    with pytest.raises(ConnectorValidationError):
        CSVConnector(bad_csv).fetch_transactions()


def test_rule_categoriser_maps_expected_categories():
    assert rule_categorise("EcoCash CashIn shop sales", "in") == ("sales income", "rule")
    assert rule_categorise("EcoCash Merchant Commission", "in") == ("other income", "rule")
    assert rule_categorise("Payment to Mbare Wholesale stock restock", "out") == ("stock purchase", "rule")
    assert rule_categorise("ZESA Prepaid Electricity Token", "out") == ("utilities", "rule")
    assert rule_categorise("Kombi transport fare", "out") == ("transport", "rule")
    assert rule_categorise("Econet Airtime bundle", "out") == ("airtime", "rule")
    assert rule_categorise("Tuckshop Rent payment", "out") == ("rent", "rule")
    assert rule_categorise("School Fees payment", "out") == ("school fees", "rule")

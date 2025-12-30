import json
from dataclasses import dataclass
from typing import List


@dataclass
class Account:
    user_name: str
    email: str
    password: str
    product_key: str
    region: str
    app_id: str


@dataclass
class TestData:
    host: str
    all_product_dashboard_path: str
    single_product_dashboard_path: str
    accounts: List[Account]

    @staticmethod
    def from_json(file_path: str) -> "TestData":
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        accounts = [
            Account(**acc) for acc in data.get("accounts", [])
        ]
        return TestData(
            host=data["host"],
            all_product_dashboard_path=data["all_product_dashboard_path"],
            single_product_dashboard_path=data["single_product_dashboard_path"],
            accounts=accounts
        )

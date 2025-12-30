from enum import Enum


class TypeIndex(Enum):
    # 0: 全部产品下的页面遍历
    # 1: 全部应用下的页面遍历
    # 2: 单个产品下的页面遍历
    # 3: 单个应用下的页面遍历
    ALL_PRODUCTS = 0
    ALL_APPS = 1
    SINGLE_PRODUCT = 2
    SINGLE_APP = 3

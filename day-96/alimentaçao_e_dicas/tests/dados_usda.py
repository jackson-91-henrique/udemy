"""Exemplos de respostas da base USDA FoodData Central (valores de teste, não consultados na internet).

BANANA_USDA_BUSCA: formato devolvido pela busca (/foods/search).
BANANA_USDA_DETALHE: formato devolvido pelo detalhe (/food/<fdcId>).
"""

BANANA_USDA_BUSCA = {
    "fdcId": 9000001,
    "description": "Bananas, raw",
    "dataType": "SR Legacy",
    "foodCategory": "Fruits and Fruit Juices",
    "foodNutrients": [
        {"nutrientId": 1008, "nutrientNumber": "208", "nutrientName": "Energy", "unitName": "KCAL", "value": 89},
        {"nutrientId": 1003, "nutrientNumber": "203", "nutrientName": "Protein", "unitName": "G", "value": 1.09},
        {"nutrientId": 1004, "nutrientNumber": "204", "nutrientName": "Total lipid (fat)", "unitName": "G", "value": 0.33},
        {"nutrientId": 1005, "nutrientNumber": "205", "nutrientName": "Carbohydrate, by difference", "unitName": "G", "value": 22.84},
        {"nutrientId": 2000, "nutrientNumber": "269", "nutrientName": "Sugars, total including NLEA", "unitName": "G", "value": 12.23},
        {"nutrientId": 1079, "nutrientNumber": "291", "nutrientName": "Fiber, total dietary", "unitName": "G", "value": 2.6},
        {"nutrientId": 1093, "nutrientNumber": "307", "nutrientName": "Sodium, Na", "unitName": "MG", "value": 1},
    ],
}

BANANA_USDA_DETALHE = {
    "fdcId": 9000001,
    "description": "Bananas, raw",
    "dataType": "SR Legacy",
    "foodCategory": {"id": 12, "code": "0900", "description": "Fruits and Fruit Juices"},
    "foodNutrients": [
        {"type": "FoodNutrient", "amount": 89.0, "nutrient": {"id": 1008, "number": "208", "name": "Energy", "unitName": "kcal"}},
        {"type": "FoodNutrient", "amount": 1.09, "nutrient": {"id": 1003, "number": "203", "name": "Protein", "unitName": "g"}},
        {"type": "FoodNutrient", "amount": 0.33, "nutrient": {"id": 1004, "number": "204", "name": "Total lipid (fat)", "unitName": "g"}},
        {"type": "FoodNutrient", "amount": 22.84, "nutrient": {"id": 1005, "number": "205", "name": "Carbohydrate, by difference", "unitName": "g"}},
    ],
}
